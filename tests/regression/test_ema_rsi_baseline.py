from pathlib import Path

import pytest

from core.analytics.summary import build_summary
from core.backtest.engine import BacktestConfig, BacktestEngine
from core.data.validator import validate_candles
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.config.loader import ConfigLoader
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

ROOT = Path(__file__).resolve().parents[2]
CANDLES_PATH = ROOT / "data" / "processed" / "candles.csv"

EXPECTED = {
    "final_balance": 909.62,
    "total_return_pct": -9.04,
    "total_trades": 553,
    "win_rate": 33.09,
    "profit_factor": 0.97,
    "max_drawdown_pct": -30.89,
}


@pytest.fixture(scope="module")
def ema_rsi_summary() -> dict:
    if not CANDLES_PATH.exists():
        pytest.skip(f"Processed candles not found: {CANDLES_PATH}")

    config = ConfigLoader(ROOT / "configs").load()
    df = CandleCsvLoader().load(str(CANDLES_PATH))
    validate_candles(df)

    strategy_cfg = config["strategy"]
    backtest_cfg = config["backtest"]
    strategy = EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=strategy_cfg.get("min_atr"),
            max_atr=strategy_cfg.get("max_atr"),
            use_trend_filter=strategy_cfg.get("use_trend_filter", True),
            trend_ema_window=strategy_cfg.get("trend_ema_window", 200),
            allowed_hours=strategy_cfg.get("allowed_hours", list(range(7, 21))),
            cooldown_bars=backtest_cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=backtest_cfg.get("max_daily_loss_pct", 0.03),
        )
    )
    engine = BacktestEngine(
        config=BacktestConfig(
            initial_balance=backtest_cfg.get("initial_balance", 1000.0),
            risk_per_trade=backtest_cfg.get("risk_per_trade", 0.01),
            cooldown_bars=backtest_cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=backtest_cfg.get("max_daily_loss_pct", 0.03),
        )
    )
    result = engine.run(df, strategy)
    return build_summary(result).to_dict()


@pytest.mark.parametrize(
    "metric,tolerance",
    [
        ("final_balance", 0.01),
        ("total_return_pct", 0.01),
        ("win_rate", 0.01),
        ("profit_factor", 0.01),
        ("max_drawdown_pct", 0.01),
    ],
)
def test_ema_rsi_baseline_float_metrics(
    ema_rsi_summary: dict,
    metric: str,
    tolerance: float,
) -> None:
    assert ema_rsi_summary[metric] == pytest.approx(EXPECTED[metric], abs=tolerance)


def test_ema_rsi_baseline_total_trades(ema_rsi_summary: dict) -> None:
    assert ema_rsi_summary["total_trades"] == EXPECTED["total_trades"]
