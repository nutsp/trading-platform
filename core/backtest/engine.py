from dataclasses import dataclass, field
from datetime import date
from typing import Any

import pandas as pd

from core.backtest.position import Position
from core.backtest.result import BacktestResult
from core.risk.position_size import calculate_position_size
from core.signal.signal import Signal, TradeSignal
from core.strategy.base import Strategy


@dataclass
class BacktestConfig:
    initial_balance: float = 1000.0
    risk_per_trade: float = 0.01
    cooldown_bars: int = 0
    max_daily_loss_pct: float = 0.03
    stop_atr_multiplier: float = 1.5
    take_profit_atr_multiplier: float = 3.0


class BacktestEngine:
    DEFAULT_INDICATOR_COLUMNS = ("ema12", "ema26", "ema50", "rsi", "atr")

    def __init__(self, config: BacktestConfig | None = None) -> None:
        self.config = config or BacktestConfig()

    def run(self, df: pd.DataFrame, strategy: Strategy) -> BacktestResult:
        prepared = strategy.prepare(df)
        indicator_columns = getattr(
            strategy,
            "indicator_columns",
            self.DEFAULT_INDICATOR_COLUMNS,
        )

        balance = self.config.initial_balance
        trades: list[Position] = []
        equity_curve: list[dict[str, Any]] = []
        open_position: Position | None = None
        cooldown_remaining = 0
        current_day: date | None = None
        daily_start_balance = balance
        daily_realized_pnl = 0.0
        trading_halted = False

        for _, row in prepared.iterrows():
            row_day = pd.Timestamp(row["time"]).date()
            if row_day != current_day:
                current_day = row_day
                daily_start_balance = balance
                daily_realized_pnl = 0.0
                trading_halted = False

            if self._has_nan_indicators(row, indicator_columns):
                continue

            if open_position is not None:
                closed = self._try_close_position(open_position, row)
                if closed:
                    balance += closed.pnl or 0.0
                    daily_realized_pnl += closed.pnl or 0.0
                    trades.append(closed)
                    equity_curve.append(
                        {"time": closed.exit_time, "balance": round(balance, 2)}
                    )
                    open_position = None

                    if closed.result == "LOSS" and self.config.cooldown_bars > 0:
                        cooldown_remaining = self.config.cooldown_bars

                    if self._daily_loss_limit_hit(daily_start_balance, daily_realized_pnl):
                        trading_halted = True
                continue

            if cooldown_remaining > 0:
                cooldown_remaining -= 1
                continue

            if trading_halted:
                continue

            signal: TradeSignal = strategy.generate(row)
            if signal.side == Signal.WAIT:
                continue

            open_position = self._open_position(signal, row, balance)
            if open_position.size == 0:
                open_position = None
                continue

            closed = self._try_close_position(open_position, row)
            if closed:
                balance += closed.pnl or 0.0
                daily_realized_pnl += closed.pnl or 0.0
                trades.append(closed)
                equity_curve.append(
                    {"time": closed.exit_time, "balance": round(balance, 2)}
                )
                open_position = None

                if closed.result == "LOSS" and self.config.cooldown_bars > 0:
                    cooldown_remaining = self.config.cooldown_bars

                if self._daily_loss_limit_hit(daily_start_balance, daily_realized_pnl):
                    trading_halted = True

        return BacktestResult(
            initial_balance=self.config.initial_balance,
            final_balance=round(balance, 2),
            trades=trades,
            equity_curve=equity_curve,
        )

    def _daily_loss_limit_hit(
        self,
        daily_start_balance: float,
        daily_realized_pnl: float,
    ) -> bool:
        if daily_start_balance <= 0:
            return False
        loss_pct = daily_realized_pnl / daily_start_balance
        return loss_pct <= -self.config.max_daily_loss_pct

    def _has_nan_indicators(
        self,
        row: pd.Series,
        indicator_columns: tuple[str, ...],
    ) -> bool:
        return any(pd.isna(row[col]) for col in indicator_columns)

    def _open_position(
        self,
        signal: TradeSignal,
        row: pd.Series,
        balance: float,
    ) -> Position:
        entry = row["close"]
        atr = row["atr"]
        cfg = self.config

        if signal.side == Signal.BUY:
            stop_loss = entry - atr * cfg.stop_atr_multiplier
            take_profit = entry + atr * cfg.take_profit_atr_multiplier
            side = "BUY"
        else:
            stop_loss = entry + atr * cfg.stop_atr_multiplier
            take_profit = entry - atr * cfg.take_profit_atr_multiplier
            side = "SELL"

        size = calculate_position_size(
            balance,
            entry,
            stop_loss,
            risk_per_trade=cfg.risk_per_trade,
        )

        return Position(
            side=side,
            entry_time=row["time"],
            entry_price=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            size=size,
        )

    def _try_close_position(self, position: Position, row: pd.Series) -> Position | None:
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

        return Position(
            side=position.side,
            entry_time=position.entry_time,
            entry_price=position.entry_price,
            stop_loss=position.stop_loss,
            take_profit=position.take_profit,
            size=position.size,
            exit_time=row["time"],
            exit_price=exit_price,
            pnl=round(pnl, 2),
            result=result,
        )
