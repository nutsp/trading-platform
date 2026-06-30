from typing import Protocol


class RiskModel(Protocol):
    def calculate_position_size(
        self,
        balance: float,
        entry: float,
        stop_loss: float,
        risk_per_trade: float,
    ) -> float: ...
