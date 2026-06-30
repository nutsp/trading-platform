from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from core.backtest.position import Position


@dataclass(frozen=True)
class MonteCarloResult:
    simulations: int
    expected_return_pct: float
    worst_drawdown_pct: float
    return_ci_lower_pct: float
    return_ci_upper_pct: float
    drawdown_ci_lower_pct: float
    drawdown_ci_upper_pct: float
    probability_of_ruin: float
    simulation_returns: list[float]
    simulation_drawdowns: list[float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulations": self.simulations,
            "expected_return_pct": self.expected_return_pct,
            "worst_drawdown_pct": self.worst_drawdown_pct,
            "return_95_ci_lower_pct": self.return_ci_lower_pct,
            "return_95_ci_upper_pct": self.return_ci_upper_pct,
            "drawdown_95_ci_lower_pct": self.drawdown_ci_lower_pct,
            "drawdown_95_ci_upper_pct": self.drawdown_ci_upper_pct,
            "probability_of_ruin": self.probability_of_ruin,
        }

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "simulation": range(1, len(self.simulation_returns) + 1),
                "return_pct": self.simulation_returns,
                "max_drawdown_pct": self.simulation_drawdowns,
            }
        )


class MonteCarloValidator:
    def __init__(
        self,
        simulations: int = 1000,
        random_seed: int | None = 42,
        ruin_threshold_pct: float = 50.0,
    ) -> None:
        self.simulations = simulations
        self.random_seed = random_seed
        self.ruin_threshold_pct = ruin_threshold_pct

    def run(self, trades: list[Position], initial_balance: float) -> MonteCarloResult:
        pnls = [t.pnl for t in trades if t.pnl is not None]
        if not pnls:
            return MonteCarloResult(
                simulations=self.simulations,
                expected_return_pct=0.0,
                worst_drawdown_pct=0.0,
                return_ci_lower_pct=0.0,
                return_ci_upper_pct=0.0,
                drawdown_ci_lower_pct=0.0,
                drawdown_ci_upper_pct=0.0,
                probability_of_ruin=0.0,
                simulation_returns=[],
                simulation_drawdowns=[],
            )

        rng = np.random.default_rng(self.random_seed)
        returns: list[float] = []
        drawdowns: list[float] = []
        ruin_count = 0
        ruin_level = initial_balance * (1 - self.ruin_threshold_pct / 100)

        for _ in range(self.simulations):
            shuffled = rng.permutation(pnls).tolist()
            balance = initial_balance
            peak = initial_balance
            max_dd = 0.0
            ruined = False

            for pnl in shuffled:
                balance += pnl
                peak = max(peak, balance)
                dd = (balance - peak) / peak * 100 if peak > 0 else 0.0
                max_dd = min(max_dd, dd)
                if balance <= ruin_level:
                    ruined = True
                    break

            final_return = (balance - initial_balance) / initial_balance * 100
            returns.append(round(final_return, 2))
            drawdowns.append(round(max_dd, 2))
            if ruined:
                ruin_count += 1

        return MonteCarloResult(
            simulations=self.simulations,
            expected_return_pct=round(float(np.mean(returns)), 2),
            worst_drawdown_pct=round(float(min(drawdowns)), 2),
            return_ci_lower_pct=round(float(np.percentile(returns, 2.5)), 2),
            return_ci_upper_pct=round(float(np.percentile(returns, 97.5)), 2),
            drawdown_ci_lower_pct=round(float(np.percentile(drawdowns, 2.5)), 2),
            drawdown_ci_upper_pct=round(float(np.percentile(drawdowns, 97.5)), 2),
            probability_of_ruin=round(ruin_count / self.simulations, 4),
            simulation_returns=returns,
            simulation_drawdowns=drawdowns,
        )
