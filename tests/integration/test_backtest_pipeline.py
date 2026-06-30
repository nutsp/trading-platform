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


@pytest.fixture(scope="module")
def platform_config() -> dict:
    return ConfigLoader(ROOT / "configs").load()


@pytest.fixture(scope="module")
def processed_candles(platform_config: dict):
    if not CANDLES_PATH.exists():
        pytest.skip(f"Processed candles not found: {CANDLES_PATH}")
    df = CandleCsvLoader().load(str(CANDLES_PATH))
    validate_candles(df)
    return df


def test_full_backtest_pipeline_generates_outputs(
    platform_config: dict,
    processed_candles,
) -> None:
    strategy_cfg = platform_config["strategy"]
    backtest_cfg = platform_config["backtest"]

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

    result = engine.run(processed_candles, strategy)
    summary = build_summary(result)

    assert summary.total_trades > 0
    assert len(result.trades) == summary.total_trades
    assert len(result.equity_curve) > 0
    assert summary.final_balance is not None
    assert summary.to_dict()["total_return_pct"] is not None
