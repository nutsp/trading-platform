from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class PaperPosition:
    symbol: str
    side: str
    entry_time: datetime
    entry_price: float
    stop_loss: float
    take_profit: float
    size: float
    unrealized_pnl: float = 0.0
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    result: Optional[str] = None
