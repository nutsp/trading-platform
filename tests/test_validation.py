import pandas as pd
import pytest

from core.validation.splitter import DatasetSplitter
from core.validation.monte_carlo import MonteCarloValidator
from core.validation.metrics import compute_validation_score, profit_factor
from core.backtest.position import Position
from datetime import datetime


def _sample_candles(n: int = 100) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=n, freq="15min"),
            "open": [100.0] * n,
            "high": [101.0] * n,
            "low": [99.0] * n,
            "close": [100.5] * n,
            "volume": [1000] * n,
        }
    )


def test_dataset_splitter_preserves_time_order() -> None:
    df = _sample_candles(100)
    train, test = DatasetSplitter(0.7, 0.3).split(df)
    assert len(train) == 70
    assert len(test) == 30
    assert train["time"].max() <= test["time"].min()


def test_dataset_splitter_never_shuffles() -> None:
    df = _sample_candles(10)
    train, _ = DatasetSplitter(0.5, 0.5).split(df)
    assert train.iloc[0]["time"] == df.iloc[0]["time"]


def test_profit_factor_calculation() -> None:
    trades = [
        Position("BUY", datetime(2026, 1, 1), 100, 98, 104, 1, pnl=10, result="WIN"),
        Position("BUY", datetime(2026, 1, 2), 100, 98, 104, 1, pnl=-5, result="LOSS"),
    ]
    assert profit_factor(trades) == pytest.approx(2.0)


def test_monte_carlo_runs_simulations() -> None:
    trades = [
        Position("BUY", datetime(2026, 1, i), 100, 98, 104, 1, pnl=pnl, result="WIN" if pnl > 0 else "LOSS")
        for i, pnl in enumerate([10, -5, 8, -3, 6], start=1)
    ]
    result = MonteCarloValidator(simulations=100, random_seed=42).run(trades, 1000.0)
    assert result.simulations == 100
    assert len(result.simulation_returns) == 100
    assert 0 <= result.probability_of_ruin <= 1


def test_validation_score_pass_fail() -> None:
    from core.validation.metrics import ValidationMetrics

    metrics = ValidationMetrics(
        profit_factor=1.5,
        max_drawdown_pct=-10.0,
        win_rate=40.0,
        total_return_pct=15.0,
        sharpe_ratio=1.2,
        sortino_ratio=1.5,
        calmar_ratio=1.5,
        recovery_factor=1.5,
        expectancy=1.0,
        ulcer_index=5.0,
        average_holding_time_hours=2.0,
        average_trade=1.0,
        consecutive_wins=3,
        consecutive_losses=2,
        total_trades=50,
    )
    score = compute_validation_score(metrics, monte_carlo_ruin_probability=0.02)
    assert score.verdict == "PASS"
    assert score.score >= 70
