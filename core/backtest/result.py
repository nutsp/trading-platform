from dataclasses import dataclass, field
from typing import Any

from core.backtest.position import Position


@dataclass
class BacktestResult:
    initial_balance: float
    final_balance: float
    trades: list[Position] = field(default_factory=list)
    equity_curve: list[dict[str, Any]] = field(default_factory=list)
