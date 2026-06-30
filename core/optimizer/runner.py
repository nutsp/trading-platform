from dataclasses import dataclass
from typing import Any, Callable

import pandas as pd

from core.analytics.summary import PerformanceSummary, build_summary
from core.backtest.engine import BacktestEngine
from core.backtest.result import BacktestResult
from core.strategy.base import Strategy

OPTIMIZATION_COLUMNS: tuple[str, ...] = (
    "config_name",
    "min_atr",
    "max_atr",
    "cooldown_bars",
    "max_daily_loss_pct",
    "allowed_hours_name",
    "initial_balance",
    "final_balance",
    "total_return_pct",
    "total_trades",
    "win_rate",
    "profit_factor",
    "max_drawdown_pct",
    "expectancy",
)


@dataclass(frozen=True)
class OptimizationResult:
    config_name: str
    config: dict[str, Any]
    summary: PerformanceSummary
    backtest: BacktestResult


@dataclass
class OptimizationRunner:
    engine_factory: Callable[[dict[str, Any]], BacktestEngine]
    strategy_factory: Callable[[dict[str, Any]], Strategy]

    def run_grid(
        self,
        candles: pd.DataFrame,
        parameter_sets: list[tuple[str, dict[str, Any]]],
    ) -> list[OptimizationResult]:
        results: list[OptimizationResult] = []

        for config_name, config in parameter_sets:
            strategy = self.strategy_factory(config)
            engine = self.engine_factory(config)
            backtest = engine.run(candles, strategy)
            summary = build_summary(backtest)
            results.append(
                OptimizationResult(
                    config_name=config_name,
                    config=config,
                    summary=summary,
                    backtest=backtest,
                )
            )

        return results

    @staticmethod
    def to_dataframe(results: list[OptimizationResult]) -> pd.DataFrame:
        rows = [OptimizationRunner._result_to_row(item) for item in results]
        return pd.DataFrame(rows, columns=list(OPTIMIZATION_COLUMNS))

    @staticmethod
    def _result_to_row(item: OptimizationResult) -> dict[str, Any]:
        summary = item.summary
        config = item.config
        return {
            "config_name": item.config_name,
            "min_atr": config["min_atr"],
            "max_atr": config["max_atr"],
            "cooldown_bars": config["cooldown_bars"],
            "max_daily_loss_pct": config["max_daily_loss_pct"],
            "allowed_hours_name": config["allowed_hours_name"],
            "initial_balance": summary.initial_balance,
            "final_balance": summary.final_balance,
            "total_return_pct": summary.total_return_pct,
            "total_trades": summary.total_trades,
            "win_rate": summary.win_rate,
            "profit_factor": summary.profit_factor,
            "max_drawdown_pct": summary.max_drawdown_pct,
            "expectancy": summary.expectancy,
        }

    @staticmethod
    def rank_results(results_df: pd.DataFrame) -> pd.DataFrame:
        ranked = results_df.copy()
        ranked["profit_factor_sort"] = ranked["profit_factor"].fillna(float("inf"))
        ranked = ranked.sort_values(
            by=["profit_factor_sort", "max_drawdown_pct", "total_return_pct"],
            ascending=[False, False, False],
        )
        return ranked.drop(columns=["profit_factor_sort"]).reset_index(drop=True)

    @staticmethod
    def rank_by_profit_factor(results: list[OptimizationResult]) -> list[OptimizationResult]:
        def sort_key(item: OptimizationResult) -> tuple[float, float, float]:
            pf = item.summary.profit_factor if item.summary.profit_factor is not None else float("inf")
            return (pf, item.summary.max_drawdown_pct, item.summary.total_return_pct)

        return sorted(results, key=sort_key, reverse=True)
