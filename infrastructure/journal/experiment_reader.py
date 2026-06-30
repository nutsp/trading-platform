import json
import re
from pathlib import Path

import pandas as pd
import yaml

from core.experiment.models import (
    EquityPoint,
    ExperimentDetail,
    ExperimentSummary,
    OptimizationResult,
    TradeRecord,
    ValidationResult,
)
from core.journal.experiment import EXPERIMENT_ID_PATTERN

SUMMARY_CANDIDATES = (
    "summary.json",
    "portfolio_summary.json",
    "paper_summary.json",
    "live_summary.json",
)

TRADES_CANDIDATES = (
    "trades.csv",
    "portfolio_trades.csv",
    "paper_trades.csv",
    "live_trades.csv",
)

EQUITY_CANDIDATES = (
    "equity.csv",
    "equity_curve.csv",
    "portfolio_equity.csv",
    "paper_equity.csv",
    "live_equity.csv",
)

TYPE_BY_SUMMARY = {
    "summary.json": "backtest",
    "portfolio_summary.json": "portfolio",
    "paper_summary.json": "paper",
    "live_summary.json": "live_paper",
}


class ExperimentReader:
    """Filesystem adapter for experiment artifacts."""

    def __init__(self, experiments_dir: str | Path) -> None:
        self.experiments_dir = Path(experiments_dir)

    def list_experiment_ids(self) -> list[str]:
        if not self.experiments_dir.exists():
            return []

        return sorted(
            path.name
            for path in self.experiments_dir.iterdir()
            if path.is_dir() and EXPERIMENT_ID_PATTERN.match(path.name)
        )

    def experiment_exists(self, exp_id: str) -> bool:
        return (self.experiments_dir / exp_id).is_dir()

    def list_files(self, exp_id: str) -> list[str]:
        folder = self._folder(exp_id)
        if not folder.exists():
            return []
        return sorted(item.name for item in folder.iterdir() if item.is_file())

    def read_config(self, exp_id: str) -> dict:
        path = self._folder(exp_id) / "config.yaml"
        if not path.exists():
            return {}
        with path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
        return data if isinstance(data, dict) else {}

    def read_summary_json(self, exp_id: str) -> dict:
        path = self._find_file(exp_id, SUMMARY_CANDIDATES)
        return self._read_json(path)

    def read_validation_summary(self, exp_id: str) -> dict:
        path = self._folder(exp_id) / "validation_summary.json"
        return self._read_json(path)

    def read_trades(self, exp_id: str, limit: int = 100) -> list[TradeRecord]:
        path = self._find_file(exp_id, TRADES_CANDIDATES)
        if path is None:
            return []

        df = pd.read_csv(path)
        if limit > 0:
            df = df.head(limit)

        records: list[TradeRecord] = []
        for row in df.to_dict(orient="records"):
            records.append(
                TradeRecord(
                    symbol=row.get("symbol"),
                    entry_time=_stringify(row.get("entry_time")),
                    exit_time=_stringify(row.get("exit_time")),
                    side=row.get("side"),
                    entry_price=_float_or_none(row.get("entry_price")),
                    exit_price=_float_or_none(row.get("exit_price")),
                    pnl=_float_or_none(row.get("pnl")),
                    result=row.get("result"),
                )
            )
        return records

    def read_equity(self, exp_id: str) -> list[EquityPoint]:
        path = self._find_file(exp_id, EQUITY_CANDIDATES)
        if path is None:
            return []

        df = pd.read_csv(path)
        points: list[EquityPoint] = []
        for row in df.to_dict(orient="records"):
            points.append(
                EquityPoint(
                    time=_stringify(row.get("time")),
                    balance=_float_or_none(row.get("balance")),
                    equity=_float_or_none(row.get("equity")),
                )
            )
        return points

    def read_optimization(self, exp_id: str) -> list[OptimizationResult]:
        path = self._folder(exp_id) / "optimization.csv"
        if not path.exists():
            return []

        df = pd.read_csv(path)
        results: list[OptimizationResult] = []
        for row in df.to_dict(orient="records"):
            results.append(
                OptimizationResult(
                    config_name=row.get("config_name") or row.get("config"),
                    total_return_pct=_float_or_none(row.get("total_return_pct")),
                    max_drawdown_pct=_float_or_none(row.get("max_drawdown_pct")),
                    profit_factor=_float_or_none(row.get("profit_factor")),
                    win_rate=_float_or_none(row.get("win_rate")),
                    total_trades=_int_or_none(row.get("total_trades")),
                    final_balance=_float_or_none(row.get("final_balance")),
                )
            )
        return results

    def read_top10(self, exp_id: str) -> list[OptimizationResult]:
        path = self._folder(exp_id) / "top10.csv"
        if not path.exists():
            return self.read_optimization(exp_id)[:10]

        df = pd.read_csv(path)
        results: list[OptimizationResult] = []
        for row in df.to_dict(orient="records"):
            results.append(
                OptimizationResult(
                    config_name=row.get("config_name") or row.get("config"),
                    total_return_pct=_float_or_none(row.get("total_return_pct")),
                    max_drawdown_pct=_float_or_none(row.get("max_drawdown_pct")),
                    profit_factor=_float_or_none(row.get("profit_factor")),
                    win_rate=_float_or_none(row.get("win_rate")),
                    total_trades=_int_or_none(row.get("total_trades")),
                    final_balance=_float_or_none(row.get("final_balance")),
                )
            )
        return results

    def build_summary(self, exp_id: str) -> ExperimentSummary:
        files = self.list_files(exp_id)
        config = self.read_config(exp_id)
        summary_data = self.read_summary_json(exp_id)
        validation_data = self.read_validation_summary(exp_id)

        experiment_type = config.get("type", "unknown")
        summary_path = self._find_file(exp_id, SUMMARY_CANDIDATES)
        if summary_path is not None:
            experiment_type = TYPE_BY_SUMMARY.get(summary_path.name, experiment_type)
        if validation_data:
            experiment_type = "validation"

        return ExperimentSummary(
            exp_id=exp_id,
            experiment_type=str(experiment_type),
            initial_balance=_float_or_none(summary_data.get("initial_balance")),
            final_balance=_float_or_none(
                summary_data.get("final_balance") or summary_data.get("equity")
            ),
            total_return_pct=_float_or_none(summary_data.get("total_return_pct")),
            total_trades=_int_or_none(summary_data.get("total_trades")),
            win_rate=_float_or_none(summary_data.get("win_rate")),
            profit_factor=_float_or_none(summary_data.get("profit_factor")),
            max_drawdown_pct=_float_or_none(summary_data.get("max_drawdown_pct")),
            validation_score=_int_or_none(validation_data.get("validation_score")),
            verdict=validation_data.get("verdict"),
            assessment=validation_data.get("assessment"),
            files=files,
        )

    def build_detail(self, exp_id: str) -> ExperimentDetail:
        summary = self.build_summary(exp_id)
        summary_data = self.read_summary_json(exp_id)
        if not summary_data and summary.validation_score is not None:
            summary_data = self.read_validation_summary(exp_id)

        return ExperimentDetail(
            exp_id=exp_id,
            experiment_type=summary.experiment_type,
            config=self.read_config(exp_id),
            summary=summary_data,
            files=summary.files,
        )

    def build_validation(self, exp_id: str) -> ValidationResult:
        data = self.read_validation_summary(exp_id)
        if not data:
            return ValidationResult()

        return ValidationResult(
            walk_forward_pf=_float_or_none(data.get("walk_forward_pf")),
            walk_forward_return=_float_or_none(data.get("walk_forward_return")),
            out_of_sample_pf=_float_or_none(data.get("out_of_sample_pf")),
            out_of_sample_return=_float_or_none(data.get("out_of_sample_return")),
            monte_carlo_probability_of_ruin=_float_or_none(
                data.get("monte_carlo_probability_of_ruin")
            ),
            validation_score=_int_or_none(data.get("validation_score")),
            verdict=data.get("verdict"),
            assessment=data.get("assessment"),
            score_breakdown=data.get("score_breakdown") or {},
        )

    def _folder(self, exp_id: str) -> Path:
        return self.experiments_dir / exp_id

    def _find_file(self, exp_id: str, candidates: tuple[str, ...]) -> Path | None:
        folder = self._folder(exp_id)
        for name in candidates:
            path = folder / name
            if path.exists():
                return path
        return None

    @staticmethod
    def _read_json(path: Path | None) -> dict:
        if path is None or not path.exists():
            return {}
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}


def _stringify(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return str(value)


def _float_or_none(value) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_or_none(value) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
