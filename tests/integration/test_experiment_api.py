import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from infrastructure.journal.experiment_reader import ExperimentReader
from core.experiment.service import ExperimentNotFoundError, ExperimentService


@pytest.fixture
def experiments_dir(tmp_path: Path) -> Path:
    exp = tmp_path / "EXP0001"
    exp.mkdir()
    (exp / "config.yaml").write_text("type: backtest\nsymbol: XAUUSD\n")
    (exp / "summary.json").write_text(
        json.dumps(
            {
                "initial_balance": 1000.0,
                "final_balance": 1100.0,
                "total_return_pct": 10.0,
                "total_trades": 5,
                "win_rate": 60.0,
                "profit_factor": 1.5,
                "max_drawdown_pct": -5.0,
            }
        )
    )
    (exp / "trades.csv").write_text(
        "entry_time,exit_time,side,entry_price,exit_price,pnl,result\n"
        "2026-01-01 08:00:00,2026-01-01 09:00:00,BUY,100.0,101.0,10.0,WIN\n"
        "2026-01-01 10:00:00,2026-01-01 11:00:00,SELL,101.0,100.0,5.0,WIN\n"
    )
    (exp / "equity.csv").write_text(
        "time,balance\n"
        "2026-01-01 08:00:00,1010.0\n"
        "2026-01-01 11:00:00,1015.0\n"
    )

    validation = tmp_path / "EXP0002"
    validation.mkdir()
    (validation / "config.yaml").write_text("type: validation\n")
    (validation / "validation_summary.json").write_text(
        json.dumps(
            {
                "walk_forward_pf": 1.2,
                "walk_forward_return": 5.0,
                "out_of_sample_pf": 1.1,
                "out_of_sample_return": 3.0,
                "monte_carlo_probability_of_ruin": 0.0,
                "validation_score": 70,
                "verdict": "PASS",
                "assessment": "Robust",
                "score_breakdown": {"drawdown": 30},
            }
        )
    )
    (validation / "optimization.csv").write_text(
        "config_name,total_return_pct,max_drawdown_pct,profit_factor,win_rate,total_trades,final_balance\n"
        "cfg_a,10.0,-5.0,1.5,60.0,10,1100.0\n"
    )
    (validation / "top10.csv").write_text(
        "config_name,total_return_pct,max_drawdown_pct,profit_factor,win_rate,total_trades,final_balance\n"
        "cfg_a,10.0,-5.0,1.5,60.0,10,1100.0\n"
    )
    return tmp_path


def test_reader_lists_experiments(experiments_dir: Path) -> None:
    reader = ExperimentReader(experiments_dir)
    assert reader.list_experiment_ids() == ["EXP0001", "EXP0002"]


def test_reader_builds_summary(experiments_dir: Path) -> None:
    reader = ExperimentReader(experiments_dir)
    summary = reader.build_summary("EXP0001")
    assert summary.exp_id == "EXP0001"
    assert summary.experiment_type == "backtest"
    assert summary.total_return_pct == pytest.approx(10.0)
    assert summary.total_trades == 5


def test_reader_reads_trades_with_limit(experiments_dir: Path) -> None:
    reader = ExperimentReader(experiments_dir)
    trades = reader.read_trades("EXP0001", limit=1)
    assert len(trades) == 1
    assert trades[0].side == "BUY"


def test_reader_returns_empty_for_missing_files(experiments_dir: Path) -> None:
    reader = ExperimentReader(experiments_dir)
    assert reader.read_trades("EXP0002") == []
    assert reader.read_equity("EXP0002") == []


def test_reader_builds_validation(experiments_dir: Path) -> None:
    reader = ExperimentReader(experiments_dir)
    result = reader.build_validation("EXP0002")
    assert result.validation_score == 70
    assert result.verdict == "PASS"


def test_service_raises_for_missing_experiment(experiments_dir: Path) -> None:
    service = ExperimentService(ExperimentReader(experiments_dir))
    with pytest.raises(ExperimentNotFoundError):
        service.get_experiment("EXP9999")


def test_service_compare_experiments(experiments_dir: Path) -> None:
    service = ExperimentService(ExperimentReader(experiments_dir))
    comparison = service.compare_experiments(["EXP0001", "EXP0002"])
    assert comparison.exp_ids == ["EXP0001", "EXP0002"]
    assert len(comparison.summaries) == 2


def test_api_health_and_experiments(experiments_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from apps.api import main as api_main

    monkeypatch.setattr(
        api_main,
        "load_config",
        lambda: {"experiments_dir": str(experiments_dir), "host": "127.0.0.1", "port": 8000},
    )
    client = TestClient(api_main.create_app())

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    experiments = client.get("/experiments")
    assert experiments.status_code == 200
    assert len(experiments.json()) == 2

    detail = client.get("/experiments/EXP0001")
    assert detail.status_code == 200
    assert detail.json()["exp_id"] == "EXP0001"

    missing = client.get("/experiments/EXP9999")
    assert missing.status_code == 404

    compare = client.get("/compare", params={"exp_ids": "EXP0001,EXP0002"})
    assert compare.status_code == 200
    assert len(compare.json()["summaries"]) == 2
