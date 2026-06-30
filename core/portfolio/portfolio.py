from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PortfolioLimits:
    initial_balance: float = 1000.0
    max_total_risk_pct: float = 0.03
    max_symbol_risk_pct: float = 0.01
    max_open_positions: int = 3
    max_daily_loss_pct: float = 0.05
    stop_atr_multiplier: float = 1.5
    take_profit_atr_multiplier: float = 3.0


@dataclass(frozen=True)
class SymbolStrategyConfig:
    symbol: str
    strategy_name: str
    config: dict[str, Any]


@dataclass
class PortfolioConfig:
    symbols: list[str]
    bindings: list[SymbolStrategyConfig]
    limits: PortfolioLimits

    def binding_for(self, symbol: str) -> SymbolStrategyConfig | None:
        for binding in self.bindings:
            if binding.symbol == symbol:
                return binding
        return None

    def traded_symbols(self) -> list[str]:
        return [binding.symbol for binding in self.bindings]
