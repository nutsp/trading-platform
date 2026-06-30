from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any

import pandas as pd

from core.papertrade.position import PaperPosition


class LiveEventType(Enum):
    START = "START"
    CANDLE_RECEIVED = "CANDLE_RECEIVED"
    SIGNAL = "SIGNAL"
    ORDER_OPENED = "ORDER_OPENED"
    ORDER_CLOSED = "ORDER_CLOSED"
    RISK_REJECTED = "RISK_REJECTED"
    DAILY_STOP = "DAILY_STOP"
    EQUITY_UPDATE = "EQUITY_UPDATE"
    SNAPSHOT_SAVED = "SNAPSHOT_SAVED"
    STOP = "STOP"


@dataclass
class LivePaperEvent:
    time: datetime
    event_type: LiveEventType
    symbol: str
    message: str
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "time": self.time.isoformat(),
            "event_type": self.event_type.value,
            "symbol": self.symbol,
            "message": self.message,
            "data": self.data,
        }


@dataclass
class LivePaperState:
    symbol: str
    initial_balance: float
    balance: float
    equity: float
    open_position: PaperPosition | None = None
    closed_trades: list[PaperPosition] = field(default_factory=list)
    events: list[LivePaperEvent] = field(default_factory=list)
    candle_buffer: list[dict[str, Any]] = field(default_factory=list)
    equity_curve: list[dict[str, Any]] = field(default_factory=list)
    daily_realized_pnl: float = 0.0
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    current_day: date | None = None
    tick_count: int = 0
    daily_stop_count: int = 0
    risk_rejected_count: int = 0
    _daily_start_balance: float = field(default=0.0, repr=False)
    _trading_halted: bool = field(default=False, repr=False)
    _cooldown_remaining: int = field(default=0, repr=False)

    def __post_init__(self) -> None:
        self._daily_start_balance = self.balance

    def add_candle(self, candle: dict[str, Any]) -> None:
        self.candle_buffer.append(candle)

    def candle_dataframe(self) -> pd.DataFrame:
        if not self.candle_buffer:
            return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
        return pd.DataFrame(self.candle_buffer)

    def has_open_position(self) -> bool:
        return self.open_position is not None

    def reset_daily_if_needed(self, day: date) -> None:
        if self.current_day != day:
            self.current_day = day
            self.daily_realized_pnl = 0.0
            self._daily_start_balance = self.balance
            self._trading_halted = False

    def record_event(
        self,
        time: datetime,
        event_type: LiveEventType,
        message: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        self.events.append(
            LivePaperEvent(
                time=time,
                event_type=event_type,
                symbol=self.symbol,
                message=message,
                data=data or {},
            )
        )

    def daily_loss_limit_hit(self, max_daily_loss_pct: float) -> bool:
        if self._daily_start_balance <= 0:
            return False
        loss_pct = self.daily_realized_pnl / self._daily_start_balance
        return loss_pct <= -max_daily_loss_pct

    def halt_trading(self) -> None:
        self._trading_halted = True

    @property
    def trading_halted(self) -> bool:
        return self._trading_halted

    def to_snapshot(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "balance": round(self.balance, 2),
            "equity": round(self.equity, 2),
            "tick_count": self.tick_count,
            "open_position": self.open_position is not None,
            "closed_trades": len(self.closed_trades),
            "daily_realized_pnl": round(self.daily_realized_pnl, 2),
            "trading_halted": self._trading_halted,
        }
