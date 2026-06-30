import pandas as pd

from core.signal.signal import Signal
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig


def _strategy_without_filters() -> EMARSIStrategy:
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            use_trend_filter=False,
            allowed_hours=list(range(24)),
        )
    )


def _row(**overrides) -> pd.Series:
    defaults = {
        "time": pd.Timestamp("2026-01-01 10:00:00"),
        "close": 100.0,
        "ema12": 110.0,
        "ema26": 100.0,
        "rsi": 60.0,
        "atr": 1.0,
    }
    defaults.update(overrides)
    return pd.Series(defaults)


def test_strategy_emits_buy_when_ema12_above_ema26_and_rsi_above_50() -> None:
    strategy = _strategy_without_filters()
    signal = strategy.generate(_row(ema12=110.0, ema26=100.0, rsi=60.0))
    assert signal.side == Signal.BUY


def test_strategy_emits_sell_when_ema12_below_ema26_and_rsi_below_50() -> None:
    strategy = _strategy_without_filters()
    signal = strategy.generate(_row(ema12=90.0, ema26=100.0, rsi=40.0))
    assert signal.side == Signal.SELL


def test_strategy_waits_when_conditions_not_met() -> None:
    strategy = _strategy_without_filters()
    signal = strategy.generate(_row(ema12=110.0, ema26=100.0, rsi=40.0))
    assert signal.side == Signal.WAIT

    signal = strategy.generate(_row(ema12=90.0, ema26=100.0, rsi=60.0))
    assert signal.side == Signal.WAIT
