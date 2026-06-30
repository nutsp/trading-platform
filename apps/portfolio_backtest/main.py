import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.journal.experiment_storage import create_experiment
from core.portfolio.correlation import compute_correlation_matrix
from core.portfolio.portfolio import PortfolioConfig, PortfolioLimits, SymbolStrategyConfig
from core.portfolio.portfolio_backtest import PortfolioBacktestEngine
from core.portfolio.portfolio_report import build_portfolio_summary
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.storage.csv.multi_symbol_loader import MultiSymbolCandleLoader
from infrastructure.storage.csv.portfolio_report_storage import PortfolioReportWriter

import yaml

CONFIG_PATH = ROOT / "configs" / "portfolio" / "sample.yaml"
PROCESSED_DIR = ROOT / "data" / "processed"
EXPERIMENTS_DIR = ROOT / "research" / "experiments"

ALLOWED_HOURS_PRESETS = {
    "hA": list(range(7, 21)),
    "hB": list(range(8, 18)),
    "hC": list(range(13, 21)),
}


def load_portfolio_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def build_portfolio_config(raw: dict) -> PortfolioConfig:
    portfolio_cfg = raw["portfolio"]
    limits = PortfolioLimits(
        initial_balance=portfolio_cfg.get("initial_balance", 1000.0),
        max_total_risk_pct=portfolio_cfg.get("max_total_risk_pct", 0.03),
        max_symbol_risk_pct=portfolio_cfg.get("max_symbol_risk_pct", 0.01),
        max_open_positions=portfolio_cfg.get("max_open_positions", 3),
        max_daily_loss_pct=portfolio_cfg.get("max_daily_loss_pct", 0.05),
    )

    bindings: list[SymbolStrategyConfig] = []
    for strategy_entry in raw.get("strategies", []):
        strategy_name = strategy_entry["name"]
        for symbol_entry in strategy_entry.get("symbols", []):
            bindings.append(
                SymbolStrategyConfig(
                    symbol=symbol_entry["symbol"],
                    strategy_name=strategy_name,
                    config=symbol_entry.get("config", {}),
                )
            )

    return PortfolioConfig(
        symbols=raw.get("symbols", []),
        bindings=bindings,
        limits=limits,
    )


def resolve_allowed_hours(config: dict) -> list[int]:
    if "allowed_hours" in config:
        return config["allowed_hours"]
    preset = config.get("allowed_hours_name", "hA")
    return ALLOWED_HOURS_PRESETS.get(preset, list(range(7, 21)))


def build_strategy(binding: SymbolStrategyConfig) -> EMARSIStrategy:
    cfg = binding.config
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


def print_summary(summary: dict) -> None:
    print("")
    print("=" * 60)
    print("PORTFOLIO BACKTEST REPORT")
    print("=" * 60)
    print(f"Initial Balance:     {summary['initial_balance']}")
    print(f"Final Balance:       {summary['final_balance']}")
    print(f"Total Return:        {summary['total_return_pct']}%")
    print(f"Total Trades:        {summary['total_trades']}")
    print(f"Win Rate:            {summary['win_rate']}%")
    print(f"Profit Factor:       {summary['profit_factor']}")
    print(f"Max Drawdown:        {summary['max_drawdown_pct']}%")
    print("")
    print(f"Best Symbol:         {summary['best_symbol']}")
    print(f"Worst Symbol:        {summary['worst_symbol']}")
    print("")
    print("PnL by Symbol")
    for symbol, pnl in summary["pnl_by_symbol"].items():
        trades = summary["trades_by_symbol"].get(symbol, 0)
        print(f"  {symbol}: {pnl:>8} ({trades} trades)")
    print("")
    exposure = summary["exposure_summary"]
    print("Risk Exposure")
    print(f"  Max open risk:     {exposure['max_total_open_risk_pct'] * 100:.2f}%")
    print(f"  Avg open positions:{exposure['avg_open_positions']}")
    print(f"  Max buy exposure:  {exposure['max_buy_exposure']}")
    print(f"  Max sell exposure: {exposure['max_sell_exposure']}")
    print("=" * 60)


def main() -> None:
    raw_config = load_portfolio_config(CONFIG_PATH)
    portfolio_config = build_portfolio_config(raw_config)
    traded_symbols = portfolio_config.traded_symbols()

    loader = MultiSymbolCandleLoader(PROCESSED_DIR)
    candles = loader.load(traded_symbols)

    strategies = {binding.symbol: build_strategy(binding) for binding in portfolio_config.bindings}
    prepared = {symbol: strategies[symbol].prepare(candles[symbol]) for symbol in traded_symbols}

    engine = PortfolioBacktestEngine(portfolio_config)
    result = engine.run(prepared, strategies)
    summary = build_portfolio_summary(result)

    close_series = MultiSymbolCandleLoader.close_series(
        {symbol: candles[symbol] for symbol in raw_config.get("symbols", traded_symbols)}
    )
    correlation = compute_correlation_matrix(close_series)

    experiment_folder = create_experiment(str(EXPERIMENTS_DIR))
    relative_path = experiment_folder.relative_to(ROOT)

    with (experiment_folder / "config.yaml").open("w", encoding="utf-8") as handle:
        yaml.safe_dump(
            {"experiment_id": experiment_folder.name, "type": "portfolio", **raw_config},
            handle,
            sort_keys=False,
        )

    writer = PortfolioReportWriter()
    writer.save_summary(summary, experiment_folder / "portfolio_summary.json")
    writer.save_trades(result, experiment_folder / "portfolio_trades.csv")
    writer.save_equity(result, experiment_folder / "portfolio_equity.csv")
    writer.save_correlation(correlation, experiment_folder / "correlation.csv")
    writer.save_notes(summary, experiment_folder.name, experiment_folder / "portfolio_notes.md")

    print(f"Created experiment: {relative_path}")
    print(f"Symbols traded: {', '.join(traded_symbols)}")
    print_summary(summary)


if __name__ == "__main__":
    main()
