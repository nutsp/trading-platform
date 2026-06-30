from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Position:
    side: str
    entry_time: datetime
    entry_price: float
    stop_loss: float
    take_profit: float
    size: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    result: Optional[str] = None
