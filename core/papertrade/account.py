from dataclasses import dataclass, field
from datetime import date
from typing import Any

from core.papertrade.position import PaperPosition


@dataclass
class PaperAccount:
    initial_balance: float
    balance: float
    equity: float
    max_open_positions: int = 1
    open_positions: dict[str, PaperPosition] = field(default_factory=dict)
    closed_positions: list[PaperPosition] = field(default_factory=list)
    daily_realized_pnl: float = 0.0
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    _current_day: date | None = field(default=None, repr=False)
    _daily_start_balance: float = field(default=0.0, repr=False)

    def __post_init__(self) -> None:
        self._daily_start_balance = self.balance

    def reset_daily(self, day: date) -> None:
        if self._current_day != day:
            self._current_day = day
            self.daily_realized_pnl = 0.0
            self._daily_start_balance = self.balance

    def can_open_position(self, symbol: str) -> bool:
        if symbol in self.open_positions:
            return False
        return len(self.open_positions) < self.max_open_positions

    def open_position(self, position: PaperPosition) -> None:
        if not self.can_open_position(position.symbol):
            raise ValueError(f"Cannot open position for {position.symbol}")
        self.open_positions[position.symbol] = position

    def close_position(self, symbol: str, exit_price: float, exit_time: Any, result: str) -> PaperPosition:
        position = self.open_positions.pop(symbol)
        if position.side == "BUY":
            pnl = (exit_price - position.entry_price) * position.size
        else:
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
            exit_time=exit_time,
            exit_price=round(exit_price, 6),
            pnl=pnl,
            result=result,
        )
        self.balance += pnl
        self.realized_pnl += pnl
        self.daily_realized_pnl += pnl
        self.closed_positions.append(closed)
        return closed

    def update_equity(self, mark_prices: dict[str, float]) -> None:
        unrealized = 0.0
        for symbol, position in self.open_positions.items():
            mark = mark_prices.get(symbol, position.entry_price)
            if position.side == "BUY":
                position.unrealized_pnl = round((mark - position.entry_price) * position.size, 2)
            else:
                position.unrealized_pnl = round((position.entry_price - mark) * position.size, 2)
            unrealized += position.unrealized_pnl
        self.unrealized_pnl = round(unrealized, 2)
        self.equity = round(self.balance + self.unrealized_pnl, 2)

    def daily_loss_limit_hit(self, max_daily_loss_pct: float) -> bool:
        if self._daily_start_balance <= 0:
            return False
        loss_pct = self.daily_realized_pnl / self._daily_start_balance
        return loss_pct <= -max_daily_loss_pct
