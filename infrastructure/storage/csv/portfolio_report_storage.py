import json
from pathlib import Path
from typing import Any

import pandas as pd

from core.portfolio.portfolio_backtest import PortfolioBacktestResult
from core.portfolio.portfolio_report import build_portfolio_summary, trades_to_records


class PortfolioReportWriter:
    def save_summary(self, summary: dict[str, Any], path: str | Path) -> None:
        with Path(path).open("w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)

    def save_trades(self, result: PortfolioBacktestResult, path: str | Path) -> None:
        pd.DataFrame(trades_to_records(result.trades)).to_csv(path, index=False)

    def save_equity(self, result: PortfolioBacktestResult, path: str | Path) -> None:
        pd.DataFrame(result.equity_curve).to_csv(path, index=False)

    def save_correlation(self, correlation: pd.DataFrame, path: str | Path) -> None:
        correlation.to_csv(path)

    def save_notes(
        self,
        summary: dict[str, Any],
        experiment_id: str,
        path: str | Path,
    ) -> None:
        notes = f"""# Portfolio Backtest — {experiment_id}

## Summary

- Initial balance: {summary['initial_balance']}
- Final balance: {summary['final_balance']}
- Total return: {summary['total_return_pct']}%
- Total trades: {summary['total_trades']}
- Win rate: {summary['win_rate']}%
- Profit factor: {summary['profit_factor']}
- Max drawdown: {summary['max_drawdown_pct']}%

## Symbol Performance

- Best symbol: **{summary['best_symbol']}** ({summary['pnl_by_symbol'].get(summary['best_symbol'], 0)} PnL)
- Worst symbol: **{summary['worst_symbol']}** ({summary['pnl_by_symbol'].get(summary['worst_symbol'], 0)} PnL)

### PnL by Symbol

"""
        for symbol, pnl in summary["pnl_by_symbol"].items():
            trades = summary["trades_by_symbol"].get(symbol, 0)
            notes += f"- {symbol}: {pnl} PnL ({trades} trades)\n"

        exposure = summary["exposure_summary"]
        notes += f"""
## Risk Exposure

- Max total open risk: {exposure['max_total_open_risk_pct'] * 100:.2f}%
- Avg open positions: {exposure['avg_open_positions']}
- Max buy exposure: {exposure['max_buy_exposure']}
- Max sell exposure: {exposure['max_sell_exposure']}

## Assessment

Review correlation.csv and compare portfolio drawdown against single-symbol backtests.
"""
        Path(path).write_text(notes, encoding="utf-8")
