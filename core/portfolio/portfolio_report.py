from typing import Any

import pandas as pd

from core.portfolio.exposure import ExposureSummary
from core.portfolio.portfolio_backtest import PortfolioBacktestResult, PortfolioPosition


def _max_drawdown(equity_curve: list[dict[str, Any]]) -> float:
    if not equity_curve:
        return 0.0
    df = pd.DataFrame(equity_curve)
    peak = df["balance"].cummax()
    drawdown = (df["balance"] - peak) / peak * 100
    return round(float(drawdown.min()), 2)


def _profit_factor(trades: list[PortfolioPosition]) -> float | None:
    pnls = [t.pnl for t in trades if t.pnl is not None]
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = abs(sum(p for p in pnls if p < 0))
    if gross_loss == 0:
        return None
    return round(gross_profit / gross_loss, 4)


def _win_rate(trades: list[PortfolioPosition]) -> float:
    if not trades:
        return 0.0
    wins = sum(1 for t in trades if t.result == "WIN")
    return round(wins / len(trades) * 100, 2)


def _pnl_by_symbol(trades: list[PortfolioPosition]) -> dict[str, float]:
    totals: dict[str, float] = {}
    for trade in trades:
        totals[trade.symbol] = totals.get(trade.symbol, 0.0) + (trade.pnl or 0.0)
    return {symbol: round(pnl, 2) for symbol, pnl in totals.items()}


def _trades_by_symbol(trades: list[PortfolioPosition]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for trade in trades:
        counts[trade.symbol] = counts.get(trade.symbol, 0) + 1
    return counts


def _best_worst_symbol(pnl_by_symbol: dict[str, float]) -> tuple[str | None, str | None]:
    if not pnl_by_symbol:
        return None, None
    best = max(pnl_by_symbol, key=pnl_by_symbol.get)
    worst = min(pnl_by_symbol, key=pnl_by_symbol.get)
    return best, worst


def _exposure_summary(snapshots: list[ExposureSummary]) -> dict[str, Any]:
    if not snapshots:
        return {
            "max_total_open_risk_pct": 0.0,
            "avg_open_positions": 0.0,
            "max_buy_exposure": 0.0,
            "max_sell_exposure": 0.0,
        }

    return {
        "max_total_open_risk_pct": round(max(s.total_open_risk_pct for s in snapshots), 4),
        "avg_open_positions": round(
            sum(s.open_positions_count for s in snapshots) / len(snapshots),
            2,
        ),
        "max_buy_exposure": round(max(s.buy_exposure for s in snapshots), 2),
        "max_sell_exposure": round(max(s.sell_exposure for s in snapshots), 2),
    }


def build_portfolio_summary(result: PortfolioBacktestResult) -> dict[str, Any]:
    trades = result.trades
    pnl_by_symbol = _pnl_by_symbol(trades)
    trades_by_symbol = _trades_by_symbol(trades)
    best_symbol, worst_symbol = _best_worst_symbol(pnl_by_symbol)
    total_return_pct = 0.0
    if result.initial_balance > 0:
        total_return_pct = round(
            (result.final_balance - result.initial_balance) / result.initial_balance * 100,
            2,
        )

    return {
        "initial_balance": result.initial_balance,
        "final_balance": result.final_balance,
        "total_return_pct": total_return_pct,
        "total_trades": len(trades),
        "win_rate": _win_rate(trades),
        "profit_factor": _profit_factor(trades),
        "max_drawdown_pct": _max_drawdown(result.equity_curve),
        "best_symbol": best_symbol,
        "worst_symbol": worst_symbol,
        "trades_by_symbol": trades_by_symbol,
        "pnl_by_symbol": pnl_by_symbol,
        "exposure_summary": _exposure_summary(result.exposure_snapshots),
    }


def trades_to_records(trades: list[PortfolioPosition]) -> list[dict[str, Any]]:
    return [
        {
            "symbol": trade.symbol,
            "strategy": trade.strategy_name,
            "entry_time": trade.entry_time,
            "exit_time": trade.exit_time,
            "side": trade.side,
            "entry_price": round(trade.entry_price, 2),
            "exit_price": round(trade.exit_price, 2) if trade.exit_price else None,
            "stop_loss": round(trade.stop_loss, 2),
            "take_profit": round(trade.take_profit, 2),
            "size": round(trade.size, 6),
            "risk_amount": round(trade.risk_amount, 2),
            "pnl": trade.pnl,
            "result": trade.result,
        }
        for trade in trades
    ]
