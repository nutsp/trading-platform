# Project Definition

## Mission

Build a production-grade **Trading Research Platform** that supports the full lifecycle of systematic trading research — from raw market data ingestion through backtesting, optimization, validation, and eventually live execution.

Sprint 1 scope is **research only**. No broker connectivity, no live orders, no AI agent runtime.

## Problem Statement

Retail and proprietary quant teams need a repeatable, auditable pipeline to:

1. Ingest historical candle data (starting with MT5 CSV exports)
2. Validate data quality before any simulation
3. Apply technical indicators and strategy rules consistently
4. Simulate position-based trades with risk controls
5. Measure performance with standardized metrics
6. Track every experiment with immutable artifacts

Ad-hoc scripts fail at scale because they mix I/O, strategy logic, and reporting. This platform separates concerns so each layer can evolve independently.

## Sprint 1 Deliverables

| Component | Location | Responsibility |
|-----------|----------|----------------|
| MT5 CSV converter | `infrastructure/datasource/mt5_csv/` | Normalize broker export format |
| Candle loader | `infrastructure/storage/csv/` | Read processed candles |
| Candle validator | `core/data/` | Schema and OHLC integrity checks |
| EMA / RSI / ATR | `core/indicators/` | Technical indicators |
| Strategy interface | `core/strategy/base.py` | Protocol for all strategies |
| EMA RSI strategy | `core/strategy/ema_rsi.py` | Reference implementation |
| Position sizing | `core/risk/` | Fixed-fractional risk model |
| Backtest engine | `core/backtest/` | Bar-by-bar position simulation |
| Report generator | `infrastructure/storage/csv/` | Persist trades, equity, summary |
| Optimization runner | `core/optimizer/` | Grid search orchestration |
| Experiment journal | `core/journal/` + `infrastructure/journal/` | ID allocation and folder creation |
| Plot generator | `infrastructure/visualization/` | Equity curve charts |

## Non-Goals (Sprint 1)

- Live or paper trading
- Broker API integration
- AI agent execution
- Database storage (CSV only)
- Web UI or REST API

## Success Criteria

- `make backtest` produces a complete experiment folder with all required artifacts
- `make optimize` runs a parameter grid and saves the best configuration
- Core modules pass unit tests without filesystem access
- New strategies can be added by implementing the `Strategy` protocol

## Stakeholders

- **Quant researcher** — runs backtests and optimizations, reviews experiment folders
- **Platform engineer** — extends infrastructure adapters and apps
- **Future AI agents** — consume `ai/` documentation and experiment artifacts

## Technology Stack

- Python 3.13
- pandas, numpy, matplotlib
- YAML configuration
- Makefile for common workflows
