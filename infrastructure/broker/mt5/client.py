from typing import Any

import pandas as pd

from infrastructure.broker.base import (
    AccountInfo,
    ReadOnlyBrokerClient,
    SymbolInfo,
    TickInfo,
)
from infrastructure.broker.mt5.mapper import rates_to_candles

TIMEFRAME_MAP: dict[str, int] = {}


def _load_mt5():
    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        raise ImportError(
            "MetaTrader5 is not installed or not supported on this platform. "
            "Install on Windows with MT5 terminal running: pip install MetaTrader5"
        ) from exc

    global TIMEFRAME_MAP
    if not TIMEFRAME_MAP:
        TIMEFRAME_MAP.update(
            {
                "M1": mt5.TIMEFRAME_M1,
                "M5": mt5.TIMEFRAME_M5,
                "M15": mt5.TIMEFRAME_M15,
                "M30": mt5.TIMEFRAME_M30,
                "H1": mt5.TIMEFRAME_H1,
                "H4": mt5.TIMEFRAME_H4,
                "D1": mt5.TIMEFRAME_D1,
                "W1": mt5.TIMEFRAME_W1,
                "MN1": mt5.TIMEFRAME_MN1,
            }
        )
    return mt5


class MT5ReadOnlyClient(ReadOnlyBrokerClient):
    """Read-only MetaTrader 5 client. Fetches market data only — no order execution."""

    def __init__(self, path: str | None = None) -> None:
        self._path = path
        self._connected = False

    def connect(self) -> None:
        mt5 = _load_mt5()
        kwargs: dict[str, Any] = {}
        if self._path:
            kwargs["path"] = self._path

        if not mt5.initialize(**kwargs):
            code, message = mt5.last_error()
            raise ConnectionError(f"MT5 initialize failed: [{code}] {message}")

        self._connected = True

    def disconnect(self) -> None:
        if self._connected:
            mt5 = _load_mt5()
            mt5.shutdown()
            self._connected = False

    def get_account_info(self) -> AccountInfo:
        self._ensure_connected()
        mt5 = _load_mt5()
        info = mt5.account_info()
        if info is None:
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to fetch account info: [{code}] {message}")

        return AccountInfo.from_dict(info._asdict())

    def get_symbol_info(self, symbol: str) -> SymbolInfo:
        self._ensure_connected()
        mt5 = _load_mt5()
        if not mt5.symbol_select(symbol, True):
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to select symbol {symbol}: [{code}] {message}")

        info = mt5.symbol_info(symbol)
        if info is None:
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to fetch symbol info for {symbol}: [{code}] {message}")

        data = info._asdict()
        data["symbol"] = symbol
        return SymbolInfo.from_dict(data)

    def get_latest_tick(self, symbol: str) -> TickInfo:
        self._ensure_connected()
        mt5 = _load_mt5()
        if not mt5.symbol_select(symbol, True):
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to select symbol {symbol}: [{code}] {message}")

        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to fetch tick for {symbol}: [{code}] {message}")

        data = tick._asdict()
        data["symbol"] = symbol
        return TickInfo.from_dict(data)

    def get_candles(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        self._ensure_connected()
        mt5 = _load_mt5()

        if timeframe not in TIMEFRAME_MAP:
            raise ValueError(f"Unsupported timeframe: {timeframe}. Use one of {list(TIMEFRAME_MAP)}")

        if not mt5.symbol_select(symbol, True):
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to select symbol {symbol}: [{code}] {message}")

        rates = mt5.copy_rates_from_pos(symbol, TIMEFRAME_MAP[timeframe], 0, count)
        if rates is None:
            code, message = mt5.last_error()
            raise RuntimeError(f"Failed to fetch candles for {symbol}: [{code}] {message}")

        return rates_to_candles(rates)

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise RuntimeError("MT5 client is not connected. Call connect() first.")
