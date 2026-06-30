from typing import Protocol

import pandas as pd

from core.signal.signal import TradeSignal


class Strategy(Protocol):
    @property
    def indicator_columns(self) -> tuple[str, ...]: ...

    def prepare(self, df: pd.DataFrame) -> pd.DataFrame: ...

    def generate(self, row: pd.Series) -> TradeSignal: ...
