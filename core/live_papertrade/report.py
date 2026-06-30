import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.live_papertrade.engine import LivePaperResult
from core.live_papertrade.state import LivePaperEvent, LivePaperState
from core.papertrade.position import PaperPosition


def _max_drawdown(equity_curve: list[dict[str, Any]]) -> float:
    if not equity_curve:
        return 0.0
    df = pd.DataFrame(equity_curve)
    col = "equity" if "equity" in df.columns else "balance"
    peak = df[col].cummax()
    drawdown = (df[col] - peak) / peak * 100
    return round(float(drawdown.min()), 2)


def _profit_factor(trades: list[PaperPosition]) -> float | None:
    pnls = [t.pnl for t in trades if t.pnl is not None]
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = abs(sum(p for p in pnls if p < 0))
    if gross_loss == 0:
        return None
    return round(gross_profit / gross_loss, 4)


def _win_rate(trades: list[PaperPosition]) -> float:
    if not trades:
        return 0.0
    wins = sum(1 for t in trades if t.result == "WIN")
    return round(wins / len(trades) * 100, 2)


def build_live_summary(result: LivePaperResult) -> dict[str, Any]:
    state = result.state
    total_return_pct = 0.0
    if state.initial_balance > 0:
        total_return_pct = round(
            (state.balance - state.initial_balance) / state.initial_balance * 100,
            2,
        )

    return {
        "symbol": state.symbol,
        "initial_balance": state.initial_balance,
        "final_balance": round(state.balance, 2),
        "equity": round(state.equity, 2),
        "total_return_pct": total_return_pct,
        "realized_pnl": round(state.realized_pnl, 2),
        "unrealized_pnl": round(state.unrealized_pnl, 2),
        "total_trades": len(state.closed_trades),
        "win_rate": _win_rate(state.closed_trades),
        "profit_factor": _profit_factor(state.closed_trades),
        "max_drawdown_pct": _max_drawdown(state.equity_curve),
        "tick_count": state.tick_count,
        "daily_stop_count": state.daily_stop_count,
        "risk_rejected_count": state.risk_rejected_count,
        "snapshots_saved": len(result.snapshots),
    }


def trades_to_records(trades: list[PaperPosition]) -> list[dict[str, Any]]:
    return [
        {
            "symbol": trade.symbol,
            "entry_time": trade.entry_time,
            "exit_time": trade.exit_time,
            "side": trade.side,
            "entry_price": round(trade.entry_price, 6),
            "exit_price": round(trade.exit_price, 6) if trade.exit_price else None,
            "stop_loss": round(trade.stop_loss, 6),
            "take_profit": round(trade.take_profit, 6),
            "size": round(trade.size, 6),
            "pnl": trade.pnl,
            "result": trade.result,
        }
        for trade in trades
    ]


def events_to_records(events: list[LivePaperEvent]) -> list[dict[str, Any]]:
    return [event.to_dict() for event in events]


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
