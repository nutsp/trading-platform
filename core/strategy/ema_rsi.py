from dataclasses import dataclass, field

import pandas as pd

from core.indicators.atr import add_atr
from core.indicators.ema import add_ema
from core.indicators.rsi import add_rsi
from core.signal.signal import Signal, TradeSignal


@dataclass
class EMARSIStrategyConfig:
    min_atr: float | None = None
    max_atr: float | None = None
    use_trend_filter: bool = True
    trend_ema_window: int = 200
    allowed_hours: list[int] = field(
        default_factory=lambda: list(range(7, 21)),
    )
    cooldown_bars: int = 3
    max_daily_loss_pct: float = 0.03


class EMARSIStrategy:
    BASE_INDICATORS = ("ema12", "ema26", "ema50", "rsi", "atr")

    def __init__(self, config: EMARSIStrategyConfig | None = None) -> None:
        self.config = config or EMARSIStrategyConfig()

    @property
    def indicator_columns(self) -> tuple[str, ...]:
        columns = list(self.BASE_INDICATORS)
        if self.config.use_trend_filter:
            columns.append(f"ema{self.config.trend_ema_window}")
        return tuple(columns)

    def prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        windows = (12, 26, 50)
        if self.config.use_trend_filter:
            windows = (*windows, self.config.trend_ema_window)

        result = add_ema(df, windows=windows)
        result = add_rsi(result)
        return add_atr(result)

    def generate(self, row: pd.Series) -> TradeSignal:
        ema12 = row["ema12"]
        ema26 = row["ema26"]
        rsi = row["rsi"]
        atr = row["atr"]
        close = row["close"]

        side: Signal | None = None
        if ema12 > ema26 and rsi > 50:
            side = Signal.BUY
        elif ema12 < ema26 and rsi < 50:
            side = Signal.SELL

        if side is None:
            return TradeSignal(
                side=Signal.WAIT,
                reason=f"no signal: ema12={ema12:.4f}, ema26={ema26:.4f}, rsi={rsi:.2f}",
                confidence=0.0,
            )

        blocked = self._filter_reason(side, row, ema12, ema26, rsi, atr, close)
        if blocked:
            return TradeSignal(side=Signal.WAIT, reason=blocked, confidence=0.0)

        if side == Signal.BUY:
            return TradeSignal(
                side=Signal.BUY,
                reason=f"ema12 ({ema12:.4f}) > ema26 ({ema26:.4f}), rsi ({rsi:.2f}) > 50",
                confidence=min(1.0, abs(rsi - 50) / 50),
            )

        return TradeSignal(
            side=Signal.SELL,
            reason=f"ema12 ({ema12:.4f}) < ema26 ({ema26:.4f}), rsi ({rsi:.2f}) < 50",
            confidence=min(1.0, abs(rsi - 50) / 50),
        )

    def _filter_reason(
        self,
        side: Signal,
        row: pd.Series,
        ema12: float,
        ema26: float,
        rsi: float,
        atr: float,
        close: float,
    ) -> str | None:
        cfg = self.config

        if cfg.min_atr is not None and atr < cfg.min_atr:
            return f"atr ({atr:.4f}) below min_atr ({cfg.min_atr})"

        if cfg.max_atr is not None and atr > cfg.max_atr:
            return f"atr ({atr:.4f}) above max_atr ({cfg.max_atr})"

        if cfg.use_trend_filter:
            trend_col = f"ema{cfg.trend_ema_window}"
            trend_ema = row[trend_col]
            if side == Signal.BUY and close <= trend_ema:
                return (
                    f"trend filter: close ({close:.4f}) <= "
                    f"ema{cfg.trend_ema_window} ({trend_ema:.4f})"
                )
            if side == Signal.SELL and close >= trend_ema:
                return (
                    f"trend filter: close ({close:.4f}) >= "
                    f"ema{cfg.trend_ema_window} ({trend_ema:.4f})"
                )

        candle_hour = pd.Timestamp(row["time"]).hour
        if cfg.allowed_hours and candle_hour not in cfg.allowed_hours:
            return f"session filter: hour {candle_hour} not in allowed_hours"

        return None
