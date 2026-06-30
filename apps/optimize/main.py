import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.backtest.engine import BacktestConfig, BacktestEngine
from core.data.validator import validate_candles
from core.journal.experiment import create_experiment
from core.optimizer.runner import OptimizationRunner
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

import pandas as pd

CANDLES_PATH = ROOT / "data" / "processed" / "candles.csv"
EXPERIMENTS_PATH = ROOT / "research" / "experiments"

MIN_ATR_VALUES = [0.03, 0.05, 0.08, 0.10]
MAX_ATR_VALUES = [0.30, 0.50, 0.80]
COOLDOWN_BARS_VALUES = [3, 5, 10, 20]
MAX_DAILY_LOSS_PCT_VALUES = [0.01, 0.02, 0.03]
ALLOWED_HOURS_PRESETS = {
    "hA": list(range(7, 21)),
    "hB": list(range(8, 18)),
    "hC": list(range(13, 21)),
}

INITIAL_BALANCE = 1000.0
RISK_PER_TRADE = 0.01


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


def build_parameter_sets() -> list[tuple[str, dict]]:
    parameter_sets: list[tuple[str, dict]] = []

    for min_atr, max_atr, cooldown_bars, max_daily_loss_pct, (hours_name, allowed_hours) in product(
        MIN_ATR_VALUES,
        MAX_ATR_VALUES,
        COOLDOWN_BARS_VALUES,
        MAX_DAILY_LOSS_PCT_VALUES,
        ALLOWED_HOURS_PRESETS.items(),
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
                    "initial_balance": INITIAL_BALANCE,
                    "risk_per_trade": RISK_PER_TRADE,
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


def build_notes(experiment_id: str, configs_tested: int, best_row: pd.Series) -> str:
    return f"""# Optimization Experiment {experiment_id}

## Objective

Grid search over EMA/RSI strategy parameters to find the best risk-adjusted configuration.

## Grid

- min_atr: {MIN_ATR_VALUES}
- max_atr: {MAX_ATR_VALUES}
- cooldown_bars: {COOLDOWN_BARS_VALUES}
- max_daily_loss_pct: {MAX_DAILY_LOSS_PCT_VALUES}
- allowed_hours: hA (7-20), hB (8-17), hC (13-20)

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


def print_top_results(results_df: pd.DataFrame, n: int = 10) -> None:
    print(f"Top {n} Configs")
    print("=" * 100)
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
    print(results_df[display_columns].head(n).to_string(index=False))


def main() -> None:
    df = CandleCsvLoader().load(str(CANDLES_PATH))
    validate_candles(df)

    parameter_sets = build_parameter_sets()
    runner = OptimizationRunner(
        engine_factory=engine_factory,
        strategy_factory=strategy_factory,
    )
    results = runner.run_grid(df, parameter_sets)

    results_df = OptimizationRunner.rank_results(OptimizationRunner.to_dataframe(results))
    top10_df = results_df.head(10)
    best_row = results_df.iloc[0]

    experiment_folder = create_experiment(str(EXPERIMENTS_PATH))
    experiment_id = experiment_folder.name
    relative_path = experiment_folder.relative_to(ROOT)

    results_df.to_csv(experiment_folder / "optimization.csv", index=False)
    top10_df.to_csv(experiment_folder / "top10.csv", index=False)

    summary = build_optimization_summary(experiment_id, len(results), best_row)
    with (experiment_folder / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    notes = build_notes(experiment_id, len(results), best_row)
    (experiment_folder / "notes.md").write_text(notes, encoding="utf-8")

    print(f"Created experiment: {relative_path}")
    print(f"Tested {len(results)} configs")
    print("")
    print_top_results(results_df)


if __name__ == "__main__":
    main()
