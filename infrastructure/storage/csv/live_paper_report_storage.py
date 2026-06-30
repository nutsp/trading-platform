import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.live_papertrade.engine import LivePaperResult
from core.live_papertrade.report import (
    build_live_summary,
    events_to_records,
    trades_to_records,
)
from core.live_papertrade.state import LivePaperState


class LivePaperReportWriter:
    def save_all(self, result: LivePaperResult, folder: Path) -> dict[str, Any]:
        folder.mkdir(parents=True, exist_ok=True)
        summary = build_live_summary(result)

        with (folder / "live_summary.json").open("w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)

        pd.DataFrame(trades_to_records(result.state.closed_trades)).to_csv(
            folder / "live_trades.csv", index=False
        )
        pd.DataFrame(result.state.equity_curve).to_csv(folder / "live_equity.csv", index=False)
        pd.DataFrame(events_to_records(result.state.events)).to_csv(
            folder / "live_events.csv", index=False
        )

        state_payload = {
            **result.state.to_snapshot(),
            "realized_pnl": result.state.realized_pnl,
            "snapshots": result.snapshots,
        }
        with (folder / "live_state.json").open("w", encoding="utf-8") as handle:
            json.dump(state_payload, handle, indent=2)

        notes = self._build_notes(summary, folder.name)
        (folder / "live_notes.md").write_text(notes, encoding="utf-8")

        return summary

    @staticmethod
    def save_state_snapshot(state: LivePaperState, folder: Path) -> None:
        with (folder / "live_state.json").open("w", encoding="utf-8") as handle:
            json.dump(state.to_snapshot(), handle, indent=2)

    @staticmethod
    def _build_notes(summary: dict[str, Any], experiment_id: str) -> str:
        return f"""# Live Paper Trading — {experiment_id}

## Session Summary

- Symbol: {summary['symbol']}
- Ticks processed: {summary['tick_count']}
- Initial balance: {summary['initial_balance']}
- Final balance: {summary['final_balance']}
- Equity: {summary['equity']}
- Total return: {summary['total_return_pct']}%
- Total trades: {summary['total_trades']}
- Win rate: {summary['win_rate']}%
- Profit factor: {summary['profit_factor']}
- Max drawdown: {summary['max_drawdown_pct']}%

## Risk Events

- Daily stops: {summary['daily_stop_count']}
- Risk rejections: {summary['risk_rejected_count']}
- Snapshots saved: {summary['snapshots_saved']}

Paper simulation only — no real orders placed.
"""
