import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps._bootstrap import load_platform_config, setup_app_logging
from infrastructure.datasource.mt5_csv.converter import MT5CsvConverter
from infrastructure.storage.csv.candle_storage import CandleCsvWriter

import pandas as pd

logger = setup_app_logging()


def main() -> None:
    config = load_platform_config()
    raw_path = ROOT / config["data"]["raw_path"]
    output_path = ROOT / config["data"]["processed_path"]

    raw_df = pd.read_csv(raw_path, sep="\t")
    converted = MT5CsvConverter().convert(raw_df)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    CandleCsvWriter().save(converted, str(output_path))

    logger.info("Saved: %s", output_path)
    logger.info("Rows: %s", len(converted))


if __name__ == "__main__":
    main()
