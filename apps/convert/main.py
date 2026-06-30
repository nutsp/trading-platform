import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.datasource.mt5_csv.converter import MT5CsvConverter
from infrastructure.storage.csv.candle_storage import CandleCsvWriter

import pandas as pd
import yaml


def load_config() -> dict:
    config_path = ROOT / "configs" / "default.yaml"
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main() -> None:
    config = load_config()
    raw_path = ROOT / config["data"]["raw_path"]
    output_path = ROOT / config["data"]["processed_path"]

    raw_df = pd.read_csv(raw_path, sep="\t")
    converted = MT5CsvConverter().convert(raw_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    CandleCsvWriter().save(converted, str(output_path))

    print(f"Saved: {output_path}")
    print(f"Rows: {len(converted)}")


if __name__ == "__main__":
    main()
