import pandas as pd
import pytest

from core.indicators.atr import add_atr
from core.indicators.ema import add_ema
from core.indicators.rsi import add_rsi
from tests.helpers import constant_candles


def test_ema_adds_output_columns() -> None:
    df = constant_candles(50)
    result = add_ema(df, windows=(12, 26))
    assert "ema12" in result.columns
    assert "ema26" in result.columns


def test_ema_output_length_matches_input() -> None:
    df = constant_candles(50)
    result = add_ema(df, windows=(12,))
    assert len(result) == len(df)


def test_ema_constant_series_equals_close() -> None:
    df = constant_candles(30, close=100.0)
    result = add_ema(df, windows=(12,))
    assert result["ema12"].iloc[-1] == pytest.approx(100.0)


def test_ema_simple_known_values() -> None:
    df = pd.DataFrame({"close": [10.0, 20.0, 30.0, 40.0]})
    result = add_ema(df, windows=(2,))
    # span=2 → alpha=2/3; values increase so EMA should increase monotonically
    assert result["ema2"].iloc[0] == pytest.approx(10.0)
    assert result["ema2"].iloc[-1] > result["ema2"].iloc[0]
    assert result["ema2"].is_monotonic_increasing


def test_rsi_adds_output_column() -> None:
    df = constant_candles(50)
    result = add_rsi(df)
    assert "rsi" in result.columns


def test_rsi_does_not_crash_on_valid_data() -> None:
    df = pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=50, freq="15min"),
            "open": [100.0 + (i % 5) for i in range(50)],
            "high": [101.0 + (i % 5) for i in range(50)],
            "low": [99.0 + (i % 5) for i in range(50)],
            "close": [100.0 + (i % 5) for i in range(50)],
            "volume": [1000] * 50,
        }
    )
    result = add_rsi(df)
    assert len(result) == len(df)
    assert "rsi" in result.columns


def test_atr_adds_output_column() -> None:
    df = constant_candles(50)
    result = add_atr(df)
    assert "atr" in result.columns


def test_atr_is_non_negative_after_warmup() -> None:
    df = constant_candles(50)
    result = add_atr(df)
    warmed = result["atr"].dropna()
    assert (warmed >= 0).all()
