import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.data.validator import validate_candles
from infrastructure.journal.experiment_storage import create_experiment
from core.papertrade.engine import PaperEngineConfig, PaperTradingEngine
from core.papertrade.report import build_paper_summary
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.datasource.replay_csv.candle_replay import CandleReplay
from infrastructure.storage.csv.paper_report_storage import PaperReportWriter

import pandas as pd
import yaml

CONFIG_PATH = ROOT / "configs" / "papertrade" / "sample.yaml"
PROCESSED_DIR = ROOT / "data" / "processed"
EXPERIMENTS_DIR = ROOT / "research" / "experiments"

ALLOWED_HOURS_PRESETS = {
    "hA": list(range(7, 21)),
    "hB": list(range(8, 18)),
    "hC": list(range(13, 21)),
}


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def resolve_allowed_hours(strategy_config: dict) -> list[int]:
    if "allowed_hours" in strategy_config:
        return strategy_config["allowed_hours"]
    preset = strategy_config.get("allowed_hours_name", "hA")
    return ALLOWED_HOURS_PRESETS.get(preset, list(range(7, 21)))


def build_strategy(raw: dict) -> EMARSIStrategy:
    cfg = raw.get("strategy_config", {})
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=cfg.get("min_atr"),
            max_atr=cfg.get("max_atr"),
            use_trend_filter=cfg.get("use_trend_filter", True),
            trend_ema_window=cfg.get("trend_ema_window", 200),
            allowed_hours=resolve_allowed_hours(cfg),
            cooldown_bars=cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=cfg.get("max_daily_loss_pct", 0.03),
        )
    )


def build_engine_config(raw: dict) -> PaperEngineConfig:
    strategy_cfg = raw.get("strategy_config", {})
    return PaperEngineConfig(
        symbol=raw["symbol"],
        initial_balance=raw.get("initial_balance", 1000.0),
        risk_per_trade=raw.get("risk_per_trade", 0.01),
        spread=raw.get("spread", 0.0002),
        slippage=raw.get("slippage", 0.0001),
        max_open_positions=raw.get("max_open_positions", 1),
        max_daily_loss_pct=raw.get("max_daily_loss_pct", 0.05),
        stop_atr_multiplier=raw.get("stop_atr_multiplier", 1.5),
        take_profit_atr_multiplier=raw.get("take_profit_atr_multiplier", 3.0),
        cooldown_bars=strategy_cfg.get("cooldown_bars", 3),
    )


def print_summary(summary: dict, symbol: str, candle_count: int, event_count: int) -> None:
    print("")
    print("=" * 60)
    print("PAPER TRADING REPORT")
    print("=" * 60)
    print(f"Symbol:              {symbol}")
    print(f"Candles replayed:    {candle_count}")
    print(f"Events logged:       {event_count}")
    print("")
    print(f"Initial Balance:     {summary['initial_balance']}")
    print(f"Final Balance:       {summary['final_balance']}")
    print(f"Equity:              {summary['equity']}")
    print(f"Total Return:        {summary['total_return_pct']}%")
    print(f"Realized PnL:        {summary['realized_pnl']}")
    print(f"Unrealized PnL:      {summary['unrealized_pnl']}")
    print("")
    print(f"Total Trades:        {summary['total_trades']}")
    print(f"Win Rate:            {summary['win_rate']}%")
    print(f"Profit Factor:       {summary['profit_factor']}")
    print(f"Max Drawdown:        {summary['max_drawdown_pct']}%")
    print("")
    print(f"Daily Stops:         {summary['daily_stop_count']}")
    print(f"Risk Rejections:     {summary['risk_rejected_count']}")
    print(f"Open Positions:      {summary['open_positions']}")
    print("=" * 60)
    print("No real orders placed — paper simulation only.")


def main() -> None:
    raw = load_config()
    symbol = raw["symbol"]
    candle_path = PROCESSED_DIR / f"{symbol}.csv"

    replay_cfg = raw.get("replay", {})
    replay = CandleReplay(
        path=candle_path,
        start_time=replay_cfg.get("start_time"),
        end_time=replay_cfg.get("end_time"),
        speed_multiplier=replay_cfg.get("speed_multiplier", 0),
        candle_interval_seconds=raw.get("candle_interval_seconds", 900),
    )
    candles_df = replay.load()
    validate_candles(candles_df)

    strategy = build_strategy(raw)
    prepared_df = strategy.prepare(candles_df)

    engine = PaperTradingEngine(build_engine_config(raw), strategy)
    result = engine.run(row for _, row in prepared_df.iterrows())
    summary = build_paper_summary(result)

    experiment_folder = create_experiment(str(EXPERIMENTS_DIR))
    relative_path = experiment_folder.relative_to(ROOT)

    with (experiment_folder / "config.yaml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(
            {"experiment_id": experiment_folder.name, "type": "papertrade", **raw},
            handle,
            sort_keys=False,
        )

    writer = PaperReportWriter()
    writer.save_summary(summary, experiment_folder / "paper_summary.json")
    writer.save_trades(result, experiment_folder / "paper_trades.csv")
    writer.save_equity(result, experiment_folder / "paper_equity.csv")
    writer.save_events(result, experiment_folder / "paper_events.csv")
    writer.save_notes(summary, experiment_folder.name, symbol, experiment_folder / "paper_notes.md")

    print(f"Created experiment: {relative_path}")
    print_summary(summary, symbol, replay.candle_count(), len(result.events))


if __name__ == "__main__":
    main()
