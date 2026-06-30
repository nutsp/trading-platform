from pathlib import Path

import pandas as pd

from core.data.validator import validate_candles
from infrastructure.storage.csv.candle_storage import CandleCsvLoader


class MultiSymbolCandleLoader:
    def __init__(self, processed_dir: str | Path) -> None:
        self.processed_dir = Path(processed_dir)

    def load(self, symbols: list[str]) -> dict[str, pd.DataFrame]:
        candles: dict[str, pd.DataFrame] = {}
        loader = CandleCsvLoader()

        for symbol in symbols:
            path = self.processed_dir / f"{symbol}.csv"
            if not path.exists():
                raise FileNotFoundError(f"Missing candle file for symbol: {path}")

            df = loader.load(str(path))
            validate_candles(df)
            candles[symbol] = df

        return candles

    @staticmethod
    def close_series(candles: dict[str, pd.DataFrame]) -> dict[str, pd.Series]:
        series: dict[str, pd.Series] = {}
        for symbol, df in candles.items():
            indexed = df.set_index(pd.to_datetime(df["time"]))["close"]
            series[symbol] = indexed
        return series
