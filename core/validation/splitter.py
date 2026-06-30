from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DatasetSplitter:
    train_pct: float = 0.7
    test_pct: float = 0.3

    def __post_init__(self) -> None:
        if self.train_pct <= 0 or self.test_pct <= 0:
            raise ValueError("train_pct and test_pct must be positive")
        if abs((self.train_pct + self.test_pct) - 1.0) > 1e-9:
            raise ValueError("train_pct and test_pct must sum to 1.0")

    def split(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        if df.empty:
            raise ValueError("Cannot split an empty dataframe")

        sorted_df = df.sort_values("time", ascending=True).reset_index(drop=True)
        split_index = int(len(sorted_df) * self.train_pct)

        if split_index == 0 or split_index >= len(sorted_df):
            raise ValueError("Split produced an empty train or test set")

        train_df = sorted_df.iloc[:split_index].reset_index(drop=True)
        test_df = sorted_df.iloc[split_index:].reset_index(drop=True)
        return train_df, test_df
