import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.papertrade.engine import PaperTradingResult
from core.papertrade.report import build_paper_summary, events_to_records, trades_to_records


class PaperReportWriter:
    def save_summary(self, summary: dict[str, Any], path: str | Path) -> None:
        with Path(path).open("w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)

    def save_trades(self, result: PaperTradingResult, path: str | Path) -> None:
        pd.DataFrame(trades_to_records(result.account.closed_positions)).to_csv(path, index=False)

    def save_equity(self, result: PaperTradingResult, path: str | Path) -> None:
        pd.DataFrame(result.equity_curve).to_csv(path, index=False)

    def save_events(self, result: PaperTradingResult, path: str | Path) -> None:
        pd.DataFrame(events_to_records(result.events)).to_csv(path, index=False)

    def save_notes(
        self,
        summary: dict[str, Any],
        experiment_id: str,
        symbol: str,
        path: str | Path,
    ) -> None:
        notes = f"""# Paper Trading — {experiment_id}

## Symbol

{symbol}

## Summary

- Initial balance: {summary['initial_balance']}
- Final balance: {summary['final_balance']}
- Equity: {summary['equity']}
- Total return: {summary['total_return_pct']}%
- Realized PnL: {summary['realized_pnl']}
- Unrealized PnL: {summary['unrealized_pnl']}
- Total trades: {summary['total_trades']}
- Win rate: {summary['win_rate']}%
- Profit factor: {summary['profit_factor']}
- Max drawdown: {summary['max_drawdown_pct']}%

## Risk Events

- Daily stops: {summary['daily_stop_count']}
- Risk rejections: {summary['risk_rejected_count']}
- Open positions at end: {summary['open_positions']}

## Notes

Paper trading simulation — no real orders placed.
Review paper_events.csv for the full event log.
"""
        Path(path).write_text(notes, encoding="utf-8")
