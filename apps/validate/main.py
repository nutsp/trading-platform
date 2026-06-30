import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yaml

from apps._bootstrap import load_platform_config, setup_app_logging
from core.data.validator import validate_candles
from core.validation.metrics import (
    build_validation_summary,
    compute_validation_score,
)
from core.validation.monte_carlo import MonteCarloValidator
from core.validation.out_of_sample import OutOfSampleValidator
from core.validation.parameter_grid import backtest_with_params
from core.validation.splitter import DatasetSplitter
from core.validation.walk_forward import WalkForwardValidator
from infrastructure.journal.experiment_storage import create_experiment
from infrastructure.storage.csv.candle_storage import CandleCsvLoader
from infrastructure.visualization.validation_charts import ValidationChartGenerator

logger = setup_app_logging()


def build_parameter_grid(validation_cfg: dict, backtest_cfg: dict) -> dict:
    grid_cfg = validation_cfg.get("parameter_grid", {})
    return {
        "initial_balance": backtest_cfg.get("initial_balance", 1000.0),
        "risk_per_trade": backtest_cfg.get("risk_per_trade", 0.01),
        "min_atr_values": grid_cfg.get("min_atr_values", [0.05, 0.08, 0.10]),
        "max_atr_values": grid_cfg.get("max_atr_values", [0.30, 0.50, 0.80]),
        "cooldown_bars_values": grid_cfg.get("cooldown_bars_values", [3, 5, 10]),
        "max_daily_loss_pct_values": grid_cfg.get("max_daily_loss_pct_values", [0.01, 0.02, 0.03]),
        "allowed_hours_presets": grid_cfg.get(
            "allowed_hours_presets",
            {
                "hA": list(range(7, 21)),
                "hB": list(range(8, 18)),
                "hC": list(range(13, 21)),
            },
        ),
    }


def log_report(summary: dict, score_result) -> None:
    logger.info("")
    logger.info("=" * 60)
    logger.info("STRATEGY VALIDATION REPORT")
    logger.info("=" * 60)
    logger.info("Assessment:          %s", summary["assessment"])
    logger.info("Verdict:             %s", summary["verdict"])
    logger.info("Validation Score:    %s / 100", summary["validation_score"])
    logger.info("")
    logger.info("Walk-Forward")
    logger.info("  Avg Test PF:       %s", summary["walk_forward_pf"])
    logger.info("  Avg Test Return:   %s%%", summary["walk_forward_return"])
    logger.info("")
    logger.info("Out-of-Sample")
    logger.info("  Test PF:           %s", summary["out_of_sample_pf"])
    logger.info("  Test Return:       %s%%", summary["out_of_sample_return"])
    logger.info("")
    logger.info("Monte Carlo")
    logger.info(
        "  Ruin Probability:  %.1f%%",
        summary["monte_carlo_probability_of_ruin"] * 100,
    )
    logger.info("")
    logger.info("Score Breakdown")
    for criterion, points in score_result.breakdown.items():
        logger.info("  %s: +%s", criterion, points)
    logger.info("")
    logger.info("Interpretation")
    assessment = summary["assessment"]
    if assessment == "Tradable":
        logger.info("  Strategy shows consistent edge across validation tests.")
    elif assessment == "Stable":
        logger.info("  Strategy is promising but needs monitoring before deployment.")
    elif assessment == "Overfitted":
        logger.info("  Strategy likely overfit — in-sample gains do not hold out-of-sample.")
    else:
        logger.info("  Strategy needs parameter or logic improvements before further testing.")
    logger.info("=" * 60)


def main() -> None:
    config = load_platform_config()
    validation_cfg = config.get("validation", {})
    backtest_cfg = config["backtest"]

    candles_path = ROOT / config["data"]["processed_path"]
    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    parameter_grid = build_parameter_grid(validation_cfg, backtest_cfg)
    experiments_path = ROOT / "research" / "experiments"
    experiment_folder = create_experiment(str(experiments_path))
    relative_path = experiment_folder.relative_to(ROOT)

    wf_cfg = validation_cfg.get("walk_forward", {})
    walk_forward = WalkForwardValidator(
        parameter_grid=parameter_grid,
        train_window_days=wf_cfg.get("train_window_days", 90),
        test_window_days=wf_cfg.get("test_window_days", 30),
        step_days=wf_cfg.get("step_days", 30),
    ).run(df)

    walk_forward_df = walk_forward.to_dataframe()
    walk_forward_df.to_csv(experiment_folder / "walk_forward.csv", index=False)

    splitter = DatasetSplitter(
        train_pct=validation_cfg.get("train_pct", 0.7),
        test_pct=validation_cfg.get("test_pct", 0.3),
    )
    train_df, test_df = splitter.split(df)

    oos = OutOfSampleValidator(parameter_grid).run(train_df, test_df)
    test_result = backtest_with_params(test_df, oos.best_config)
    train_result = backtest_with_params(train_df, oos.best_config)

    with (experiment_folder / "out_of_sample.json").open("w", encoding="utf-8") as handle:
        json.dump(oos.to_dict(), handle, indent=2)

    mc_cfg = validation_cfg.get("monte_carlo", {})
    monte_carlo = MonteCarloValidator(
        simulations=mc_cfg.get("simulations", 1000),
        random_seed=mc_cfg.get("random_seed", 42),
        ruin_threshold_pct=mc_cfg.get("ruin_threshold_pct", 50.0),
    ).run(test_result.trades, test_result.initial_balance)

    with (experiment_folder / "monte_carlo.json").open("w", encoding="utf-8") as handle:
        json.dump(monte_carlo.to_dict(), handle, indent=2)
    monte_carlo.to_dataframe().to_csv(experiment_folder / "monte_carlo.csv", index=False)

    score = compute_validation_score(
        oos.test_metrics,
        monte_carlo.probability_of_ruin,
        pass_threshold=validation_cfg.get("pass_score_threshold", 70),
    )
    summary = build_validation_summary(
        walk_forward_pf=walk_forward.average_test_profit_factor,
        walk_forward_return=walk_forward.average_test_return_pct,
        out_of_sample_pf=oos.test_metrics.profit_factor,
        out_of_sample_return=oos.test_metrics.total_return_pct,
        monte_carlo_ruin_probability=monte_carlo.probability_of_ruin,
        validation_score=score,
    )

    with (experiment_folder / "validation_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    config_snapshot = {
        "experiment_id": experiment_folder.name,
        "type": "validation",
        "validation": validation_cfg,
        "parameter_grid": parameter_grid,
        "best_oos_config": oos.best_config_name,
    }
    with (experiment_folder / "config.yaml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(config_snapshot, handle, sort_keys=False)

    notes = _build_notes(summary, oos, walk_forward, monte_carlo)
    (experiment_folder / "notes.md").write_text(notes, encoding="utf-8")

    charts = ValidationChartGenerator()
    charts.plot_walk_forward(walk_forward_df, experiment_folder / "walk_forward.png")
    charts.plot_equity_compare(
        train_result.equity_curve,
        test_result.equity_curve,
        experiment_folder / "equity_compare.png",
    )
    charts.plot_drawdown_compare(
        train_result.equity_curve,
        test_result.equity_curve,
        experiment_folder / "drawdown_compare.png",
    )
    charts.plot_monte_carlo_distribution(
        monte_carlo.to_dataframe(),
        experiment_folder / "monte_carlo_distribution.png",
    )

    logger.info("Created experiment: %s", relative_path)
    logger.info("Walk-forward iterations: %s", len(walk_forward.iterations))
    logger.info("Out-of-sample best config: %s", oos.best_config_name)
    logger.info("Monte Carlo simulations: %s", monte_carlo.simulations)
    log_report(summary, score)


def _build_notes(summary, oos, walk_forward, monte_carlo) -> str:
    return f"""# Strategy Validation — {summary.get('verdict', 'N/A')}

## Assessment

**{summary['assessment']}** — Score {summary['validation_score']}/100

## Walk-Forward ({len(walk_forward.iterations)} iterations)

- Average test profit factor: {summary['walk_forward_pf']}
- Average test return: {summary['walk_forward_return']}%

## Out-of-Sample

- Best config: `{oos.best_config_name}`
- Test profit factor: {summary['out_of_sample_pf']}
- Test return: {summary['out_of_sample_return']}%

## Monte Carlo ({monte_carlo.simulations} simulations)

- Expected return: {monte_carlo.expected_return_pct}%
- Worst drawdown: {monte_carlo.worst_drawdown_pct}%
- 95% return CI: [{monte_carlo.return_ci_lower_pct}%, {monte_carlo.return_ci_upper_pct}%]
- Probability of ruin: {summary['monte_carlo_probability_of_ruin'] * 100:.1f}%

## Conclusion

{summary['assessment']}: review charts and CSV artifacts for detailed analysis.
"""


if __name__ == "__main__":
    main()
