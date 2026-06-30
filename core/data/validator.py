import pandas as pd

from core.common.types import CandleColumns


def validate_candles(df: pd.DataFrame) -> None:
    missing = [col for col in CandleColumns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    if df.empty:
        raise ValueError("Candle dataframe is empty")

    if (df["high"] < df["low"]).any():
        raise ValueError("Invalid candles: high < low")

    price_columns = ("open", "high", "low", "close")
    if df[list(price_columns)].isnull().any().any():
        raise ValueError("Price columns contain null values")

    if not df["time"].is_monotonic_increasing:
        raise ValueError("Candle timestamps must be sorted ascending")
