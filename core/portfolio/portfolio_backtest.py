from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional

import pandas as pd

from core.portfolio.allocation import calculate_portfolio_position_size, position_risk_amount
from core.portfolio.exposure import ExposureSummary, compute_exposure
from core.portfolio.portfolio import PortfolioConfig, PortfolioLimits
from core.signal.signal import Signal, TradeSignal
from core.strategy.base import Strategy


@dataclass
class PortfolioPosition:
    symbol: str
    strategy_name: str
    side: str
    entry_time: datetime
    entry_price: float
    stop_loss: float
    take_profit: float
    size: float
    risk_amount: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    result: Optional[str] = None


@dataclass
class PortfolioBacktestResult:
    initial_balance: float
    final_balance: float
    trades: list[PortfolioPosition] = field(default_factory=list)
    equity_curve: list[dict[str, Any]] = field(default_factory=list)
    exposure_snapshots: list[ExposureSummary] = field(default_factory=list)


@dataclass(frozen=True)
class SymbolBarEvent:
    time: datetime
    symbol: str
    row: Any


class PortfolioBacktestEngine:
    def __init__(self, config: PortfolioConfig) -> None:
        self.config = config
        self.limits = config.limits

    def run(
        self,
        prepared_data: dict[str, pd.DataFrame],
        strategies: dict[str, Strategy],
    ) -> PortfolioBacktestResult:
        limits = self.limits
        balance = limits.initial_balance
        open_positions: dict[str, PortfolioPosition] = {}
        closed_trades: list[PortfolioPosition] = []
        equity_curve: list[dict[str, Any]] = []
        exposure_snapshots: list[ExposureSummary] = []
        cooldown_by_symbol: dict[str, int] = {}
        current_day: date | None = None
        daily_start_balance = balance
        daily_realized_pnl = 0.0
        trading_halted = False

        events = self._build_event_stream(prepared_data)

        for event in events:
            row = event.row
            symbol = event.symbol
            strategy = strategies[symbol]

            row_day = pd.Timestamp(row["time"]).date()
            if row_day != current_day:
                current_day = row_day
                daily_start_balance = balance
                daily_realized_pnl = 0.0
                trading_halted = False

            indicator_columns = strategy.indicator_columns
            if self._has_nan_indicators(row, indicator_columns):
                continue

            if symbol in open_positions:
                closed = self._try_close_position(open_positions[symbol], row)
                if closed:
                    balance += closed.pnl or 0.0
                    daily_realized_pnl += closed.pnl or 0.0
                    closed_trades.append(closed)
                    del open_positions[symbol]
                    equity_curve.append(self._equity_point(closed.exit_time, balance))
                    exposure_snapshots.append(compute_exposure(open_positions, balance))

                    binding = self.config.binding_for(symbol)
                    cooldown = binding.config.get("cooldown_bars", 0) if binding else 0
                    if closed.result == "LOSS" and cooldown > 0:
                        cooldown_by_symbol[symbol] = cooldown

                    if self._daily_loss_limit_hit(daily_start_balance, daily_realized_pnl):
                        trading_halted = True
                continue

            if cooldown_by_symbol.get(symbol, 0) > 0:
                cooldown_by_symbol[symbol] -= 1
                continue

            if trading_halted:
                continue

            if len(open_positions) >= limits.max_open_positions:
                continue

            signal: TradeSignal = strategy.generate(row)
            if signal.side == Signal.WAIT:
                continue

            exposure = compute_exposure(open_positions, balance)
            opened = self._open_position(signal, row, symbol, strategy, balance, exposure)
            if opened is None or opened.size == 0:
                continue

            open_positions[symbol] = opened
            exposure_snapshots.append(compute_exposure(open_positions, balance))

            closed = self._try_close_position(opened, row)
            if closed:
                balance += closed.pnl or 0.0
                daily_realized_pnl += closed.pnl or 0.0
                closed_trades.append(closed)
                del open_positions[symbol]
                equity_curve.append(self._equity_point(closed.exit_time, balance))
                exposure_snapshots.append(compute_exposure(open_positions, balance))

                binding = self.config.binding_for(symbol)
                cooldown = binding.config.get("cooldown_bars", 0) if binding else 0
                if closed.result == "LOSS" and cooldown > 0:
                    cooldown_by_symbol[symbol] = cooldown

                if self._daily_loss_limit_hit(daily_start_balance, daily_realized_pnl):
                    trading_halted = True

        return PortfolioBacktestResult(
            initial_balance=limits.initial_balance,
            final_balance=round(balance, 2),
            trades=closed_trades,
            equity_curve=equity_curve,
            exposure_snapshots=exposure_snapshots,
        )

    def _build_event_stream(self, prepared_data: dict[str, pd.DataFrame]) -> list[SymbolBarEvent]:
        events: list[SymbolBarEvent] = []
        for symbol, df in prepared_data.items():
            for _, row in df.iterrows():
                events.append(SymbolBarEvent(time=row["time"], symbol=symbol, row=row))
        events.sort(key=lambda event: event.time)
        return events

    def _daily_loss_limit_hit(
        self,
        daily_start_balance: float,
        daily_realized_pnl: float,
    ) -> bool:
        if daily_start_balance <= 0:
            return False
        loss_pct = daily_realized_pnl / daily_start_balance
        return loss_pct <= -self.limits.max_daily_loss_pct

    @staticmethod
    def _has_nan_indicators(row: pd.Series, indicator_columns: tuple[str, ...]) -> bool:
        return any(pd.isna(row[col]) for col in indicator_columns)

    @staticmethod
    def _equity_point(time: datetime | None, balance: float) -> dict[str, Any]:
        return {"time": time, "balance": round(balance, 2)}

    def _open_position(
        self,
        signal: TradeSignal,
        row: pd.Series,
        symbol: str,
        strategy: Strategy,
        balance: float,
        exposure: ExposureSummary,
    ) -> PortfolioPosition | None:
        entry = row["close"]
        atr = row["atr"]
        limits = self.limits

        if signal.side == Signal.BUY:
            stop_loss = entry - atr * limits.stop_atr_multiplier
            take_profit = entry + atr * limits.take_profit_atr_multiplier
            side = "BUY"
        else:
            stop_loss = entry + atr * limits.stop_atr_multiplier
            take_profit = entry - atr * limits.take_profit_atr_multiplier
            side = "SELL"

        symbol_risk = exposure.risk_by_symbol.get(symbol, 0.0)
        size = calculate_portfolio_position_size(
            balance=balance,
            entry=entry,
            stop_loss=stop_loss,
            max_symbol_risk_pct=limits.max_symbol_risk_pct,
            max_total_risk_pct=limits.max_total_risk_pct,
            current_total_risk=exposure.total_open_risk,
            current_symbol_risk=symbol_risk,
        )
        if size == 0:
            return None

        risk_amount = position_risk_amount(entry, stop_loss, size)
        binding = self.config.binding_for(symbol)

        return PortfolioPosition(
            symbol=symbol,
            strategy_name=binding.strategy_name if binding else "unknown",
            side=side,
            entry_time=row["time"],
            entry_price=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            size=size,
            risk_amount=risk_amount,
        )

    def _try_close_position(
        self,
        position: PortfolioPosition,
        row: pd.Series,
    ) -> PortfolioPosition | None:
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

        return PortfolioPosition(
            symbol=position.symbol,
            strategy_name=position.strategy_name,
            side=position.side,
            entry_time=position.entry_time,
            entry_price=position.entry_price,
            stop_loss=position.stop_loss,
            take_profit=position.take_profit,
            size=position.size,
            risk_amount=position.risk_amount,
            exit_time=row["time"],
            exit_price=exit_price,
            pnl=round(pnl, 2),
            result=result,
        )
