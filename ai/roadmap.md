# Roadmap

## Sprint 1 — Research Foundation (Current)

**Status:** In progress

Deliver the core research pipeline:

- [x] Project structure and Makefile
- [x] MT5 CSV conversion pipeline
- [x] Candle validation
- [x] EMA, RSI, ATR indicators
- [x] EMA/RSI strategy with filters
- [x] Position-based backtest engine
- [x] Performance analytics and summary.json
- [x] Optimization grid runner
- [x] Experiment folder system
- [x] Equity curve plotting
- [x] Unit tests for core modules
- [x] AI documentation scaffold

**Exit criteria:** `make backtest` and `make optimize` produce complete experiment folders.

---

## Sprint 2 — Validation & Datasets

**Goal:** Robust research methodology before scaling strategies.

| Item | Description |
|------|-------------|
| Walk-forward testing | Rolling train/test windows with out-of-sample metrics |
| Dataset registry | Versioned datasets in `research/datasets/` with metadata |
| Train/test split | Core module for temporal splitting without leakage |
| Monte Carlo | Resample trades/equity for confidence intervals |
| Sharpe / Sortino | Implement real ratio calculations (replace placeholders) |
| Best config promotion | Copy winning experiments to `research/best/` |

---

## Sprint 3 — Strategy Library & Portfolio

**Goal:** Support multiple strategies and combined analytics.

| Item | Description |
|------|-------------|
| Strategy registry | Discover and instantiate strategies by name from config |
| Additional strategies | Mean reversion, breakout, multi-timeframe |
| Portfolio backtest | Multiple strategies on shared capital |
| Correlation analysis | Cross-strategy return correlation |
| Risk overlays | Max open positions, sector exposure limits |

---

## Sprint 4 — Paper Trading

**Goal:** Real-time signal generation without capital risk.

| Item | Description |
|------|-------------|
| Paper broker adapter | Simulated order fills with slippage model |
| Live candle feed adapter | Interface for streaming OHLC (CSV replay first) |
| Order journal | Extend experiment system for live session logs |
| Reconciliation | Compare paper fills vs backtest expectations |

---

## Sprint 5 — Live Trading & Multi-Broker

**Goal:** Controlled production execution.

| Item | Description |
|------|-------------|
| Broker abstraction | Unified order/position interface |
| MT5 live adapter | Real order routing (infrastructure only) |
| Risk kill switch | Hard stops on daily loss, max drawdown |
| Secrets management | Environment-based credential loading |
| Audit log | Immutable execution trail |

---

## Sprint 6 — AI Agent Integration

**Goal:** AI-assisted research within platform guardrails.

| Item | Description |
|------|-------------|
| Agent runtime | Orchestrate research tasks from `ai/workflows/` |
| Experiment analysis | Agents read summary.json and suggest parameter changes |
| Hypothesis tracking | Link notes.md entries to config changes |
| Guardrails | Agents cannot bypass core risk rules or write outside research/ |
| Human-in-the-loop | Approval gate before any live execution command |

---

## Long-Term Vision

```
Raw Data → Validate → Research → Optimize → Walk-Forward → Paper → Live
                ↑                                              ↓
                └──────────── AI-assisted iteration ───────────┘
```

The platform grows by adding adapters and apps, never by polluting `core/` with I/O or execution concerns.

## Risk Register

| Risk | Mitigation |
|------|------------|
| Look-ahead bias in backtests | Bar-by-bar engine; walk-forward in Sprint 2 |
| Overfitting from optimization | Out-of-sample validation; Monte Carlo |
| Core layer contamination | Strict import linting (future CI rule) |
| Experiment sprawl | Standardized artifact schema; `research/best/` curation |
