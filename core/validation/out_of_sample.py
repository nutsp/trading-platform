from dataclasses import dataclass
from typing import Any

import pandas as pd

from core.analytics.summary import build_summary
from core.validation.metrics import ValidationMetrics, compute_metrics
from core.validation.parameter_grid import backtest_with_params, optimize_on_candles


@dataclass(frozen=True)
class OutOfSampleResult:
    best_config_name: str
    best_config: dict[str, Any]
    train_metrics: ValidationMetrics
    test_metrics: ValidationMetrics
    train_summary: dict[str, Any]
    test_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "best_config_name": self.best_config_name,
            "best_config": {
                key: value
                for key, value in self.best_config.items()
                if key != "allowed_hours"
            },
            "train": self.train_metrics.to_dict(),
            "test": {
                "total_return_pct": self.test_metrics.total_return_pct,
                "win_rate": self.test_metrics.win_rate,
                "profit_factor": self.test_metrics.profit_factor,
                "max_drawdown_pct": self.test_metrics.max_drawdown_pct,
                "total_trades": self.test_metrics.total_trades,
                "expectancy": self.test_metrics.expectancy,
                "sharpe_ratio": self.test_metrics.sharpe_ratio,
                "sortino_ratio": self.test_metrics.sortino_ratio,
            },
        }


class OutOfSampleValidator:
    def __init__(self, parameter_grid: dict[str, Any]) -> None:
        self.parameter_grid = parameter_grid

    def run(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
    ) -> OutOfSampleResult:
        best = optimize_on_candles(train_df, self.parameter_grid)
        frozen_params = best.config

        train_result = backtest_with_params(train_df, frozen_params)
        test_result = backtest_with_params(test_df, frozen_params)

        return OutOfSampleResult(
            best_config_name=best.config_name,
            best_config=frozen_params,
            train_metrics=compute_metrics(train_result),
            test_metrics=compute_metrics(test_result),
            train_summary=build_summary(train_result).to_dict(),
            test_summary=build_summary(test_result).to_dict(),
        )
