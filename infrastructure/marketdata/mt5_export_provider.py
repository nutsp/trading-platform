from pathlib import Path

import pandas as pd

from infrastructure.datasource.mt5_csv.converter import MT5CsvConverter
from infrastructure.marketdata.base import MarketDataProvider
from infrastructure.marketdata.csv_provider import CANDLE_COLUMNS, tick_from_row
from infrastructure.marketdata.models import Tick


class MT5ExportMarketDataProvider(MarketDataProvider):
    """Reads tab-separated MT5 history exports from data/raw/. No MetaTrader5 package."""

    def __init__(
        self,
        raw_dir: str | Path,
        raw_file: str = "input.csv",
        symbol: str = "UNKNOWN",
    ) -> None:
        self.raw_dir = Path(raw_dir)
        self.raw_file = raw_file
        self.default_symbol = symbol
        self._df: pd.DataFrame | None = None
        self._connected = False

    def connect(self) -> None:
        path = self.raw_dir / self.raw_file
        if not path.exists():
            raise FileNotFoundError(f"MT5 export file not found: {path}")

        raw_df = pd.read_csv(path, sep="\t")
        self._df = MT5CsvConverter().convert(raw_df)
        self._connected = True

    def disconnect(self) -> None:
        self._df = None
        self._connected = False

    def get_symbols(self) -> list[str]:
        self._ensure_connected()
        return [self.default_symbol]

    def get_latest_tick(self, symbol: str) -> Tick:
        df = self._dataframe()
        if df.empty:
            raise ValueError(f"No candle data for symbol: {symbol}")
        return tick_from_row(symbol, df.iloc[-1])

    def get_candles(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
        df = self._dataframe()
        if limit > 0:
            df = df.tail(limit)
        return df[CANDLE_COLUMNS].reset_index(drop=True)

    def _dataframe(self) -> pd.DataFrame:
        self._ensure_connected()
        assert self._df is not None
        return self._df

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Provider not connected. Call connect() first.")
