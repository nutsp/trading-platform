# Glossary

Domain vocabulary used consistently across code, configs, experiments, and documentation.

## Market Data

| Term | Definition |
|------|------------|
| **Candle** | A single OHLCV bar for a fixed time interval (e.g. 15-minute). |
| **OHLCV** | Open, High, Low, Close, Volume — required candle fields. |
| **MT5 CSV** | MetaTrader 5 tab-separated export with `<DATE>`, `<TIME>`, `<OPEN>`, etc. |
| **Processed candles** | Normalized CSV with columns: `time`, `open`, `high`, `low`, `close`, `volume`. |

## Signals & Strategy

| Term | Definition |
|------|------------|
| **Signal** | Domain enum: `BUY`, `SELL`, or `WAIT`. |
| **TradeSignal** | Signal plus human-readable `reason` and `confidence` score. |
| **Strategy** | Component that prepares indicators and generates signals per bar. |
| **Indicator** | Derived series (EMA, RSI, ATR) computed from price data. |
| **Filter** | Strategy rule that blocks a signal (e.g. session hours, ATR bounds, trend EMA). |
| **Cooldown** | Bars to wait after a losing trade before taking new entries. |

## Positions & Risk

| Term | Definition |
|------|------------|
| **Position** | An open or closed trade with entry, stop-loss, take-profit, and size. |
| **Stop Loss (SL)** | Price level that closes a losing position. |
| **Take Profit (TP)** | Price level that closes a winning position. |
| **Position Size** | Units traded, derived from account balance and risk per trade. |
| **Risk Per Trade** | Fraction of balance risked if stop-loss is hit (e.g. 1% = 0.01). |
| **Fixed Fractional Sizing** | Position size = (balance × risk%) / (entry − stop distance). |
| **Daily Loss Limit** | Halt new entries when realized daily loss exceeds threshold. |

## Backtesting

| Term | Definition |
|------|------------|
| **Backtest** | Simulation of strategy rules over historical candles. |
| **Bar-by-bar** | Engine processes one candle at a time without future data. |
| **Equity Curve** | Account balance after each closed trade over time. |
| **Drawdown** | Decline from a prior equity peak, expressed as percentage. |
| **Profit Factor** | Gross profit divided by gross loss. |
| **Expectancy** | Average expected PnL per trade: (win_rate × avg_win) + (loss_rate × avg_loss). |
| **Win Rate** | Percentage of closed trades that were profitable. |

## Research & Experiments

| Term | Definition |
|------|------------|
| **Experiment** | A single research run with immutable artifacts in `research/experiments/`. |
| **Experiment ID** | Sequential identifier: `EXP0001`, `EXP0002`, … |
| **config.yaml** | Snapshot of all parameters used for the run. |
| **summary.json** | Standardized performance metrics for the run. |
| **notes.md** | Researcher's qualitative observations and next steps. |
| **Optimization** | Grid search over parameter combinations to find best config. |
| **Best Config** | Highest-ranked parameter set from an optimization run. |

## Architecture

| Term | Definition |
|------|------------|
| **Core** | Pure business logic layer — no filesystem, plotting, or network I/O. |
| **Infrastructure** | Adapters for files, data sources, visualization, and persistence. |
| **App** | CLI entrypoint that orchestrates config, core, and infrastructure. |
| **Strategy Protocol** | Interface (`prepare`, `generate`, `indicator_columns`) all strategies implement. |
| **Adapter** | Infrastructure class that translates external formats to core types. |

## Future Concepts (Not Yet Implemented)

| Term | Planned Meaning |
|------|-----------------|
| **Walk-Forward** | Rolling optimization on in-sample data, validation on out-of-sample windows. |
| **Paper Trading** | Live signal generation with simulated fills, no real capital. |
| **Broker Adapter** | Infrastructure component that sends orders to a real broker. |
| **Portfolio** | Multiple strategies sharing capital with combined risk constraints. |
| **AI Agent** | Automated researcher that proposes and runs experiments within guardrails. |

## Abbreviations

| Abbr | Meaning |
|------|---------|
| ATR | Average True Range |
| EMA | Exponential Moving Average |
| RSI | Relative Strength Index |
| OHLC | Open-High-Low-Close |
| PnL | Profit and Loss |
| SL | Stop Loss |
| TP | Take Profit |
| DDD | Domain-Driven Design |
