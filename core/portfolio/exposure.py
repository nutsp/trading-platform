from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.portfolio.portfolio_backtest import PortfolioPosition


@dataclass(frozen=True)
class ExposureSummary:
    total_open_risk: float
    total_open_risk_pct: float
    risk_by_symbol: dict[str, float]
    open_positions_count: int
    buy_exposure: float
    sell_exposure: float

    def to_dict(self) -> dict:
        return {
            "total_open_risk": round(self.total_open_risk, 2),
            "total_open_risk_pct": round(self.total_open_risk_pct, 4),
            "risk_by_symbol": {k: round(v, 2) for k, v in self.risk_by_symbol.items()},
            "open_positions_count": self.open_positions_count,
            "buy_exposure": round(self.buy_exposure, 2),
            "sell_exposure": round(self.sell_exposure, 2),
        }


def compute_exposure(
    open_positions: dict[str, "PortfolioPosition"],
    balance: float,
) -> ExposureSummary:
    risk_by_symbol: dict[str, float] = {}
    buy_exposure = 0.0
    sell_exposure = 0.0

    for symbol, position in open_positions.items():
        risk_by_symbol[symbol] = risk_by_symbol.get(symbol, 0.0) + position.risk_amount
        notional = position.entry_price * position.size
        if position.side == "BUY":
            buy_exposure += notional
        else:
            sell_exposure += notional

    total_open_risk = sum(risk_by_symbol.values())
    total_open_risk_pct = total_open_risk / balance if balance > 0 else 0.0

    return ExposureSummary(
        total_open_risk=total_open_risk,
        total_open_risk_pct=total_open_risk_pct,
        risk_by_symbol=risk_by_symbol,
        open_positions_count=len(open_positions),
        buy_exposure=buy_exposure,
        sell_exposure=sell_exposure,
    )
