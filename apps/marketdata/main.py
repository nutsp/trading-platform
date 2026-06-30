import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.marketdata.base import MarketDataProvider
from infrastructure.marketdata.csv_provider import CsvMarketDataProvider
from infrastructure.marketdata.mock_live_provider import MockLiveMarketDataProvider
from infrastructure.marketdata.mt5_export_provider import MT5ExportMarketDataProvider

import yaml

CONFIG_PATH = ROOT / "configs" / "marketdata" / "sample.yaml"
OUTPUT_PATH = ROOT / "research" / "reports" / "marketdata_sample.csv"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def create_provider(config: dict) -> MarketDataProvider:
    provider_name = config.get("provider", "csv")
    paths = config.get("paths", {})
    processed_dir = ROOT / paths.get("processed_dir", "data/processed")
    raw_dir = ROOT / paths.get("raw_dir", "data/raw")
    symbol = config["symbol"]

    if provider_name == "csv":
        return CsvMarketDataProvider(processed_dir=processed_dir)

    if provider_name == "mt5_export":
        return MT5ExportMarketDataProvider(
            raw_dir=raw_dir,
            raw_file=paths.get("raw_file", "input.csv"),
            symbol=symbol,
        )

    if provider_name == "mock_live":
        return MockLiveMarketDataProvider(processed_dir=processed_dir, symbol=symbol)

    raise ValueError(
        f"Unknown provider: {provider_name}. Use csv, mt5_export, or mock_live."
    )


def print_summary(
    provider_name: str,
    symbol: str,
    timeframe: str,
    symbols: list[str],
    tick,
    candles,
    output_path: Path,
) -> None:
    print("")
    print("=" * 60)
    print("MARKET DATA REPORT")
    print("=" * 60)
    print(f"Provider connected:  {provider_name}")
    print(f"Available symbols:   {', '.join(symbols)}")
    print("")
    print(f"Symbol:              {symbol}")
    print(f"Timeframe:           {timeframe}")
    print(f"Row count:           {len(candles)}")
    if not candles.empty:
        print(f"From:                {candles['time'].min()}")
        print(f"To:                  {candles['time'].max()}")
    print("")
    print("Latest tick")
    print(f"  Bid:               {tick.bid}")
    print(f"  Ask:               {tick.ask}")
    print(f"  Time:              {tick.time}")
    print("")
    print(f"Saved sample to:     {output_path}")
    print("")
    print("Read-only mode — no broker or order execution.")
    print("=" * 60)


def main() -> None:
    config = load_config()
    provider_name = config.get("provider", "csv")
    symbol = config["symbol"]
    timeframe = config.get("timeframe", "M15")
    limit = int(config.get("limit", 500))

    provider = create_provider(config)

    try:
        provider.connect()
        print(f"Provider connected: {provider_name}")

        symbols = provider.get_symbols()
        print(f"Symbols: {', '.join(symbols)}")

        tick = provider.get_latest_tick(symbol)
        candles = provider.get_candles(symbol, timeframe, limit)

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        candles.to_csv(OUTPUT_PATH, index=False)

        print_summary(
            provider_name,
            symbol,
            timeframe,
            symbols,
            tick,
            candles,
            OUTPUT_PATH.relative_to(ROOT),
        )
    finally:
        provider.disconnect()


if __name__ == "__main__":
    main()
