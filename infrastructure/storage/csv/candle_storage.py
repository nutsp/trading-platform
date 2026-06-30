import pandas as pd

from core.common.types import CandleColumns


class CandleCsvLoader:
    def load(self, path: str) -> pd.DataFrame:
        df = pd.read_csv(path)
        df["time"] = pd.to_datetime(df["time"])
        df = df.sort_values("time", ascending=True)
        return df.reset_index(drop=True)


class CandleCsvWriter:
    def save(self, df: pd.DataFrame, path: str) -> None:
        columns = [col for col in CandleColumns if col in df.columns]
        df[columns].to_csv(path, index=False)
