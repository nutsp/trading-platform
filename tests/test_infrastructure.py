import pandas as pd

from infrastructure.datasource.mt5_csv.converter import MT5CsvConverter


def test_mt5_converter_maps_columns() -> None:
    raw = pd.DataFrame(
        {
            "<DATE>": ["2026.01.01"],
            "<TIME>": ["00:00:00"],
            "<OPEN>": [1.0],
            "<HIGH>": [2.0],
            "<LOW>": [0.5],
            "<CLOSE>": [1.5],
            "<TICKVOL>": [100],
        }
    )
    converted = MT5CsvConverter().convert(raw)
    assert list(converted.columns) == ["time", "open", "high", "low", "close", "volume"]
    assert converted.iloc[0]["close"] == 1.5
