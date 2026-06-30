from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class AccountInfo:
    login: int
    balance: float
    equity: float
    margin: float
    free_margin: float
    currency: str
    server: str
    leverage: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AccountInfo":
        return cls(
            login=int(data["login"]),
            balance=float(data["balance"]),
            equity=float(data["equity"]),
            margin=float(data["margin"]),
            free_margin=float(data["free_margin"]),
            currency=str(data["currency"]),
            server=str(data["server"]),
            leverage=int(data["leverage"]),
        )


@dataclass(frozen=True)
class SymbolInfo:
    symbol: str
    bid: float
    ask: float
    point: float
    digits: int
    spread: int
    trade_contract_size: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SymbolInfo":
        return cls(
            symbol=str(data["symbol"]),
            bid=float(data["bid"]),
            ask=float(data["ask"]),
            point=float(data["point"]),
            digits=int(data["digits"]),
            spread=int(data["spread"]),
            trade_contract_size=float(data["trade_contract_size"]),
        )


@dataclass(frozen=True)
class TickInfo:
    symbol: str
    time: datetime
    bid: float
    ask: float
    last: float
    volume: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TickInfo":
        return cls(
            symbol=str(data["symbol"]),
            time=datetime.fromtimestamp(int(data["time"])),
            bid=float(data["bid"]),
            ask=float(data["ask"]),
            last=float(data["last"]),
            volume=int(data["volume"]),
        )


class ReadOnlyBrokerClient(ABC):
    """Read-only broker interface. No trading methods permitted."""

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def get_account_info(self) -> AccountInfo: ...

    @abstractmethod
    def get_symbol_info(self, symbol: str) -> SymbolInfo: ...

    @abstractmethod
    def get_latest_tick(self, symbol: str) -> TickInfo: ...

    @abstractmethod
    def get_candles(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame: ...
