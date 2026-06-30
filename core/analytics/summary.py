from dataclasses import dataclass
from typing import Any

import pandas as pd

from core.backtest.position import Position
from core.backtest.result import BacktestResult


@dataclass(frozen=True)
class PerformanceSummary:
    initial_balance: float
    final_balance: float
    total_return_pct: float
    win_rate: float
    profit_factor: float | None
    average_win: float
    average_loss: float
    largest_win: float
    largest_loss: float
    average_trade: float
    max_drawdown_pct: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    expectancy: float
    consecutive_wins: int
    consecutive_losses: int
    trades_per_day: float
    total_trades: int
    wins: int
    losses: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "initial_balance": self.initial_balance,
            "final_balance": self.final_balance,
            "total_return_pct": self.total_return_pct,
            "win_rate": self.win_rate,
            "profit_factor": self.profit_factor,
            "average_win": self.average_win,
            "average_loss": self.average_loss,
            "largest_win": self.largest_win,
            "largest_loss": self.largest_loss,
            "average_trade": self.average_trade,
            "max_drawdown_pct": self.max_drawdown_pct,
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "expectancy": self.expectancy,
            "consecutive_wins": self.consecutive_wins,
            "consecutive_losses": self.consecutive_losses,
            "trades_per_day": self.trades_per_day,
            "total_trades": self.total_trades,
            "wins": self.wins,
            "losses": self.losses,
        }


def _max_consecutive(trades: list[Position], result_type: str) -> int:
    max_streak = 0
    current_streak = 0
    for trade in trades:
        if trade.result == result_type:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 0
    return max_streak


def _positions_to_records(trades: list[Position]) -> list[dict[str, Any]]:
    return [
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


def build_summary(result: BacktestResult) -> PerformanceSummary:
    trades = result.trades
    total_trades = len(trades)
    wins = sum(1 for trade in trades if trade.result == "WIN")
    losses = sum(1 for trade in trades if trade.result == "LOSS")
    win_rate = (wins / total_trades * 100) if total_trades > 0 else 0.0

    total_return_pct = (
        (result.final_balance - result.initial_balance) / result.initial_balance * 100
    )

    equity_df = pd.DataFrame(result.equity_curve)
    max_drawdown_pct = 0.0
    if not equity_df.empty:
        equity_df["peak"] = equity_df["balance"].cummax()
        equity_df["drawdown_pct"] = (
            (equity_df["balance"] - equity_df["peak"]) / equity_df["peak"] * 100
        )
        max_drawdown_pct = float(equity_df["drawdown_pct"].min())

    pnls = [trade.pnl for trade in trades if trade.pnl is not None]
    winning_pnls = [p for p in pnls if p > 0]
    losing_pnls = [p for p in pnls if p < 0]

    gross_profit = sum(winning_pnls)
    gross_loss = abs(sum(losing_pnls))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else None

    avg_win = sum(winning_pnls) / len(winning_pnls) if winning_pnls else 0.0
    avg_loss = sum(losing_pnls) / len(losing_pnls) if losing_pnls else 0.0
    win_prob = wins / total_trades if total_trades > 0 else 0.0
    loss_prob = losses / total_trades if total_trades > 0 else 0.0
    expectancy = (win_prob * avg_win) + (loss_prob * avg_loss)

    trades_df = pd.DataFrame(_positions_to_records(trades)) if trades else pd.DataFrame()
    trades_per_day = 0.0
    if not trades_df.empty:
        exit_days = pd.to_datetime(trades_df["exit_time"]).dt.date
        trading_days = exit_days.nunique()
        trades_per_day = round(total_trades / trading_days, 2) if trading_days > 0 else 0.0

    return PerformanceSummary(
        initial_balance=result.initial_balance,
        final_balance=result.final_balance,
        total_return_pct=round(total_return_pct, 2),
        win_rate=round(win_rate, 2),
        profit_factor=round(profit_factor, 2) if profit_factor is not None else None,
        average_win=round(avg_win, 2),
        average_loss=round(avg_loss, 2),
        largest_win=round(max(winning_pnls), 2) if winning_pnls else 0.0,
        largest_loss=round(min(losing_pnls), 2) if losing_pnls else 0.0,
        average_trade=round(sum(pnls) / len(pnls), 2) if pnls else 0.0,
        max_drawdown_pct=round(max_drawdown_pct, 2),
        sharpe_ratio=None,
        sortino_ratio=None,
        expectancy=round(expectancy, 2),
        consecutive_wins=_max_consecutive(trades, "WIN"),
        consecutive_losses=_max_consecutive(trades, "LOSS"),
        trades_per_day=trades_per_day,
        total_trades=total_trades,
        wins=wins,
        losses=losses,
    )
