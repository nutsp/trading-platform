import json
from typing import Any

import pandas as pd

from core.analytics.summary import PerformanceSummary
from core.backtest.position import Position
from core.backtest.result import BacktestResult


class ReportGenerator:
    def trades_to_dataframe(self, trades: list[Position]) -> pd.DataFrame:
        records = [
            {
                "entry_time": trade.entry_time,
                "exit_time": trade.exit_time,
                "side": trade.side,
                "entry_price": round(trade.entry_price, 2),
                "exit_price": round(trade.exit_price, 2) if trade.exit_price else None,
                "stop_loss": round(trade.stop_loss, 2),
                "take_profit": round(trade.take_profit, 2),
                "size": round(trade.size, 6),
                "pnl": trade.pnl,
                "result": trade.result,
            }
            for trade in trades
        ]
        return pd.DataFrame(records)

    def save_trades(self, trades: list[Position], path: str) -> None:
        self.trades_to_dataframe(trades).to_csv(path, index=False)

    def save_equity_curve(self, equity_curve: list[dict[str, Any]], path: str) -> None:
        pd.DataFrame(equity_curve).to_csv(path, index=False)

    def save_summary(self, summary: PerformanceSummary, path: str) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(summary.to_dict(), handle, indent=2)

    def save_backtest_result(
        self,
        result: BacktestResult,
        summary: PerformanceSummary,
        trades_path: str,
        equity_path: str,
        summary_path: str,
    ) -> None:
        self.save_trades(result.trades, trades_path)
        self.save_equity_curve(result.equity_curve, equity_path)
        self.save_summary(summary, summary_path)
