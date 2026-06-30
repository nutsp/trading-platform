import json

import pytest

from core.analytics.summary import build_summary
from core.backtest.engine import BacktestConfig, BacktestEngine
from core.journal.experiment import ExperimentArtifacts, ExperimentId
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.journal.experiment_storage import ExperimentFolderGenerator
from infrastructure.storage.csv.report_storage import ReportGenerator
from tests.helpers import ColumnSignalStrategy, candle_row, make_candles


def test_experiment_folder_contains_required_artifacts(tmp_path) -> None:
    config = {
        "data": {"processed_path": "data/processed/candles.csv"},
        "backtest": {"initial_balance": 1000.0},
        "strategy": {"name": "test"},
    }
    dataset = {"source": "unit-test", "row_count": 2}

    folder, artifacts = ExperimentFolderGenerator(tmp_path).create(config, dataset=dataset)

    assert folder.is_dir()
    assert (folder / artifacts.config_file).exists()
    assert (folder / artifacts.notes_file).exists()
    assert (folder / artifacts.dataset_file).exists()

    config_data = (folder / artifacts.config_file).read_text(encoding="utf-8")
    assert "experiment_id" in config_data
    assert artifacts.experiment_id.value.startswith("EXP")


def test_experiment_backtest_artifacts_written_to_tmp_path(tmp_path) -> None:
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=104.0, low=99.5),
    )
    result = BacktestEngine(
        config=BacktestConfig(initial_balance=1000.0, cooldown_bars=0)
    ).run(candles, ColumnSignalStrategy(atr=1.0))
    summary = build_summary(result)

    folder, artifacts = ExperimentFolderGenerator(tmp_path).create(
        {"type": "backtest"},
        dataset={"source": "synthetic", "row_count": len(candles)},
    )

    ReportGenerator().save_backtest_result(
        result=result,
        summary=summary,
        trades_path=str(folder / artifacts.trades_file),
        equity_path=str(folder / artifacts.equity_file),
        summary_path=str(folder / artifacts.summary_file),
    )

    assert (folder / artifacts.trades_file).exists()
    assert (folder / artifacts.equity_file).exists()
    assert (folder / artifacts.summary_file).exists()

    with (folder / artifacts.summary_file).open(encoding="utf-8") as handle:
        summary_data = json.load(handle)

    assert summary_data["total_trades"] == len(result.trades)
    assert summary_data["final_balance"] == pytest.approx(result.final_balance)


def test_experiment_artifacts_contract_names() -> None:
    artifacts = ExperimentArtifacts(experiment_id=ExperimentId.from_number(1))
    names = set(artifacts.artifact_names())
    assert {
        "config.yaml",
        "summary.json",
        "trades.csv",
        "equity.csv",
        "notes.md",
        "dataset.json",
    }.issubset(names)
