import pytest
import pandas as pd

from infrastructure.marketdata.csv_provider import CsvMarketDataProvider, tick_from_row
from infrastructure.marketdata.mock_live_provider import MockLiveMarketDataProvider
from infrastructure.marketdata.mt5_export_provider import MT5ExportMarketDataProvider
from infrastructure.marketdata.base import MarketDataProvider


def test_market_data_provider_has_no_trading_methods() -> None:
    forbidden = {"order_send", "buy", "sell", "close", "place_order"}
    for name in forbidden:
        assert not hasattr(MarketDataProvider, name)


def test_csv_provider_loads_candles(tmp_path) -> None:
    csv_path = tmp_path / "XAGUSD.csv"
    df = pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=10, freq="15min"),
            "open": [1.0] * 10,
            "high": [2.0] * 10,
            "low": [0.5] * 10,
            "close": [1.5] * 10,
            "volume": [100.0] * 10,
        }
    )
    df.to_csv(csv_path, index=False)

    provider = CsvMarketDataProvider(tmp_path)
    provider.connect()
    symbols = provider.get_symbols()
    assert "XAGUSD" in symbols

    candles = provider.get_candles("XAGUSD", "M15", limit=5)
    assert len(candles) == 5

    tick = provider.get_latest_tick("XAGUSD")
    assert tick.bid == pytest.approx(1.5)
    assert tick.ask == pytest.approx(1.5)
    provider.disconnect()


def test_mock_live_provider_advances(tmp_path) -> None:
    csv_path = tmp_path / "XAGUSD.csv"
    df = pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=3, freq="15min"),
            "open": [1.0, 2.0, 3.0],
            "high": [1.5, 2.5, 3.5],
            "low": [0.5, 1.5, 2.5],
            "close": [1.2, 2.2, 3.2],
            "volume": [100.0, 100.0, 100.0],
        }
    )
    df.to_csv(csv_path, index=False)

    provider = MockLiveMarketDataProvider(tmp_path, "XAGUSD")
    provider.connect()
    assert provider.get_latest_tick("XAGUSD").bid == pytest.approx(1.2)
    assert provider.advance()
    assert provider.get_latest_tick("XAGUSD").bid == pytest.approx(2.2)
    provider.disconnect()


def test_mt5_export_provider_parses_tab_file(tmp_path) -> None:
    raw_path = tmp_path / "input.csv"
    raw_path.write_text(
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\n"
        "2026.01.01\t00:00:00\t1.0\t2.0\t0.5\t1.5\t100\n"
        "2026.01.01\t00:15:00\t1.5\t2.5\t1.0\t2.0\t120\n",
        encoding="utf-8",
    )

    provider = MT5ExportMarketDataProvider(raw_dir=tmp_path, symbol="XAGUSD")
    provider.connect()
    candles = provider.get_candles("XAGUSD", "M15", limit=10)
    assert len(candles) == 2
    assert list(candles.columns) == ["time", "open", "high", "low", "close", "volume"]
    provider.disconnect()
