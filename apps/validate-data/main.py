import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.data.validator import validate_candles
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

import yaml


def load_config() -> dict:
    config_path = ROOT / "configs" / "default.yaml"
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main() -> None:
    config = load_config()
    candles_path = ROOT / config["data"]["processed_path"]

    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    print("Validation passed")
    print(f"Rows: {len(df)}")
    print(f"From: {df['time'].min()}")
    print(f"To:   {df['time'].max()}")


if __name__ == "__main__":
    main()
