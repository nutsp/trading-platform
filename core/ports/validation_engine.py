from typing import Any, Protocol

import pandas as pd


class ValidationEngine(Protocol):
    def run_walk_forward(
        self,
        df: pd.DataFrame,
        parameter_sets: list[tuple[str, dict]],
    ) -> Any: ...

    def run_out_of_sample(
        self,
        df: pd.DataFrame,
        parameter_sets: list[tuple[str, dict]],
    ) -> Any: ...

    def run_monte_carlo(
        self,
        trades: list[Any],
        initial_balance: float,
    ) -> Any: ...
