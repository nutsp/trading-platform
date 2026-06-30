import pandas as pd


def add_ema(
    df: pd.DataFrame,
    column: str = "close",
    windows: tuple[int, ...] = (12, 26, 50),
) -> pd.DataFrame:
    result = df.copy()
    for window in windows:
        result[f"ema{window}"] = result[column].ewm(span=window, adjust=False).mean()
    return result
