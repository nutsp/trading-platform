import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.data.validator import validate_candles
from infrastructure.broker.mt5.client import MT5ReadOnlyClient
from infrastructure.storage.csv.candle_storage import CandleCsvWriter

import yaml

CONFIG_PATH = ROOT / "configs" / "broker" / "mt5.yaml"
PROCESSED_DIR = ROOT / "data" / "processed"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def output_path(symbol: str, timeframe: str) -> Path:
    return PROCESSED_DIR / f"live_{symbol}_{timeframe}.csv"


def print_summary(
    account,
    symbol_info,
    tick,
    candle_count: int,
    saved_path: Path,
) -> None:
    print("")
    print("=" * 60)
    print("MT5 READ-ONLY BROKER REPORT")
    print("=" * 60)
    print(f"Connected to MT5")
    print("")
    print("Account Info")
    print(f"  Login:        {account.login}")
    print(f"  Server:       {account.server}")
    print(f"  Balance:      {account.balance}")
    print(f"  Equity:       {account.equity}")
    print(f"  Free Margin:  {account.free_margin}")
    print(f"  Currency:     {account.currency}")
    print(f"  Leverage:     1:{account.leverage}")
    print("")
    print(f"Symbol Info — {symbol_info.symbol}")
    print(f"  Bid:          {symbol_info.bid}")
    print(f"  Ask:          {symbol_info.ask}")
    print(f"  Spread:       {symbol_info.spread}")
    print(f"  Digits:       {symbol_info.digits}")
    print(f"  Contract:     {symbol_info.trade_contract_size}")
    print("")
    print("Latest Tick")
    print(f"  Time:         {tick.time}")
    print(f"  Bid:          {tick.bid}")
    print(f"  Ask:          {tick.ask}")
    print(f"  Last:         {tick.last}")
    print("")
    print(f"Candles fetched:  {candle_count}")
    print(f"Saved to:         {saved_path}")
    print("")
    print("Read-only mode — no orders placed.")
    print("=" * 60)


def main() -> None:
    config = load_config()
    symbol = config["symbol"]
    timeframe = config["timeframe"]
    count = int(config.get("count", 500))
    terminal_path = config.get("terminal_path")

    client = MT5ReadOnlyClient(path=terminal_path)

    try:
        client.connect()
        print("Connected to MT5")

        account = client.get_account_info()
        symbol_info = client.get_symbol_info(symbol)
        tick = client.get_latest_tick(symbol)
        candles = client.get_candles(symbol, timeframe, count)

        validate_candles(candles)

        saved_path = output_path(symbol, timeframe)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        CandleCsvWriter().save(candles, str(saved_path))

        print_summary(account, symbol_info, tick, len(candles), saved_path.relative_to(ROOT))
    except ImportError as exc:
        print(f"Error: {exc}")
        raise SystemExit(1) from exc
    except ConnectionError as exc:
        print(f"Error: {exc}")
        print("Ensure MetaTrader 5 terminal is running and logged in.")
        raise SystemExit(1) from exc
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
