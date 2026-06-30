from pathlib import Path

import pandas as pd

from infrastructure.marketdata.base import MarketDataProvider
from infrastructure.marketdata.csv_provider import CANDLE_COLUMNS, tick_from_row
from infrastructure.marketdata.models import Tick
from infrastructure.storage.csv.candle_storage import CandleCsvLoader


class MockLiveMarketDataProvider(MarketDataProvider):
    """Simulates a live candle stream from processed CSV data."""

    def __init__(self, processed_dir: str | Path, symbol: str) -> None:
        self.processed_dir = Path(processed_dir)
        self.symbol = symbol
        self._df: pd.DataFrame | None = None
        self._cursor = 0
        self._connected = False

    def connect(self) -> None:
        path = self.processed_dir / f"{self.symbol}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing processed candle file: {path}")
        self._df = CandleCsvLoader().load(str(path))
        self._cursor = 0
        self._connected = True

    def disconnect(self) -> None:
        self._df = None
        self._cursor = 0
        self._connected = False

    def get_symbols(self) -> list[str]:
        self._ensure_connected()
        return [self.symbol]

    def advance(self) -> bool:
        """Move to the next candle. Returns False when stream is exhausted."""
        df = self._dataframe()
        if self._cursor >= len(df) - 1:
            return False
        self._cursor += 1
        return True

    def get_latest_tick(self, symbol: str) -> Tick:
        df = self._dataframe()
        if df.empty:
            raise ValueError(f"No candle data for symbol: {symbol}")
        return tick_from_row(symbol, df.iloc[self._cursor])

    def get_candles(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
        df = self._dataframe()
        end = self._cursor + 1
        start = max(0, end - limit) if limit > 0 else 0
        return df.iloc[start:end][CANDLE_COLUMNS].reset_index(drop=True)

    @property
    def cursor(self) -> int:
        return self._cursor

    def _dataframe(self) -> pd.DataFrame:
        self._ensure_connected()
        assert self._df is not None
        return self._df

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Provider not connected. Call connect() first.")
