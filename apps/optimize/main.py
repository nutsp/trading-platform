import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps._bootstrap import load_platform_config, setup_app_logging
from core.backtest.engine import BacktestConfig, BacktestEngine
from core.data.validator import validate_candles
from core.optimizer.runner import OptimizationRunner
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.journal.experiment_storage import create_experiment
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

import pandas as pd

logger = setup_app_logging()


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


def build_parameter_sets(config: dict) -> list[tuple[str, dict]]:
    optimize_cfg = config["optimize"]
    backtest_cfg = config["backtest"]
    parameter_sets: list[tuple[str, dict]] = []

    for min_atr, max_atr, cooldown_bars, max_daily_loss_pct, (hours_name, allowed_hours) in product(
        optimize_cfg["min_atr_values"],
        optimize_cfg["max_atr_values"],
        optimize_cfg["cooldown_bars_values"],
        optimize_cfg["max_daily_loss_pct_values"],
        optimize_cfg["allowed_hours_presets"].items(),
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
                    "initial_balance": backtest_cfg["initial_balance"],
                    "risk_per_trade": backtest_cfg["risk_per_trade"],
                },
            )
        )

    return parameter_sets


def strategy_factory(params: dict) -> EMARSIStrategy:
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


def engine_factory(params: dict) -> BacktestEngine:
    return BacktestEngine(
        config=BacktestConfig(
            initial_balance=params["initial_balance"],
            risk_per_trade=params["risk_per_trade"],
            cooldown_bars=params["cooldown_bars"],
            max_daily_loss_pct=params["max_daily_loss_pct"],
        )
    )


def build_optimization_summary(
    experiment_id: str,
    configs_tested: int,
    best_row: pd.Series,
) -> dict:
    return {
        "experiment_id": experiment_id,
        "type": "optimization",
        "configs_tested": configs_tested,
        "best_config_name": best_row["config_name"],
        "best_min_atr": best_row["min_atr"],
        "best_max_atr": best_row["max_atr"],
        "best_cooldown_bars": int(best_row["cooldown_bars"]),
        "best_max_daily_loss_pct": best_row["max_daily_loss_pct"],
        "best_allowed_hours_name": best_row["allowed_hours_name"],
        "initial_balance": best_row["initial_balance"],
        "final_balance": best_row["final_balance"],
        "total_return_pct": best_row["total_return_pct"],
        "total_trades": int(best_row["total_trades"]),
        "win_rate": best_row["win_rate"],
        "profit_factor": best_row["profit_factor"],
        "max_drawdown_pct": best_row["max_drawdown_pct"],
        "expectancy": best_row["expectancy"],
    }


def build_notes(
    experiment_id: str,
    configs_tested: int,
    best_row: pd.Series,
    optimize_cfg: dict,
) -> str:
    return f"""# Optimization Experiment {experiment_id}

## Objective

Grid search over EMA/RSI strategy parameters to find the best risk-adjusted configuration.

## Grid

- min_atr: {optimize_cfg['min_atr_values']}
- max_atr: {optimize_cfg['max_atr_values']}
- cooldown_bars: {optimize_cfg['cooldown_bars_values']}
- max_daily_loss_pct: {optimize_cfg['max_daily_loss_pct_values']}
- allowed_hours presets: {list(optimize_cfg['allowed_hours_presets'].keys())}

## Results

- Configs tested: {configs_tested}
- Best config: `{best_row["config_name"]}`
- Profit factor: {best_row["profit_factor"]}
- Max drawdown: {best_row["max_drawdown_pct"]}%
- Total return: {best_row["total_return_pct"]}%

## Next Steps

- Run a single backtest with the best config for full trade-level analysis.
- Review top 10 configs in `top10.csv` for parameter sensitivity.
"""


def log_top_results(results_df: pd.DataFrame, n: int = 10) -> None:
    display_columns = [
        "config_name",
        "profit_factor",
        "max_drawdown_pct",
        "total_return_pct",
        "win_rate",
        "total_trades",
        "final_balance",
        "expectancy",
    ]
    logger.info("Top %s Configs", n)
    logger.info("=" * 100)
    logger.info("\n%s", results_df[display_columns].head(n).to_string(index=False))


def main() -> None:
    config = load_platform_config()
    candles_path = ROOT / config["data"]["processed_path"]
    experiments_path = ROOT / "research" / "experiments"

    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    parameter_sets = build_parameter_sets(config)
    runner = OptimizationRunner(
        engine_factory=engine_factory,
        strategy_factory=strategy_factory,
    )
    results = runner.run_grid(df, parameter_sets)

    results_df = OptimizationRunner.rank_results(OptimizationRunner.to_dataframe(results))
    top10_df = results_df.head(10)
    best_row = results_df.iloc[0]

    experiment_folder = create_experiment(str(experiments_path))
    experiment_id = experiment_folder.name
    relative_path = experiment_folder.relative_to(ROOT)

    results_df.to_csv(experiment_folder / "optimization.csv", index=False)
    top10_df.to_csv(experiment_folder / "top10.csv", index=False)

    summary = build_optimization_summary(experiment_id, len(results), best_row)
    with (experiment_folder / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    notes = build_notes(experiment_id, len(results), best_row, config["optimize"])
    (experiment_folder / "notes.md").write_text(notes, encoding="utf-8")

    logger.info("Created experiment: %s", relative_path)
    logger.info("Tested %s configs", len(results))
    log_top_results(results_df)


if __name__ == "__main__":
    main()
