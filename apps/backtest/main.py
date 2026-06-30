import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.analytics.summary import build_summary
from core.backtest.engine import BacktestConfig, BacktestEngine
from core.data.validator import validate_candles
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.journal.experiment_storage import ExperimentFolderGenerator
from infrastructure.storage.csv.candle_storage import CandleCsvLoader
from infrastructure.storage.csv.report_storage import ReportGenerator
from infrastructure.visualization.equity_plot import EquityCurvePlotter

import yaml


def load_config() -> dict:
    config_path = ROOT / "configs" / "default.yaml"
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def build_strategy(config: dict) -> EMARSIStrategy:
    strategy_cfg = config["strategy"]
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=strategy_cfg.get("min_atr"),
            max_atr=strategy_cfg.get("max_atr"),
            use_trend_filter=strategy_cfg.get("use_trend_filter", True),
            trend_ema_window=strategy_cfg.get("trend_ema_window", 200),
            allowed_hours=strategy_cfg.get("allowed_hours", list(range(7, 21))),
            cooldown_bars=config["backtest"].get("cooldown_bars", 3),
            max_daily_loss_pct=config["backtest"].get("max_daily_loss_pct", 0.03),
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
        )
    )


def print_summary(summary_dict: dict) -> None:
    print("Backtest Result")
    print("===============")
    print(f"Initial Balance:     {summary_dict['initial_balance']}")
    print(f"Final Balance:       {summary_dict['final_balance']}")
    print(f"Total Return:        {summary_dict['total_return_pct']}%")
    print(f"Total Trades:        {summary_dict['total_trades']}")
    print(f"Win Rate:            {summary_dict['win_rate']}%")
    print(f"Profit Factor:       {summary_dict['profit_factor']}")
    print(f"Average Win:         {summary_dict['average_win']}")
    print(f"Average Loss:        {summary_dict['average_loss']}")
    print(f"Largest Win:         {summary_dict['largest_win']}")
    print(f"Largest Loss:        {summary_dict['largest_loss']}")
    print(f"Average Trade:       {summary_dict['average_trade']}")
    print(f"Max Drawdown:        {summary_dict['max_drawdown_pct']}%")
    print(f"Expectancy:          {summary_dict['expectancy']}")
    print(f"Consecutive Wins:    {summary_dict['consecutive_wins']}")
    print(f"Consecutive Losses:  {summary_dict['consecutive_losses']}")
    print(f"Trades Per Day:      {summary_dict['trades_per_day']}")


def main() -> None:
    config = load_config()
    candles_path = ROOT / config["data"]["processed_path"]

    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    strategy = build_strategy(config)
    engine = build_engine(config)
    result = engine.run(df, strategy)
    summary = build_summary(result)

    experiment_root = ROOT / "research" / "experiments"
    folder, artifacts = ExperimentFolderGenerator(experiment_root).create(config)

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

    print_summary(summary.to_dict())
    print("")
    print(f"Experiment: {folder}")


if __name__ == "__main__":
    main()
