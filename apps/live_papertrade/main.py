import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.journal.experiment_storage import create_experiment
from core.live_papertrade.engine import LiveEngineConfig, LivePaperTradingEngine
from infrastructure.storage.csv.live_paper_report_storage import LivePaperReportWriter
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.marketdata.mock_live_provider import MockLiveMarketDataProvider

import yaml

CONFIG_PATH = ROOT / "configs" / "live_papertrade" / "sample.yaml"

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
    strategy_cfg = raw.get("strategy", {}).get("config", {})
    return EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=strategy_cfg.get("min_atr"),
            max_atr=strategy_cfg.get("max_atr"),
            use_trend_filter=strategy_cfg.get("use_trend_filter", True),
            trend_ema_window=strategy_cfg.get("trend_ema_window", 200),
            allowed_hours=resolve_allowed_hours(strategy_cfg),
            cooldown_bars=strategy_cfg.get("cooldown_bars", 3),
            max_daily_loss_pct=strategy_cfg.get("max_daily_loss_pct", 0.03),
        )
    )


def build_engine_config(raw: dict) -> LiveEngineConfig:
    account = raw.get("account", {})
    runtime = raw.get("runtime", {})
    strategy_cfg = raw.get("strategy", {}).get("config", {})

    return LiveEngineConfig(
        symbol=raw["symbol"],
        timeframe=raw.get("timeframe", "M15"),
        initial_balance=account.get("initial_balance", 1000.0),
        risk_per_trade=account.get("risk_per_trade", 0.01),
        max_open_positions=account.get("max_open_positions", 1),
        max_daily_loss_pct=account.get("max_daily_loss_pct", 0.05),
        cooldown_bars=strategy_cfg.get("cooldown_bars", 3),
        poll_interval_seconds=runtime.get("poll_interval_seconds", 0),
        max_ticks=runtime.get("max_ticks", 500),
        save_every_ticks=runtime.get("save_every_ticks", 50),
    )


def create_provider(raw: dict) -> MockLiveMarketDataProvider:
    provider_name = raw.get("provider", "mock_live")
    if provider_name != "mock_live":
        raise ValueError("Live paper trading currently requires provider: mock_live")

    paths = raw.get("paths", {})
    processed_dir = ROOT / paths.get("processed_dir", "data/processed")
    return MockLiveMarketDataProvider(processed_dir=processed_dir, symbol=raw["symbol"])


def print_summary(summary: dict, experiment_path: Path) -> None:
    print("")
    print("=" * 60)
    print("LIVE PAPER TRADING REPORT")
    print("=" * 60)
    print(f"Experiment:          {experiment_path}")
    print(f"Symbol:              {summary['symbol']}")
    print(f"Ticks processed:     {summary['tick_count']}")
    print(f"Initial Balance:     {summary['initial_balance']}")
    print(f"Final Balance:       {summary['final_balance']}")
    print(f"Equity:              {summary['equity']}")
    print(f"Total Return:        {summary['total_return_pct']}%")
    print(f"Total Trades:        {summary['total_trades']}")
    print(f"Win Rate:            {summary['win_rate']}%")
    print(f"Profit Factor:       {summary['profit_factor']}")
    print(f"Max Drawdown:        {summary['max_drawdown_pct']}%")
    print(f"Daily Stops:         {summary['daily_stop_count']}")
    print(f"Risk Rejections:     {summary['risk_rejected_count']}")
    print("")
    print("Paper simulation only — no real orders placed.")
    print("=" * 60)


def main() -> None:
    raw = load_config()
    paths = raw.get("paths", {})
    experiments_dir = ROOT / paths.get("output_dir", "research/experiments")

    experiment_folder = create_experiment(str(experiments_dir))
    relative_path = experiment_folder.relative_to(ROOT)

    with (experiment_folder / "config.yaml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(
            {"experiment_id": experiment_folder.name, "type": "live_papertrade", **raw},
            handle,
            sort_keys=False,
        )

    provider = create_provider(raw)
    strategy = build_strategy(raw)
    engine = LivePaperTradingEngine(build_engine_config(raw), strategy)
    writer = LivePaperReportWriter()

    print("Live paper session started")

    try:
        provider.connect()
        print(f"Market data provider connected: {raw.get('provider', 'mock_live')}")

        def on_snapshot(state) -> None:
            writer.save_state_snapshot(state, experiment_folder)

        result = engine.run(provider, on_snapshot=on_snapshot)
        summary = writer.save_all(result, experiment_folder)

        print(f"Candles consumed: {summary['tick_count']}")
        print(f"Simulated trades: {summary['total_trades']}")
        print(f"Final equity: {summary['equity']}")
        print(f"Reports saved: {relative_path}")
        print_summary(summary, relative_path)
    finally:
        provider.disconnect()


if __name__ == "__main__":
    main()
