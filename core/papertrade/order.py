from dataclasses import dataclass
from enum import Enum


class OrderSide(Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(Enum):
    MARKET = "MARKET"


@dataclass(frozen=True)
class PaperOrder:
    symbol: str
    side: OrderSide
    order_type: OrderType
    size: float
    stop_loss: float
    take_profit: float
    spread: float = 0.0
    slippage: float = 0.0

    def fill_price(self, market_price: float) -> float:
        half_spread = self.spread / 2
        if self.side == OrderSide.BUY:
            return market_price + half_spread + self.slippage
        return market_price - half_spread - self.slippage
