import re
from dataclasses import dataclass
from typing import Final

EXPERIMENT_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"^EXP(\d{4})$")


@dataclass(frozen=True)
class ExperimentId:
    value: str

    @classmethod
    def from_number(cls, number: int) -> "ExperimentId":
        if number < 1 or number > 9999:
            raise ValueError("Experiment number must be between 1 and 9999")
        return cls(f"EXP{number:04d}")

    @classmethod
    def parse(cls, raw: str) -> "ExperimentId":
        if not EXPERIMENT_ID_PATTERN.match(raw):
            raise ValueError(f"Invalid experiment id: {raw}")
        return cls(raw)

    @property
    def number(self) -> int:
        return int(self.value.replace("EXP", ""))


def next_experiment_id(existing_ids: list[str]) -> ExperimentId:
    numbers = []
    for raw in existing_ids:
        try:
            numbers.append(ExperimentId.parse(raw).number)
        except ValueError:
            continue

    next_number = max(numbers, default=0) + 1
    return ExperimentId.from_number(next_number)


@dataclass(frozen=True)
class ExperimentArtifacts:
    experiment_id: ExperimentId
    config_file: str = "config.yaml"
    summary_file: str = "summary.json"
    trades_file: str = "trades.csv"
    equity_file: str = "equity.csv"
    equity_plot_file: str = "equity.png"
    notes_file: str = "notes.md"
    dataset_file: str = "dataset.json"
    optimization_file: str = "optimization.csv"
    top10_file: str = "top10.csv"

    def artifact_names(self) -> tuple[str, ...]:
        return (
            self.config_file,
            self.summary_file,
            self.trades_file,
            self.equity_file,
            self.equity_plot_file,
            self.notes_file,
            self.dataset_file,
            self.optimization_file,
            self.top10_file,
        )
