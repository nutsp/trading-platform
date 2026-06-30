from core.experiment.models import (
    EquityPoint,
    ExperimentComparison,
    ExperimentDetail,
    ExperimentSummary,
    OptimizationResult,
    TradeRecord,
    ValidationResult,
)
from core.ports.experiment_repository import ExperimentRepository


class ExperimentNotFoundError(Exception):
    def __init__(self, exp_id: str) -> None:
        super().__init__(f"Experiment not found: {exp_id}")
        self.exp_id = exp_id


class ExperimentService:
    def __init__(self, reader: ExperimentRepository) -> None:
        self.reader = reader

    def list_experiments(self) -> list[ExperimentSummary]:
        return [self.reader.build_summary(exp_id) for exp_id in self.reader.list_experiment_ids()]

    def get_experiment(self, exp_id: str) -> ExperimentDetail:
        self._ensure_exists(exp_id)
        return self.reader.build_detail(exp_id)

    def get_summary(self, exp_id: str) -> ExperimentSummary:
        self._ensure_exists(exp_id)
        return self.reader.build_summary(exp_id)

    def get_trades(self, exp_id: str, limit: int = 100) -> list[TradeRecord]:
        self._ensure_exists(exp_id)
        return self.reader.read_trades(exp_id, limit=limit)

    def get_equity(self, exp_id: str) -> list[EquityPoint]:
        self._ensure_exists(exp_id)
        return self.reader.read_equity(exp_id)

    def get_optimization(self, exp_id: str) -> list[OptimizationResult]:
        self._ensure_exists(exp_id)
        return self.reader.read_optimization(exp_id)

    def get_top10(self, exp_id: str) -> list[OptimizationResult]:
        self._ensure_exists(exp_id)
        return self.reader.read_top10(exp_id)

    def get_validation(self, exp_id: str) -> ValidationResult:
        self._ensure_exists(exp_id)
        return self.reader.build_validation(exp_id)

    def compare_experiments(self, exp_ids: list[str]) -> ExperimentComparison:
        summaries: list[ExperimentSummary] = []
        for exp_id in exp_ids:
            self._ensure_exists(exp_id)
            summaries.append(self.reader.build_summary(exp_id))
        return ExperimentComparison(exp_ids=exp_ids, summaries=summaries)

    def _ensure_exists(self, exp_id: str) -> None:
        if not self.reader.experiment_exists(exp_id):
            raise ExperimentNotFoundError(exp_id)
