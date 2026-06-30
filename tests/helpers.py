"""Shared test helpers for backtest engine unit tests."""

from __future__ import annotations

import pandas as pd

from core.signal.signal import Signal, TradeSignal
from core.strategy.base import Strategy

INDICATOR_COLUMNS = ("ema12", "ema26", "ema50", "rsi", "atr")


class ColumnSignalStrategy:
    """Strategy that reads per-bar signals from a `_signal` column."""

    def __init__(self, atr: float = 1.0) -> None:
        self.atr = atr

    @property
    def indicator_columns(self) -> tuple[str, ...]:
        return INDICATOR_COLUMNS

    def prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        result = df.copy()
        for col in INDICATOR_COLUMNS:
            result[col] = self.atr if col == "atr" else 1.0
        if "_signal" not in result.columns:
            result["_signal"] = "WAIT"
        return result

    def generate(self, row: pd.Series) -> TradeSignal:
        raw = row.get("_signal", "WAIT")
        side = Signal[raw] if raw != "WAIT" else Signal.WAIT
        if side == Signal.WAIT:
            return TradeSignal(side=Signal.WAIT, reason="wait", confidence=0.0)
        return TradeSignal(side=side, reason="test", confidence=1.0)


def candle_row(
    index: int,
    *,
    day_offset: int = 0,
    hour: int = 10,
    open_: float = 100.0,
    high: float = 100.5,
    low: float = 99.5,
    close: float = 100.0,
    signal: str = "WAIT",
) -> dict:
    base_day = pd.Timestamp("2026-01-01") + pd.Timedelta(days=day_offset)
    return {
        "time": base_day + pd.Timedelta(hours=hour, minutes=15 * index),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": 1000,
        "_signal": signal,
    }


def make_candles(*rows: dict) -> pd.DataFrame:
    return pd.DataFrame(list(rows))


def constant_candles(count: int, close: float = 100.0) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=count, freq="15min"),
            "open": [close] * count,
            "high": [close + 0.5] * count,
            "low": [close - 0.5] * count,
            "close": [close] * count,
            "volume": [1000] * count,
        }
    )
