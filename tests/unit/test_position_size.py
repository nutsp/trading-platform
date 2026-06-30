import pytest

from core.risk.position_size import calculate_position_size


def test_position_size_standard_case() -> None:
    size = calculate_position_size(
        balance=1000,
        entry=20,
        stop_loss=19.5,
        risk_per_trade=0.01,
    )
    assert size == pytest.approx(20.0)


def test_position_size_zero_risk_distance_returns_zero() -> None:
    size = calculate_position_size(
        balance=1000,
        entry=20,
        stop_loss=20,
        risk_per_trade=0.01,
    )
    assert size == 0.0
