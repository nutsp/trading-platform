import pytest
import pandas as pd

from core.data.validator import validate_candles
from core.risk.position_size import calculate_position_size
from core.journal.experiment import next_experiment_id
from infrastructure.journal.experiment_storage import create_experiment, get_next_experiment_id
from core.indicators.ema import add_ema
from core.indicators.rsi import add_rsi
from core.indicators.atr import add_atr
from core.optimizer.runner import OptimizationRunner


def _sample_candles() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=300, freq="15min"),
            "open": [100.0 + i * 0.01 for i in range(300)],
            "high": [100.5 + i * 0.01 for i in range(300)],
            "low": [99.5 + i * 0.01 for i in range(300)],
            "close": [100.2 + i * 0.01 for i in range(300)],
            "volume": [1000] * 300,
        }
    )


def test_validate_candles_passes_for_valid_data() -> None:
    validate_candles(_sample_candles())


def test_validate_candles_rejects_high_below_low() -> None:
    df = _sample_candles()
    df.loc[0, "high"] = 90.0
    with pytest.raises(ValueError, match="high < low"):
        validate_candles(df)


def test_calculate_position_size() -> None:
    size = calculate_position_size(balance=1000, entry=100, stop_loss=98, risk_per_trade=0.01)
    assert size == pytest.approx(5.0)


def test_next_experiment_id_increments() -> None:
    assert next_experiment_id([]).value == "EXP0001"
    assert next_experiment_id(["EXP0001", "EXP0003"]).value == "EXP0004"


def test_get_next_experiment_id_from_directory(tmp_path) -> None:
    (tmp_path / "EXP0001").mkdir()
    (tmp_path / "EXP0002").mkdir()
    assert get_next_experiment_id(str(tmp_path)) == "EXP0003"


def test_create_experiment_allocates_next_folder(tmp_path) -> None:
    (tmp_path / "EXP0001").mkdir()
    folder = create_experiment(str(tmp_path))
    assert folder.name == "EXP0002"
    assert folder.is_dir()


def test_create_experiment_never_overwrites(tmp_path) -> None:
    existing = tmp_path / "EXP0001"
    existing.mkdir()
    (existing / "summary.json").write_text("{}", encoding="utf-8")

    folder = create_experiment(str(tmp_path))

    assert folder.name == "EXP0002"
    assert (existing / "summary.json").read_text(encoding="utf-8") == "{}"


def test_optimization_rank_results() -> None:
    df = pd.DataFrame(
        {
            "config_name": ["a", "b", "c"],
            "profit_factor": [1.5, 2.0, 1.8],
            "max_drawdown_pct": [-10.0, -5.0, -8.0],
            "total_return_pct": [5.0, 3.0, 10.0],
        }
    )
    ranked = OptimizationRunner.rank_results(df)
    assert ranked.iloc[0]["config_name"] == "b"
    assert ranked.iloc[1]["config_name"] == "c"


def test_indicators_add_expected_columns() -> None:
    df = _sample_candles()
    df = add_ema(df, windows=(12, 26))
    df = add_rsi(df)
    df = add_atr(df)
    assert {"ema12", "ema26", "rsi", "atr"}.issubset(df.columns)
