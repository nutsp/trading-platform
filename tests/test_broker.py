import numpy as np
import pandas as pd

from infrastructure.broker.mt5.mapper import rates_to_candles


def test_rates_to_candles_maps_columns() -> None:
    rates = np.array(
        [
            (1704067200, 1.0, 1.5, 0.8, 1.2, 100, 2, 0),
            (1704068100, 1.2, 1.6, 1.0, 1.4, 120, 2, 0),
        ],
        dtype=[
            ("time", "<i8"),
            ("open", "<f8"),
            ("high", "<f8"),
            ("low", "<f8"),
            ("close", "<f8"),
            ("tick_volume", "<u8"),
            ("spread", "<i4"),
            ("real_volume", "<u8"),
        ],
    )
    df = rates_to_candles(rates)
    assert list(df.columns) == ["time", "open", "high", "low", "close", "volume"]
    assert len(df) == 2
    assert df.iloc[0]["volume"] == 100


def test_rates_to_candles_empty() -> None:
    df = rates_to_candles(None)
    assert df.empty
    assert list(df.columns) == ["time", "open", "high", "low", "close", "volume"]


def test_readonly_broker_interface_has_no_trading_methods() -> None:
    from infrastructure.broker.base import ReadOnlyBrokerClient

    forbidden = {"order_send", "buy", "sell", "close", "close_position", "place_order"}
    for name in forbidden:
        assert not hasattr(ReadOnlyBrokerClient, name)
