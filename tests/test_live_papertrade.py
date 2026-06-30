import pytest
import pandas as pd

from core.live_papertrade.engine import LiveEngineConfig, LivePaperTradingEngine
from core.live_papertrade.state import LiveEventType, LivePaperState
from core.strategy.ema_rsi import EMARSIStrategy, EMARSIStrategyConfig
from infrastructure.marketdata.mock_live_provider import MockLiveMarketDataProvider


def _make_candles(n: int = 300) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=n, freq="15min"),
            "open": [20.0 + i * 0.001 for i in range(n)],
            "high": [20.5 + i * 0.001 for i in range(n)],
            "low": [19.5 + i * 0.001 for i in range(n)],
            "close": [20.2 + i * 0.001 for i in range(n)],
            "volume": [1000.0] * n,
        }
    )


def test_live_paper_state_daily_reset() -> None:
    state = LivePaperState(
        symbol="XAGUSD",
        initial_balance=1000.0,
        balance=1000.0,
        equity=1000.0,
    )
    state.reset_daily_if_needed(pd.Timestamp("2026-01-01").date())
    state.daily_realized_pnl = -50.0
    state.reset_daily_if_needed(pd.Timestamp("2026-01-02").date())
    assert state.daily_realized_pnl == 0.0


def test_live_paper_engine_runs_with_mock_live(tmp_path) -> None:
    df = _make_candles(300)
    df.to_csv(tmp_path / "XAGUSD.csv", index=False)

    provider = MockLiveMarketDataProvider(tmp_path, "XAGUSD")
    provider.connect()

    strategy = EMARSIStrategy(
        config=EMARSIStrategyConfig(
            min_atr=0.001,
            max_atr=10.0,
            allowed_hours=list(range(0, 24)),
            cooldown_bars=0,
        )
    )
    engine = LivePaperTradingEngine(
        LiveEngineConfig(
            symbol="XAGUSD",
            initial_balance=1000.0,
            max_ticks=50,
            poll_interval_seconds=0,
            save_every_ticks=10,
        ),
        strategy,
    )

    snapshots: list = []

    def on_snapshot(state: LivePaperState) -> None:
        snapshots.append(state.tick_count)

    result = engine.run(provider, on_snapshot=on_snapshot)
    provider.disconnect()

    assert result.state.tick_count == 50
    assert any(e.event_type == LiveEventType.START for e in result.state.events)
    assert any(e.event_type == LiveEventType.STOP for e in result.state.events)
    assert len(snapshots) >= 1
