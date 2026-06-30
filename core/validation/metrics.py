from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from core.backtest.position import Position
from core.backtest.result import BacktestResult


@dataclass(frozen=True)
class ValidationMetrics:
    profit_factor: float | None
    max_drawdown_pct: float
    win_rate: float
    total_return_pct: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    calmar_ratio: float | None
    recovery_factor: float | None
    expectancy: float
    ulcer_index: float
    average_holding_time_hours: float
    average_trade: float
    consecutive_wins: int
    consecutive_losses: int
    total_trades: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "profit_factor": self.profit_factor,
            "max_drawdown_pct": self.max_drawdown_pct,
            "win_rate": self.win_rate,
            "total_return_pct": self.total_return_pct,
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "calmar_ratio": self.calmar_ratio,
            "recovery_factor": self.recovery_factor,
            "expectancy": self.expectancy,
            "ulcer_index": self.ulcer_index,
            "average_holding_time_hours": self.average_holding_time_hours,
            "average_trade": self.average_trade,
            "consecutive_wins": self.consecutive_wins,
            "consecutive_losses": self.consecutive_losses,
            "total_trades": self.total_trades,
        }


def profit_factor(trades: list[Position]) -> float | None:
    pnls = [t.pnl for t in trades if t.pnl is not None]
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = abs(sum(p for p in pnls if p < 0))
    if gross_loss == 0:
        return None
    return round(gross_profit / gross_loss, 4)


def max_drawdown(equity_curve: list[dict[str, Any]]) -> float:
    if not equity_curve:
        return 0.0
    df = pd.DataFrame(equity_curve)
    peak = df["balance"].cummax()
    drawdown = (df["balance"] - peak) / peak * 100
    return round(float(drawdown.min()), 2)


def win_rate(trades: list[Position]) -> float:
    if not trades:
        return 0.0
    wins = sum(1 for t in trades if t.result == "WIN")
    return round(wins / len(trades) * 100, 2)


def total_return_pct(result: BacktestResult) -> float:
    if result.initial_balance == 0:
        return 0.0
    return round(
        (result.final_balance - result.initial_balance) / result.initial_balance * 100,
        2,
    )


def _trade_returns(trades: list[Position], initial_balance: float) -> list[float]:
    if not trades or initial_balance == 0:
        return []
    return [(t.pnl or 0.0) / initial_balance for t in trades]


def sharpe_ratio(trades: list[Position], initial_balance: float, periods_per_year: int = 252) -> float | None:
    returns = _trade_returns(trades, initial_balance)
    if len(returns) < 2:
        return None
    std = float(np.std(returns, ddof=1))
    if std == 0:
        return None
    return round(float(np.mean(returns)) / std * np.sqrt(periods_per_year), 4)


def sortino_ratio(trades: list[Position], initial_balance: float, periods_per_year: int = 252) -> float | None:
    returns = _trade_returns(trades, initial_balance)
    if len(returns) < 2:
        return None
    downside = [r for r in returns if r < 0]
    if not downside:
        return None
    downside_std = float(np.std(downside, ddof=1))
    if downside_std == 0:
        return None
    return round(float(np.mean(returns)) / downside_std * np.sqrt(periods_per_year), 4)


def calmar_ratio(total_return: float, max_dd_pct: float) -> float | None:
    if max_dd_pct == 0:
        return None
    return round(total_return / abs(max_dd_pct), 4)


def recovery_factor(result: BacktestResult, max_dd_pct: float) -> float | None:
    net_profit = result.final_balance - result.initial_balance
    max_dd_dollars = abs(max_dd_pct / 100 * result.initial_balance)
    if max_dd_dollars == 0:
        return None
    return round(net_profit / max_dd_dollars, 4)


def expectancy(trades: list[Position]) -> float:
    pnls = [t.pnl for t in trades if t.pnl is not None]
    if not pnls:
        return 0.0
    return round(float(np.mean(pnls)), 2)


def ulcer_index(equity_curve: list[dict[str, Any]]) -> float:
    if not equity_curve:
        return 0.0
    df = pd.DataFrame(equity_curve)
    peak = df["balance"].cummax()
    drawdown_pct = (df["balance"] - peak) / peak * 100
    return round(float(np.sqrt(np.mean(np.square(drawdown_pct)))), 4)


def average_holding_time_hours(trades: list[Position]) -> float:
    durations: list[float] = []
    for trade in trades:
        if trade.exit_time is None:
            continue
        delta = pd.Timestamp(trade.exit_time) - pd.Timestamp(trade.entry_time)
        durations.append(delta.total_seconds() / 3600)
    if not durations:
        return 0.0
    return round(float(np.mean(durations)), 2)


def average_trade(trades: list[Position]) -> float:
    return expectancy(trades)


def consecutive_wins(trades: list[Position]) -> int:
    return _max_consecutive(trades, "WIN")


def consecutive_losses(trades: list[Position]) -> int:
    return _max_consecutive(trades, "LOSS")


def _max_consecutive(trades: list[Position], result_type: str) -> int:
    max_streak = 0
    current = 0
    for trade in trades:
        if trade.result == result_type:
            current += 1
            max_streak = max(max_streak, current)
        else:
            current = 0
    return max_streak


def compute_metrics(result: BacktestResult) -> ValidationMetrics:
    trades = result.trades
    dd = max_drawdown(result.equity_curve)
    ret = total_return_pct(result)
    return ValidationMetrics(
        profit_factor=profit_factor(trades),
        max_drawdown_pct=dd,
        win_rate=win_rate(trades),
        total_return_pct=ret,
        sharpe_ratio=sharpe_ratio(trades, result.initial_balance),
        sortino_ratio=sortino_ratio(trades, result.initial_balance),
        calmar_ratio=calmar_ratio(ret, dd),
        recovery_factor=recovery_factor(result, dd),
        expectancy=expectancy(trades),
        ulcer_index=ulcer_index(result.equity_curve),
        average_holding_time_hours=average_holding_time_hours(trades),
        average_trade=average_trade(trades),
        consecutive_wins=consecutive_wins(trades),
        consecutive_losses=consecutive_losses(trades),
        total_trades=len(trades),
    )


@dataclass(frozen=True)
class ValidationScore:
    score: int
    verdict: str
    assessment: str
    breakdown: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "validation_score": self.score,
            "verdict": self.verdict,
            "assessment": self.assessment,
            "breakdown": self.breakdown,
        }


def compute_validation_score(
    oos_metrics: ValidationMetrics,
    monte_carlo_ruin_probability: float,
    pass_threshold: int = 70,
) -> ValidationScore:
    breakdown: dict[str, int] = {}
    score = 0

    pf = oos_metrics.profit_factor or 0.0
    if pf > 1.2:
        breakdown["profit_factor"] = 25
        score += 25

    if abs(oos_metrics.max_drawdown_pct) < 15:
        breakdown["drawdown"] = 20
        score += 20

    if oos_metrics.win_rate > 35:
        breakdown["win_rate"] = 10
        score += 10

    if oos_metrics.total_return_pct > 10:
        breakdown["return"] = 20
        score += 20

    sharpe = oos_metrics.sharpe_ratio or 0.0
    if sharpe > 1:
        breakdown["sharpe"] = 15
        score += 15

    if monte_carlo_ruin_probability < 0.05:
        breakdown["monte_carlo_ruin"] = 10
        score += 10

    verdict = "PASS" if score >= pass_threshold else "FAIL"
    assessment = _determine_assessment(score, pf, monte_carlo_ruin_probability, verdict)

    return ValidationScore(
        score=score,
        verdict=verdict,
        assessment=assessment,
        breakdown=breakdown,
    )


def _determine_assessment(
    score: int,
    profit_factor: float,
    ruin_probability: float,
    verdict: str,
) -> str:
    if verdict == "FAIL":
        if profit_factor < 1.0 or ruin_probability > 0.15:
            return "Overfitted"
        return "Needs improvement"

    if score >= 85 and profit_factor >= 1.15 and ruin_probability < 0.05:
        return "Tradable"

    if score >= 70:
        return "Stable"

    return "Needs improvement"


def build_validation_summary(
    walk_forward_pf: float | None,
    walk_forward_return: float,
    out_of_sample_pf: float | None,
    out_of_sample_return: float,
    monte_carlo_ruin_probability: float,
    validation_score: ValidationScore,
) -> dict[str, Any]:
    return {
        "walk_forward_pf": walk_forward_pf,
        "walk_forward_return": walk_forward_return,
        "out_of_sample_pf": out_of_sample_pf,
        "out_of_sample_return": out_of_sample_return,
        "monte_carlo_probability_of_ruin": round(monte_carlo_ruin_probability, 4),
        "validation_score": validation_score.score,
        "verdict": validation_score.verdict,
        "assessment": validation_score.assessment,
        "score_breakdown": validation_score.breakdown,
    }
