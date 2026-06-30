from abc import ABC, abstractmethod

import pandas as pd

from infrastructure.marketdata.models import Tick


class MarketDataProvider(ABC):
    """Read-only market data interface. No trading or order execution methods."""

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def get_symbols(self) -> list[str]: ...

    @abstractmethod
    def get_latest_tick(self, symbol: str) -> Tick: ...

    @abstractmethod
    def get_candles(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame: ...
