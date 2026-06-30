from itertools import product
from typing import Any

from core.backtest.engine import BacktestConfig, BacktestEngine
from core.optimizer.runner import OptimizationRunner
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig


def build_config_name(
    min_atr: float,
    max_atr: float,
    cooldown_bars: int,
    max_daily_loss_pct: float,
    allowed_hours_name: str,
) -> str:
    return (
        f"min{min_atr}_max{max_atr}_cd{cooldown_bars}"
        f"_dl{max_daily_loss_pct}_{allowed_hours_name}"
    )


def build_parameter_sets(grid: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    parameter_sets: list[tuple[str, dict[str, Any]]] = []
    initial_balance = grid.get("initial_balance", 1000.0)
    risk_per_trade = grid.get("risk_per_trade", 0.01)

    for min_atr, max_atr, cooldown_bars, max_daily_loss_pct, (hours_name, allowed_hours) in product(
        grid["min_atr_values"],
        grid["max_atr_values"],
        grid["cooldown_bars_values"],
        grid["max_daily_loss_pct_values"],
        grid["allowed_hours_presets"].items(),
    ):
        config_name = build_config_name(
            min_atr, max_atr, cooldown_bars, max_daily_loss_pct, hours_name
        )
        parameter_sets.append(
            (
                config_name,
                {
                    "min_atr": min_atr,
                    "max_atr": max_atr,
                    "cooldown_bars": cooldown_bars,
                    "max_daily_loss_pct": max_daily_loss_pct,
                    "allowed_hours": allowed_hours,
                    "allowed_hours_name": hours_name,
                    "initial_balance": initial_balance,
                    "risk_per_trade": risk_per_trade,
                },
            )
        )

    return parameter_sets


def strategy_factory(params: dict[str, Any]) -> EMARSIStrategy:
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=params["min_atr"],
            max_atr=params["max_atr"],
            use_trend_filter=True,
            allowed_hours=params["allowed_hours"],
            cooldown_bars=params["cooldown_bars"],
            max_daily_loss_pct=params["max_daily_loss_pct"],
        )
    )


def engine_factory(params: dict[str, Any]) -> BacktestEngine:
    return BacktestEngine(
        config=BacktestConfig(
            initial_balance=params["initial_balance"],
            risk_per_trade=params["risk_per_trade"],
            cooldown_bars=params["cooldown_bars"],
            max_daily_loss_pct=params["max_daily_loss_pct"],
        )
    )


def optimize_on_candles(candles, grid: dict[str, Any]):
    parameter_sets = build_parameter_sets(grid)
    runner = OptimizationRunner(
        engine_factory=engine_factory,
        strategy_factory=strategy_factory,
    )
    results = runner.run_grid(candles, parameter_sets)
    ranked = OptimizationRunner.rank_by_profit_factor(results)
    return ranked[0]


def backtest_with_params(candles, params: dict[str, Any]):
    strategy = strategy_factory(params)
    engine = engine_factory(params)
    return engine.run(candles, strategy)
