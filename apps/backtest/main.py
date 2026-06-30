import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps._bootstrap import load_platform_config, setup_app_logging
from core.analytics.summary import build_summary
from core.backtest.engine import BacktestConfig, BacktestEngine
from core.data.validator import validate_candles
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.journal.experiment_storage import ExperimentFolderGenerator
from infrastructure.storage.csv.candle_storage import CandleCsvLoader
from infrastructure.storage.csv.report_storage import ReportGenerator
from infrastructure.visualization.equity_plot import EquityCurvePlotter

logger = setup_app_logging()


def build_strategy(config: dict) -> EMARSIStrategy:
    strategy_cfg = config["strategy"]
    backtest_cfg = config["backtest"]
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=strategy_cfg.get("min_atr"),
            max_atr=strategy_cfg.get("max_atr"),
            use_trend_filter=strategy_cfg.get("use_trend_filter", True),
            trend_ema_window=strategy_cfg.get("trend_ema_window", 200),
            allowed_hours=strategy_cfg.get("allowed_hours", list(range(7, 21))),
            cooldown_bars=backtest_cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=backtest_cfg.get("max_daily_loss_pct", 0.03),
        )
    )


def build_engine(config: dict) -> BacktestEngine:
    backtest_cfg = config["backtest"]
    return BacktestEngine(
        config=BacktestConfig(
            initial_balance=backtest_cfg.get("initial_balance", 1000.0),
            risk_per_trade=backtest_cfg.get("risk_per_trade", 0.01),
            cooldown_bars=backtest_cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=backtest_cfg.get("max_daily_loss_pct", 0.03),
            stop_atr_multiplier=backtest_cfg.get("stop_atr_multiplier", 1.5),
            take_profit_atr_multiplier=backtest_cfg.get("take_profit_atr_multiplier", 3.0),
        )
    )


def log_summary(summary_dict: dict) -> None:
    logger.info("Backtest Result")
    logger.info("===============")
    logger.info("Initial Balance:     %s", summary_dict["initial_balance"])
    logger.info("Final Balance:       %s", summary_dict["final_balance"])
    logger.info("Total Return:        %s%%", summary_dict["total_return_pct"])
    logger.info("Total Trades:        %s", summary_dict["total_trades"])
    logger.info("Win Rate:            %s%%", summary_dict["win_rate"])
    logger.info("Profit Factor:       %s", summary_dict["profit_factor"])
    logger.info("Average Win:         %s", summary_dict["average_win"])
    logger.info("Average Loss:        %s", summary_dict["average_loss"])
    logger.info("Largest Win:         %s", summary_dict["largest_win"])
    logger.info("Largest Loss:        %s", summary_dict["largest_loss"])
    logger.info("Average Trade:       %s", summary_dict["average_trade"])
    logger.info("Max Drawdown:        %s%%", summary_dict["max_drawdown_pct"])
    logger.info("Expectancy:          %s", summary_dict["expectancy"])
    logger.info("Consecutive Wins:    %s", summary_dict["consecutive_wins"])
    logger.info("Consecutive Losses:  %s", summary_dict["consecutive_losses"])
    logger.info("Trades Per Day:      %s", summary_dict["trades_per_day"])


def main() -> None:
    config = load_platform_config()
    candles_path = ROOT / config["data"]["processed_path"]

    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    strategy = build_strategy(config)
    engine = build_engine(config)
    result = engine.run(df, strategy)
    summary = build_summary(result)

    dataset = {
        "source": str(candles_path.relative_to(ROOT)),
        "row_count": len(df),
        "from": str(df["time"].min()),
        "to": str(df["time"].max()),
    }

    experiment_root = ROOT / "research" / "experiments"
    folder, artifacts = ExperimentFolderGenerator(experiment_root).create(config, dataset=dataset)

    reporter = ReportGenerator()
    reporter.save_backtest_result(
        result=result,
        summary=summary,
        trades_path=str(folder / artifacts.trades_file),
        equity_path=str(folder / artifacts.equity_file),
        summary_path=str(folder / artifacts.summary_file),
    )

    EquityCurvePlotter().plot(
        equity_csv_path=str(folder / artifacts.equity_file),
        output_path=str(folder / artifacts.equity_plot_file),
        title=f"Equity Curve — {artifacts.experiment_id.value}",
    )

    log_summary(summary.to_dict())
    logger.info("Experiment: %s", folder)


if __name__ == "__main__":
    main()
