import pytest

from core.portfolio.allocation import calculate_portfolio_position_size, position_risk_amount
from core.portfolio.exposure import compute_exposure
from core.portfolio.portfolio_backtest import PortfolioPosition
from datetime import datetime


def test_position_risk_amount() -> None:
    assert position_risk_amount(100.0, 98.0, 5.0) == pytest.approx(10.0)


def test_allocation_respects_portfolio_cap() -> None:
    size = calculate_portfolio_position_size(
        balance=1000.0,
        entry=100.0,
        stop_loss=98.0,
        max_symbol_risk_pct=0.01,
        max_total_risk_pct=0.03,
        current_total_risk=25.0,
        current_symbol_risk=0.0,
    )
    assert size == pytest.approx(2.5)


def test_allocation_zero_when_symbol_budget_exhausted() -> None:
    size = calculate_portfolio_position_size(
        balance=1000.0,
        entry=100.0,
        stop_loss=98.0,
        max_symbol_risk_pct=0.01,
        max_total_risk_pct=0.03,
        current_total_risk=0.0,
        current_symbol_risk=10.0,
    )
    assert size == 0.0


def test_exposure_tracks_open_positions() -> None:
    positions = {
        "XAUUSD": PortfolioPosition(
            symbol="XAUUSD",
            strategy_name="ema_rsi",
            side="BUY",
            entry_time=datetime(2026, 1, 1),
            entry_price=100.0,
            stop_loss=98.0,
            take_profit=106.0,
            size=5.0,
            risk_amount=10.0,
        )
    }
    exposure = compute_exposure(positions, 1000.0)
    assert exposure.open_positions_count == 1
    assert exposure.total_open_risk == pytest.approx(10.0)
    assert exposure.buy_exposure == pytest.approx(500.0)
