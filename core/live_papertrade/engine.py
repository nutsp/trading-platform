import time
from dataclasses import dataclass
from typing import Any, Callable, Protocol

import pandas as pd

from core.live_papertrade.state import LiveEventType, LivePaperState
from core.papertrade.order import OrderSide, OrderType, PaperOrder
from core.papertrade.position import PaperPosition
from core.risk.position_size import calculate_position_size
from core.signal.signal import Signal, TradeSignal
from core.strategy.base import Strategy


class LiveCandleStream(Protocol):
    def get_candles(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame: ...

    def advance(self) -> bool: ...


@dataclass
class LiveEngineConfig:
    symbol: str
    timeframe: str = "M15"
    initial_balance: float = 1000.0
    risk_per_trade: float = 0.01
    spread: float = 0.0002
    slippage: float = 0.0001
    max_open_positions: int = 1
    max_daily_loss_pct: float = 0.05
    stop_atr_multiplier: float = 1.5
    take_profit_atr_multiplier: float = 3.0
    cooldown_bars: int = 0
    poll_interval_seconds: float = 0.0
    max_ticks: int = 500
    save_every_ticks: int = 50


@dataclass
class LivePaperResult:
    state: LivePaperState
    snapshots: list[dict[str, Any]]


class LivePaperTradingEngine:
    def __init__(self, config: LiveEngineConfig, strategy: Strategy) -> None:
        self.config = config
        self.strategy = strategy

    def run(
        self,
        stream: LiveCandleStream,
        on_snapshot: Callable[[LivePaperState], None] | None = None,
    ) -> LivePaperResult:
        cfg = self.config
        state = LivePaperState(
            symbol=cfg.symbol,
            initial_balance=cfg.initial_balance,
            balance=cfg.initial_balance,
            equity=cfg.initial_balance,
        )
        snapshots: list[dict[str, Any]] = []

        state.record_event(
            pd.Timestamp.now("UTC").to_pydatetime(),
            LiveEventType.START,
            f"Live paper session started for {cfg.symbol}",
            {"provider": "mock_live", "max_ticks": cfg.max_ticks},
        )

        while state.tick_count < cfg.max_ticks:
            candles = stream.get_candles(cfg.symbol, cfg.timeframe, limit=1)
            if candles.empty:
                break

            row = candles.iloc[-1]
            self._process_candle(state, row)

            if on_snapshot and cfg.save_every_ticks > 0:
                if state.tick_count % cfg.save_every_ticks == 0:
                    snapshot = state.to_snapshot()
                    snapshots.append(snapshot)
                    on_snapshot(state)
                    state.record_event(
                        pd.Timestamp(row["time"]).to_pydatetime(),
                        LiveEventType.SNAPSHOT_SAVED,
                        f"Snapshot saved at tick {state.tick_count}",
                        snapshot,
                    )

            if state.tick_count >= cfg.max_ticks:
                break

            if cfg.poll_interval_seconds > 0:
                time.sleep(cfg.poll_interval_seconds)

            if not stream.advance():
                break

        state.record_event(
            pd.Timestamp.now("UTC").to_pydatetime(),
            LiveEventType.STOP,
            f"Live paper session stopped after {state.tick_count} ticks",
            {"final_equity": state.equity},
        )

        return LivePaperResult(state=state, snapshots=snapshots)

    def _process_candle(self, state: LivePaperState, row: pd.Series) -> None:
        cfg = self.config
        candle_time = pd.Timestamp(row["time"])
        candle_dict = row.to_dict()
        state.add_candle(candle_dict)
        state.tick_count += 1

        state.record_event(
            candle_time.to_pydatetime(),
            LiveEventType.CANDLE_RECEIVED,
            f"Candle #{state.tick_count} received",
            {"close": float(row["close"]), "tick": state.tick_count},
        )

        state.reset_daily_if_needed(candle_time.date())

        if state.daily_loss_limit_hit(cfg.max_daily_loss_pct) and not state.trading_halted:
            state.halt_trading()
            state.daily_stop_count += 1
            state.record_event(
                candle_time.to_pydatetime(),
                LiveEventType.DAILY_STOP,
                "Daily loss limit reached — trading halted",
            )

        prepared = self.strategy.prepare(state.candle_dataframe())
        prepared_row = prepared.iloc[-1]
        indicator_columns = self.strategy.indicator_columns

        state.equity = state.balance
        if state.open_position is not None:
            mark = float(row["close"])
            pos = state.open_position
            if pos.side == "BUY":
                state.equity = round(state.balance + (mark - pos.entry_price) * pos.size, 2)
            else:
                state.equity = round(state.balance + (pos.entry_price - mark) * pos.size, 2)

        if self._has_nan_indicators(prepared_row, indicator_columns):
            return

        if state.has_open_position():
            closed = self._try_close_position(state, prepared_row)
            if closed:
                state.equity_curve.append(self._equity_point(closed.exit_time, state.equity))
                if closed.result == "LOSS" and cfg.cooldown_bars > 0:
                    state._cooldown_remaining = cfg.cooldown_bars
                if state.daily_loss_limit_hit(cfg.max_daily_loss_pct):
                    state.halt_trading()
            return

        if state._cooldown_remaining > 0:
            state._cooldown_remaining -= 1
            return

        if state.trading_halted:
            return

        signal = self.strategy.generate(prepared_row)
        state.record_event(
            candle_time.to_pydatetime(),
            LiveEventType.SIGNAL,
            signal.reason,
            {"side": signal.side.value, "confidence": signal.confidence},
        )

        if signal.side == Signal.WAIT:
            return

        if state.has_open_position() or cfg.max_open_positions <= 0:
            state.risk_rejected_count += 1
            state.record_event(
                candle_time.to_pydatetime(),
                LiveEventType.RISK_REJECTED,
                "Position already open or max positions reached",
            )
            return

        opened = self._open_position(state, signal, prepared_row)
        if opened is None:
            state.risk_rejected_count += 1
            return

        state.record_event(
            candle_time.to_pydatetime(),
            LiveEventType.EQUITY_UPDATE,
            f"Equity updated to {state.equity}",
            {"equity": state.equity, "balance": state.balance},
        )

        closed = self._try_close_position(state, prepared_row)
        if closed:
            state.equity_curve.append(self._equity_point(closed.exit_time, state.equity))
            if closed.result == "LOSS" and cfg.cooldown_bars > 0:
                state._cooldown_remaining = cfg.cooldown_bars
            if state.daily_loss_limit_hit(cfg.max_daily_loss_pct):
                state.halt_trading()

    @staticmethod
    def _equity_point(time: Any, equity: float) -> dict[str, Any]:
        return {"time": time, "balance": equity, "equity": equity}

    @staticmethod
    def _has_nan_indicators(row: pd.Series, indicator_columns: tuple[str, ...]) -> bool:
        return any(pd.isna(row[col]) for col in indicator_columns)

    def _open_position(
        self,
        state: LivePaperState,
        signal: TradeSignal,
        row: pd.Series,
    ) -> PaperPosition | None:
        cfg = self.config
        entry_market = float(row["close"])
        atr = float(row["atr"])

        side = OrderSide.BUY if signal.side == Signal.BUY else OrderSide.SELL
        if side == OrderSide.BUY:
            stop_loss = entry_market - atr * cfg.stop_atr_multiplier
            take_profit = entry_market + atr * cfg.take_profit_atr_multiplier
        else:
            stop_loss = entry_market + atr * cfg.stop_atr_multiplier
            take_profit = entry_market - atr * cfg.take_profit_atr_multiplier

        order = PaperOrder(
            symbol=cfg.symbol,
            side=side,
            order_type=OrderType.MARKET,
            size=0.0,
            stop_loss=stop_loss,
            take_profit=take_profit,
            spread=cfg.spread,
            slippage=cfg.slippage,
        )
        fill_price = order.fill_price(entry_market)
        size = calculate_position_size(
            state.balance,
            fill_price,
            stop_loss,
            risk_per_trade=cfg.risk_per_trade,
        )
        if size == 0:
            state.record_event(
                pd.Timestamp(row["time"]).to_pydatetime(),
                LiveEventType.RISK_REJECTED,
                "Position size zero — risk budget exhausted",
            )
            return None

        position = PaperPosition(
            symbol=cfg.symbol,
            side=side.value,
            entry_time=row["time"],
            entry_price=round(fill_price, 6),
            stop_loss=round(stop_loss, 6),
            take_profit=round(take_profit, 6),
            size=size,
        )
        state.open_position = position
        state.record_event(
            pd.Timestamp(row["time"]).to_pydatetime(),
            LiveEventType.ORDER_OPENED,
            f"{side.value} {size:.4f} @ {fill_price:.4f}",
            {
                "side": side.value,
                "size": size,
                "fill_price": fill_price,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
            },
        )
        return position

    def _try_close_position(
        self,
        state: LivePaperState,
        row: pd.Series,
    ) -> PaperPosition | None:
        position = state.open_position
        if position is None:
            return None

        if position.side == "BUY":
            sl_hit = row["low"] <= position.stop_loss
            tp_hit = row["high"] >= position.take_profit
            if sl_hit:
                exit_price = position.stop_loss
                result = "LOSS"
            elif tp_hit:
                exit_price = position.take_profit
                result = "WIN"
            else:
                return None
            pnl = (exit_price - position.entry_price) * position.size
        else:
            sl_hit = row["high"] >= position.stop_loss
            tp_hit = row["low"] <= position.take_profit
            if sl_hit:
                exit_price = position.stop_loss
                result = "LOSS"
            elif tp_hit:
                exit_price = position.take_profit
                result = "WIN"
            else:
                return None
            pnl = (position.entry_price - exit_price) * position.size

        pnl = round(pnl, 2)
        closed = PaperPosition(
            symbol=position.symbol,
            side=position.side,
            entry_time=position.entry_time,
            entry_price=position.entry_price,
            stop_loss=position.stop_loss,
            take_profit=position.take_profit,
            size=position.size,
            exit_time=row["time"],
            exit_price=round(exit_price, 6),
            pnl=pnl,
            result=result,
        )
        state.balance += pnl
        state.realized_pnl += pnl
        state.daily_realized_pnl += pnl
        state.open_position = None
        state.closed_trades.append(closed)
        state.equity = state.balance

        state.record_event(
            pd.Timestamp(row["time"]).to_pydatetime(),
            LiveEventType.ORDER_CLOSED,
            f"{result} {pnl} PnL @ {exit_price:.4f}",
            {"pnl": pnl, "result": result, "exit_price": exit_price},
        )
        return closed
