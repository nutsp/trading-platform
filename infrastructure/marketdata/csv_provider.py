from datetime import datetime
from pathlib import Path

import pandas as pd

from infrastructure.marketdata.base import MarketDataProvider
from infrastructure.marketdata.models import Tick
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

CANDLE_COLUMNS = ["time", "open", "high", "low", "close", "volume"]


def tick_from_row(symbol: str, row: pd.Series) -> Tick:
    close = float(row["close"])
    candle_time = pd.Timestamp(row["time"]).to_pydatetime()
    return Tick(symbol=symbol, bid=close, ask=close, time=candle_time)


class CsvMarketDataProvider(MarketDataProvider):
    def __init__(self, processed_dir: str | Path) -> None:
        self.processed_dir = Path(processed_dir)
        self._cache: dict[str, pd.DataFrame] = {}
        self._connected = False

    def connect(self) -> None:
        if not self.processed_dir.exists():
            raise FileNotFoundError(f"Processed directory not found: {self.processed_dir}")
        self._connected = True

    def disconnect(self) -> None:
        self._cache.clear()
        self._connected = False

    def get_symbols(self) -> list[str]:
        self._ensure_connected()
        return sorted(
            path.stem
            for path in self.processed_dir.glob("*.csv")
            if path.is_file()
        )

    def get_latest_tick(self, symbol: str) -> Tick:
        df = self._load_symbol(symbol)
        if df.empty:
            raise ValueError(f"No candle data for symbol: {symbol}")
        return tick_from_row(symbol, df.iloc[-1])

    def get_candles(self, symbol: str, timeframe: str, limit: int) -> pd.DataFrame:
        df = self._load_symbol(symbol)
        if limit > 0:
            df = df.tail(limit)
        return df[CANDLE_COLUMNS].reset_index(drop=True)

    def _load_symbol(self, symbol: str) -> pd.DataFrame:
        self._ensure_connected()
        if symbol not in self._cache:
            path = self.processed_dir / f"{symbol}.csv"
            if not path.exists():
                raise FileNotFoundError(f"Missing processed candle file: {path}")
            self._cache[symbol] = CandleCsvLoader().load(str(path))
        return self._cache[symbol]

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("Provider not connected. Call connect() first.")
