import pytest
import pandas as pd

from core.backtest.engine import BacktestConfig, BacktestEngine
from tests.helpers import ColumnSignalStrategy, candle_row, make_candles


def _run(candles: pd.DataFrame, config: BacktestConfig | None = None) -> BacktestEngine:
    engine = BacktestEngine(config=config or BacktestConfig(initial_balance=1000.0))
    return engine.run(candles, ColumnSignalStrategy(atr=1.0))


def test_no_overlapping_positions() -> None:
    candles = make_candles(
        candle_row(0, signal="BUY", high=100.5, low=99.5),
        candle_row(1, high=103.0, low=100.0),
        candle_row(2, signal="BUY", high=100.5, low=99.5),
        candle_row(3, high=103.0, low=100.0),
    )
    result = _run(candles).trades

    assert len(result) == 2
    assert result[0].exit_time <= result[1].entry_time


def test_buy_hits_take_profit() -> None:
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=104.0, low=99.5),
    )
    trade = _run(candles).trades[0]

    assert trade.side == "BUY"
    assert trade.result == "WIN"
    assert trade.exit_price == pytest.approx(103.0)


def test_buy_hits_stop_loss() -> None:
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=100.0, low=97.0),
    )
    trade = _run(candles).trades[0]

    assert trade.side == "BUY"
    assert trade.result == "LOSS"
    assert trade.exit_price == pytest.approx(98.5)


def test_sell_hits_take_profit() -> None:
    candles = make_candles(
        candle_row(0, signal="SELL", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=100.5, low=96.0),
    )
    trade = _run(candles).trades[0]

    assert trade.side == "SELL"
    assert trade.result == "WIN"
    assert trade.exit_price == pytest.approx(97.0)


def test_sell_hits_stop_loss() -> None:
    candles = make_candles(
        candle_row(0, signal="SELL", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=103.0, low=99.5),
    )
    trade = _run(candles).trades[0]

    assert trade.side == "SELL"
    assert trade.result == "LOSS"
    assert trade.exit_price == pytest.approx(101.5)


def test_sl_checked_before_tp_when_both_hit_same_candle() -> None:
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=105.0, low=97.0),
    )
    trade = _run(candles).trades[0]

    assert trade.result == "LOSS"
    assert trade.exit_price == pytest.approx(98.5)


def test_cooldown_after_loss_prevents_immediate_reentry() -> None:
    config = BacktestConfig(initial_balance=1000.0, cooldown_bars=2)
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=100.0, low=97.0),
        candle_row(2, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(3, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(4, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(5, close=100.0, high=104.0, low=99.5),
    )
    result = _run(candles, config)

    assert len(result.trades) == 2
    assert result.trades[0].result == "LOSS"
    assert result.trades[1].result == "WIN"


def test_daily_loss_stop_prevents_further_entries() -> None:
    config = BacktestConfig(
        initial_balance=1000.0,
        risk_per_trade=0.01,
        max_daily_loss_pct=0.02,
        cooldown_bars=0,
    )
    candles = make_candles(
        candle_row(0, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(1, close=100.0, high=100.0, low=97.0),
        candle_row(2, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(3, close=100.0, high=100.0, low=97.0),
        candle_row(4, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(5, close=100.0, high=100.0, low=97.0),
        candle_row(6, signal="BUY", close=100.0, high=100.5, low=99.5),
        candle_row(7, close=100.0, high=104.0, low=99.5),
    )
    result = _run(candles, config)

    assert len(result.trades) == 3
