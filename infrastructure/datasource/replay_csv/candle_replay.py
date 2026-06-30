import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

from infrastructure.storage.csv.candle_storage import CandleCsvLoader


class CandleReplay:
    def __init__(
        self,
        path: str | Path,
        start_time: str | datetime | None = None,
        end_time: str | datetime | None = None,
        speed_multiplier: float = 0.0,
        candle_interval_seconds: int = 900,
    ) -> None:
        self.path = Path(path)
        self.start_time = pd.Timestamp(start_time) if start_time else None
        self.end_time = pd.Timestamp(end_time) if end_time else None
        self.speed_multiplier = speed_multiplier
        self.candle_interval_seconds = candle_interval_seconds
        self._df: pd.DataFrame | None = None

    def load(self) -> pd.DataFrame:
        df = CandleCsvLoader().load(str(self.path))
        if self.start_time is not None:
            df = df[df["time"] >= self.start_time]
        if self.end_time is not None:
            df = df[df["time"] <= self.end_time]
        self._df = df.reset_index(drop=True)
        return self._df

    def __iter__(self) -> Iterator[Any]:
        if self._df is None:
            self.load()

        assert self._df is not None
        delay = 0.0
        if self.speed_multiplier > 0:
            delay = self.candle_interval_seconds / self.speed_multiplier

        for _, row in self._df.iterrows():
            if delay > 0:
                time.sleep(delay)
            yield row

    def candle_count(self) -> int:
        if self._df is None:
            self.load()
        assert self._df is not None
        return len(self._df)
