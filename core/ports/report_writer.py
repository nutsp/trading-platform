from typing import Any, Protocol

from core.analytics.summary import PerformanceSummary
from core.backtest.position import Position
from core.backtest.result import BacktestResult


class ReportWriter(Protocol):
    def save_trades(self, trades: list[Position], path: str) -> None: ...

    def save_equity_curve(self, equity_curve: list[dict[str, Any]], path: str) -> None: ...

    def save_summary(self, summary: PerformanceSummary, path: str) -> None: ...

    def save_backtest_result(
        self,
        result: BacktestResult,
        summary: PerformanceSummary,
        trades_path: str,
        equity_path: str,
        summary_path: str,
    ) -> None: ...
