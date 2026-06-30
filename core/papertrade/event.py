from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(Enum):
    SIGNAL = "SIGNAL"
    ORDER_OPENED = "ORDER_OPENED"
    ORDER_CLOSED = "ORDER_CLOSED"
    RISK_REJECTED = "RISK_REJECTED"
    DAILY_STOP = "DAILY_STOP"
    EQUITY_UPDATE = "EQUITY_UPDATE"


@dataclass(frozen=True)
class PaperEvent:
    time: datetime
    event_type: EventType
    symbol: str
    message: str
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "time": self.time.isoformat() if self.time else None,
            "event_type": self.event_type.value,
            "symbol": self.symbol,
            "message": self.message,
            "data": self.data,
        }
