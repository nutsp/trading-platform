import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps._bootstrap import load_platform_config, setup_app_logging
from core.data.validator import validate_candles
from infrastructure.storage.csv.candle_storage import CandleCsvLoader

logger = setup_app_logging()


def main() -> None:
    config = load_platform_config()
    candles_path = ROOT / config["data"]["processed_path"]

    df = CandleCsvLoader().load(str(candles_path))
    validate_candles(df)

    logger.info("Validation passed")
    logger.info("Rows: %s", len(df))
    logger.info("From: %s", df["time"].min())
    logger.info("To:   %s", df["time"].max())


if __name__ == "__main__":
    main()
