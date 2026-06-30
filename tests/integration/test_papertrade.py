import pytest
import pandas as pd

from core.papertrade.account import PaperAccount
from core.papertrade.order import OrderSide, OrderType, PaperOrder
from infrastructure.datasource.replay_csv.candle_replay import CandleReplay
from datetime import datetime


def test_paper_account_open_close() -> None:
    from core.papertrade.position import PaperPosition

    account = PaperAccount(initial_balance=1000.0, balance=1000.0, equity=1000.0)
    position = PaperPosition(
        symbol="XAGUSD",
        side="BUY",
        entry_time=datetime(2026, 1, 1),
        entry_price=100.0,
        stop_loss=98.0,
        take_profit=106.0,
        size=5.0,
    )
    account.open_position(position)
    assert account.can_open_position("XAGUSD") is False

    closed = account.close_position("XAGUSD", 106.0, datetime(2026, 1, 2), "WIN")
    assert closed.pnl == pytest.approx(30.0)
    assert account.balance == pytest.approx(1030.0)


def test_market_order_fill_applies_spread_and_slippage() -> None:
    order = PaperOrder(
        symbol="XAGUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1.0,
        stop_loss=98.0,
        take_profit=106.0,
        spread=0.0004,
        slippage=0.0001,
    )
    fill = order.fill_price(100.0)
    assert fill == pytest.approx(100.0003)


def test_candle_replay_yields_in_order(tmp_path) -> None:
    csv_path = tmp_path / "TEST.csv"
    df = pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=5, freq="15min"),
            "open": [1.0] * 5,
            "high": [2.0] * 5,
            "low": [0.5] * 5,
            "close": [1.5] * 5,
            "volume": [100] * 5,
        }
    )
    df.to_csv(csv_path, index=False)

    replay = CandleReplay(csv_path, start_time="2026-01-01 00:30:00")
    rows = list(replay)
    assert len(rows) == 3
    assert pd.Timestamp(rows[0]["time"]) == pd.Timestamp("2026-01-01 00:30:00")
