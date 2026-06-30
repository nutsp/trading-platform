import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.config.loader import ConfigLoader
from infrastructure.logging.setup import configure_logging


def load_platform_config() -> dict:
    return ConfigLoader(ROOT / "configs").load()


def setup_app_logging(level: str = "INFO") -> logging.Logger:
    configure_logging(level)
    return logging.getLogger("trading_platform")
