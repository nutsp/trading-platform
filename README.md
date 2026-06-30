# Trading Research Platform

## Overview

The Trading Research Platform is a Python research system for systematic strategy development. Sprint 1 delivers the foundation for backtesting, optimization, and experiment tracking — without live trading, broker connectivity, or AI agents.

The platform is designed to grow into:

- Walk-forward validation
- Paper and live trading
- Multi-broker execution
- Multi-strategy portfolios
- AI-assisted research workflows

## Architecture

The codebase follows **Clean Architecture** with **Domain-Driven Design**:

```
Apps (entrypoints)
    ↓ orchestrate
Infrastructure (adapters: CSV, MT5, plots, experiment folders)
    ↓ depends on
Core (pure business logic)
```

### Dependency rule

`core/` must never import:

- Filesystem I/O
- Matplotlib / plotting
- Broker or MT5 adapters
- HTTP / REST / FastAPI

All side effects live in `infrastructure/`. Apps wire configuration, load data, invoke core logic, and persist results.

## Folder Structure

```
trading-platform/
├── apps/           CLI entrypoints (convert, validate, backtest, optimize, plot, api)
├── configs/        YAML configuration
├── core/           Domain logic (indicators, strategies, backtest, analytics)
├── data/           Raw and processed market data
├── infrastructure/ External adapters (CSV, MT5, visualization, experiment storage)
├── research/       Experiment artifacts and research outputs
├── dashboard/      Next.js experiment dashboard UI
├── tests/          Unit tests
└── ai/             AI agent documentation and workflow definitions
```

## Quick Start

```bash
cd trading-platform
make install        # create venv and install dependencies
make convert        # convert MT5 tab-separated CSV to standard candles
make validate       # validate processed candle schema
make backtest       # run backtest and create experiment folder
make optimize       # grid search and save best config experiment
make plot           # regenerate equity chart for latest experiment
make test           # run unit tests
make api            # start read-only experiment dashboard API
```

Place MT5 export files in `data/raw/input.csv` before running `make convert`.

## Experiment Dashboard API

Start the local read-only API to inspect experiments, reports, trades, equity curves, and validation results:

```bash
make api
```

Open Swagger docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Endpoints:

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | API health check |
| GET | `/experiments` | List all experiments |
| GET | `/experiments/{exp_id}` | Experiment detail |
| GET | `/experiments/{exp_id}/summary` | Performance summary |
| GET | `/experiments/{exp_id}/trades?limit=100` | Trade log |
| GET | `/experiments/{exp_id}/equity` | Equity curve |
| GET | `/experiments/{exp_id}/optimization` | Optimization grid results |
| GET | `/experiments/{exp_id}/validation` | Validation summary |
| GET | `/compare?exp_ids=EXP0001,EXP0002` | Compare experiments |

Configuration: `configs/api/sample.yaml` (`host`, `port`, `experiments_dir`).

The API is read-only — no trading actions, no broker execution, no file writes.

## Experiment Dashboard UI

Start the API and local web dashboard to inspect experiments visually:

```bash
make api                 # terminal 1 — API at http://127.0.0.1:8000
make dashboard-install   # first time only
make dashboard-dev       # terminal 2 — UI at http://localhost:3000
```

Open [http://localhost:3000](http://localhost:3000) to browse experiments, view equity curves, inspect trades, and compare runs.

The dashboard is read-only — no trading actions, no broker execution, no order placement.

## Experiments

Every backtest and optimization run creates a new folder under `research/experiments/`:

```
research/experiments/EXP0001/
├── config.yaml      Run configuration snapshot
├── summary.json     Performance metrics
├── trades.csv       Closed trade log
├── equity.csv       Balance over time
├── equity.png       Equity curve chart
└── notes.md         Research notes template
```

Experiment IDs auto-increment (`EXP0001`, `EXP0002`, …). Previous experiments are never overwritten.

## Configuration

Edit `configs/default.yaml` to change:

- Data paths
- Backtest capital and risk settings
- EMA/RSI strategy filters
- Optimization grid parameters

## Coding Conventions

- **Python 3.13** with full type hints
- **pandas**, **numpy**, **matplotlib** only (no TA-Lib, no web framework)
- No global state, no singletons
- One responsibility per module
- Core stays pure; I/O stays in infrastructure
- Conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`

## Summary Metrics

`summary.json` includes:

| Field | Description |
|-------|-------------|
| initial_balance | Starting capital |
| final_balance | Ending capital |
| total_return_pct | Percent return |
| win_rate | Winning trades / total |
| profit_factor | Gross profit / gross loss |
| average_win / average_loss | Mean PnL by outcome |
| largest_win / largest_loss | Extremes |
| average_trade | Mean PnL per trade |
| max_drawdown_pct | Peak-to-trough decline |
| sharpe_ratio | Placeholder (null) |
| sortino_ratio | Placeholder (null) |
| expectancy | Expected value per trade |
| consecutive_wins / consecutive_losses | Longest streaks |
| trades_per_day | Activity rate |

## License

Internal research project — add license as needed.
