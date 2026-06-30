from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pandas as pd

from core.analytics.summary import build_summary
from core.validation.metrics import compute_metrics
from core.validation.parameter_grid import backtest_with_params, optimize_on_candles


@dataclass(frozen=True)
class WalkForwardIteration:
    iteration: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    best_config_name: str
    best_config: dict[str, Any]
    train_profit_factor: float | None
    test_profit_factor: float | None
    train_return_pct: float
    test_return_pct: float
    train_trades: int
    test_trades: int
    test_win_rate: float
    test_max_drawdown_pct: float
    test_expectancy: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "iteration": self.iteration,
            "train_start": self.train_start,
            "train_end": self.train_end,
            "test_start": self.test_start,
            "test_end": self.test_end,
            "best_config_name": self.best_config_name,
            "min_atr": self.best_config["min_atr"],
            "max_atr": self.best_config["max_atr"],
            "cooldown_bars": self.best_config["cooldown_bars"],
            "max_daily_loss_pct": self.best_config["max_daily_loss_pct"],
            "allowed_hours_name": self.best_config["allowed_hours_name"],
            "train_profit_factor": self.train_profit_factor,
            "test_profit_factor": self.test_profit_factor,
            "train_return_pct": self.train_return_pct,
            "test_return_pct": self.test_return_pct,
            "train_trades": self.train_trades,
            "test_trades": self.test_trades,
            "test_win_rate": self.test_win_rate,
            "test_max_drawdown_pct": self.test_max_drawdown_pct,
            "test_expectancy": self.test_expectancy,
        }


@dataclass(frozen=True)
class WalkForwardResult:
    iterations: list[WalkForwardIteration]

    @property
    def average_test_profit_factor(self) -> float | None:
        values = [i.test_profit_factor for i in self.iterations if i.test_profit_factor is not None]
        if not values:
            return None
        return round(sum(values) / len(values), 4)

    @property
    def average_test_return_pct(self) -> float:
        if not self.iterations:
            return 0.0
        return round(sum(i.test_return_pct for i in self.iterations) / len(self.iterations), 2)

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([item.to_dict() for item in self.iterations])


class WalkForwardValidator:
    def __init__(
        self,
        parameter_grid: dict[str, Any],
        train_window_days: int = 90,
        test_window_days: int = 30,
        step_days: int = 30,
    ) -> None:
        self.parameter_grid = parameter_grid
        self.train_window_days = train_window_days
        self.test_window_days = test_window_days
        self.step_days = step_days

    def run(self, df: pd.DataFrame) -> WalkForwardResult:
        sorted_df = df.sort_values("time", ascending=True).reset_index(drop=True)
        data_start = pd.Timestamp(sorted_df["time"].min()).normalize()
        data_end = pd.Timestamp(sorted_df["time"].max()).normalize()

        iterations: list[WalkForwardIteration] = []
        train_start = data_start
        iteration = 0

        while True:
            train_end = train_start + timedelta(days=self.train_window_days)
            test_end = train_end + timedelta(days=self.test_window_days)

            if test_end > data_end + timedelta(days=1):
                break

            train_df = self._slice(sorted_df, train_start, train_end)
            test_df = self._slice(sorted_df, train_end, test_end)

            if train_df.empty or test_df.empty:
                train_start += timedelta(days=self.step_days)
                continue

            best = optimize_on_candles(train_df, self.parameter_grid)
            train_result = backtest_with_params(train_df, best.config)
            test_result = backtest_with_params(test_df, best.config)

            train_summary = build_summary(train_result)
            test_summary = build_summary(test_result)
            test_metrics = compute_metrics(test_result)

            iterations.append(
                WalkForwardIteration(
                    iteration=iteration + 1,
                    train_start=train_start.date().isoformat(),
                    train_end=train_end.date().isoformat(),
                    test_start=train_end.date().isoformat(),
                    test_end=test_end.date().isoformat(),
                    best_config_name=best.config_name,
                    best_config=best.config,
                    train_profit_factor=train_summary.profit_factor,
                    test_profit_factor=test_summary.profit_factor,
                    train_return_pct=train_summary.total_return_pct,
                    test_return_pct=test_summary.total_return_pct,
                    train_trades=train_summary.total_trades,
                    test_trades=test_summary.total_trades,
                    test_win_rate=test_metrics.win_rate,
                    test_max_drawdown_pct=test_metrics.max_drawdown_pct,
                    test_expectancy=test_metrics.expectancy,
                )
            )

            iteration += 1
            train_start += timedelta(days=self.step_days)

        return WalkForwardResult(iterations=iterations)

    @staticmethod
    def _slice(df: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        times = pd.to_datetime(df["time"])
        mask = (times >= start) & (times < end)
        return df.loc[mask].reset_index(drop=True)
