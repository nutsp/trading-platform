import pandas as pd


def add_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    result = df.copy()
    prev_close = result["close"].shift(1)
    tr = pd.concat(
        [
            result["high"] - result["low"],
            (result["high"] - prev_close).abs(),
            (result["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    result["atr"] = tr.rolling(window=window).mean()
    return result
