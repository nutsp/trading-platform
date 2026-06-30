from dataclasses import dataclass, field
from datetime import date
from typing import Any, Iterator

import pandas as pd

from core.papertrade.account import PaperAccount
from core.papertrade.event import EventType, PaperEvent
from core.papertrade.order import OrderSide, OrderType, PaperOrder
from core.papertrade.position import PaperPosition
from core.risk.position_size import calculate_position_size
from core.signal.signal import Signal, TradeSignal
from core.strategy.base import Strategy


@dataclass
class PaperEngineConfig:
    symbol: str
    initial_balance: float = 1000.0
    risk_per_trade: float = 0.01
    spread: float = 0.0002
    slippage: float = 0.0001
    max_open_positions: int = 1
    max_daily_loss_pct: float = 0.05
    stop_atr_multiplier: float = 1.5
    take_profit_atr_multiplier: float = 3.0
    cooldown_bars: int = 0


@dataclass
class PaperTradingResult:
    account: PaperAccount
    events: list[PaperEvent] = field(default_factory=list)
    equity_curve: list[dict[str, Any]] = field(default_factory=list)
    daily_stop_count: int = 0
    risk_rejected_count: int = 0


class PaperTradingEngine:
    def __init__(self, config: PaperEngineConfig, strategy: Strategy) -> None:
        self.config = config
        self.strategy = strategy
        self.symbol = config.symbol

    def run(self, prepared_candles: Iterator[Any]) -> PaperTradingResult:
        cfg = self.config
        account = PaperAccount(
            initial_balance=cfg.initial_balance,
            balance=cfg.initial_balance,
            equity=cfg.initial_balance,
            max_open_positions=cfg.max_open_positions,
        )
        events: list[PaperEvent] = []
        equity_curve: list[dict[str, Any]] = []
        cooldown_remaining = 0
        trading_halted = False
        daily_stop_count = 0
        risk_rejected_count = 0
        indicator_columns = self.strategy.indicator_columns

        last_time = None
        last_close = None
        for row in prepared_candles:
            last_time = row["time"]
            last_close = row["close"]
            candle_time = pd.Timestamp(row["time"])
            row_day = candle_time.date()
            account.reset_daily(row_day)

            if account.daily_loss_limit_hit(cfg.max_daily_loss_pct) and not trading_halted:
                trading_halted = True
                daily_stop_count += 1
                events.append(self._event(
                    candle_time, EventType.DAILY_STOP, "Daily loss limit reached — trading halted"
                ))

            mark_prices = {self.symbol: row["close"]}
            account.update_equity(mark_prices)

            if self._has_nan_indicators(row, indicator_columns):
                continue

            symbol = self.symbol
            if symbol in account.open_positions:
                closed = self._try_close_position(account, row, events)
                if closed:
                    equity_curve.append(self._equity_point(closed.exit_time, account.equity))
                    if closed.result == "LOSS" and cfg.cooldown_bars > 0:
                        cooldown_remaining = cfg.cooldown_bars
                    if account.daily_loss_limit_hit(cfg.max_daily_loss_pct):
                        trading_halted = True
                continue

            if cooldown_remaining > 0:
                cooldown_remaining -= 1
                continue

            if trading_halted:
                continue

            signal = self.strategy.generate(row)
            if signal.side == Signal.WAIT:
                events.append(self._event(
                    candle_time,
                    EventType.SIGNAL,
                    signal.reason,
                    {"side": signal.side.value, "confidence": signal.confidence},
                ))
                continue

            events.append(self._event(
                candle_time,
                EventType.SIGNAL,
                signal.reason,
                {"side": signal.side.value, "confidence": signal.confidence},
            ))

            if not account.can_open_position(symbol):
                risk_rejected_count += 1
                events.append(self._event(
                    candle_time,
                    EventType.RISK_REJECTED,
                    "Position already open or max positions reached",
                ))
                continue

            opened = self._open_position(account, signal, row, events)
            if opened is None:
                risk_rejected_count += 1
                continue

            account.update_equity(mark_prices)
            events.append(self._event(
                candle_time,
                EventType.EQUITY_UPDATE,
                f"Equity updated to {account.equity}",
                {"equity": account.equity, "balance": account.balance},
            ))

            closed = self._try_close_position(account, row, events)
            if closed:
                equity_curve.append(self._equity_point(closed.exit_time, account.equity))
                if closed.result == "LOSS" and cfg.cooldown_bars > 0:
                    cooldown_remaining = cfg.cooldown_bars
                if account.daily_loss_limit_hit(cfg.max_daily_loss_pct):
                    trading_halted = True

        if last_time is not None and last_close is not None:
            account.update_equity({self.symbol: last_close})
            equity_curve.append(self._equity_point(last_time, account.equity))

        return PaperTradingResult(
            account=account,
            events=events,
            equity_curve=equity_curve,
            daily_stop_count=daily_stop_count,
            risk_rejected_count=risk_rejected_count,
        )

    def _event(
        self,
        time: pd.Timestamp,
        event_type: EventType,
        message: str,
        data: dict[str, Any] | None = None,
    ) -> PaperEvent:
        return PaperEvent(
            time=time.to_pydatetime(),
            event_type=event_type,
            symbol=self.symbol,
            message=message,
            data=data or {},
        )

    @staticmethod
    def _equity_point(time: Any, equity: float) -> dict[str, Any]:
        return {"time": time, "balance": equity, "equity": equity}

    @staticmethod
    def _has_nan_indicators(row: pd.Series, indicator_columns: tuple[str, ...]) -> bool:
        return any(pd.isna(row[col]) for col in indicator_columns)

    def _open_position(
        self,
        account: PaperAccount,
        signal: TradeSignal,
        row: pd.Series,
        events: list[PaperEvent],
    ) -> PaperPosition | None:
        cfg = self.config
        entry_market = row["close"]
        atr = row["atr"]

        side = OrderSide.BUY if signal.side == Signal.BUY else OrderSide.SELL
        if side == OrderSide.BUY:
            stop_loss = entry_market - atr * cfg.stop_atr_multiplier
            take_profit = entry_market + atr * cfg.take_profit_atr_multiplier
        else:
            stop_loss = entry_market + atr * cfg.stop_atr_multiplier
            take_profit = entry_market - atr * cfg.take_profit_atr_multiplier

        order = PaperOrder(
            symbol=self.symbol,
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
            account.balance,
            fill_price,
            stop_loss,
            risk_per_trade=cfg.risk_per_trade,
        )
        if size == 0:
            events.append(self._event(
                pd.Timestamp(row["time"]),
                EventType.RISK_REJECTED,
                "Position size zero — risk budget exhausted",
            ))
            return None

        position = PaperPosition(
            symbol=self.symbol,
            side=side.value,
            entry_time=row["time"],
            entry_price=round(fill_price, 6),
            stop_loss=round(stop_loss, 6),
            take_profit=round(take_profit, 6),
            size=size,
        )
        account.open_position(position)
        events.append(self._event(
            pd.Timestamp(row["time"]),
            EventType.ORDER_OPENED,
            f"{side.value} {size:.4f} @ {fill_price:.4f}",
            {
                "side": side.value,
                "size": size,
                "fill_price": fill_price,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
            },
        ))
        return position

    def _try_close_position(
        self,
        account: PaperAccount,
        row: pd.Series,
        events: list[PaperEvent],
    ) -> PaperPosition | None:
        symbol = self.symbol
        position = account.open_positions.get(symbol)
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

        closed = account.close_position(symbol, exit_price, row["time"], result)
        events.append(self._event(
            pd.Timestamp(row["time"]),
            EventType.ORDER_CLOSED,
            f"{result} {closed.pnl} PnL @ {exit_price:.4f}",
            {"pnl": closed.pnl, "result": result, "exit_price": exit_price},
        ))
        return closed
