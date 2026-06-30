"""Configuration loading from YAML files."""

from pathlib import Path

import yaml


def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


class ConfigLoader:
    """Loads and merges split configuration files into a single dict."""

    SECTION_FILES = {
        "data": "data.yaml",
        "backtest": "backtest.yaml",
        "risk": "risk.yaml",
        "strategy": "strategy.yaml",
        "optimize": "optimizer.yaml",
        "validation": "validation.yaml",
    }

    def __init__(self, config_dir: str | Path) -> None:
        self.config_dir = Path(config_dir)

    def load(self) -> dict:
        sections = {
            name: _load_yaml(self.config_dir / filename)
            for name, filename in self.SECTION_FILES.items()
        }

        backtest = {**sections["backtest"], **sections["risk"]}

        return {
            "data": sections["data"],
            "backtest": backtest,
            "strategy": sections["strategy"],
            "optimize": sections["optimize"],
            "validation": sections["validation"],
        }

    def load_section(self, section: str) -> dict:
        filename = self.SECTION_FILES.get(section)
        if filename is None:
            raise KeyError(f"Unknown config section: {section}")
        return _load_yaml(self.config_dir / filename)
