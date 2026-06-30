# Architecture

## Layered Design

```mermaid
flowchart TB
    subgraph Apps
        A1[convert]
        A2[validate]
        A3[backtest]
        A4[optimize]
        A5[papertrade]
        A6[api]
    end

    subgraph Agents
        AG[agents/ — future AI agents]
    end

    subgraph Infrastructure
        I1[MT5 CSV Converter]
        I2[Candle CSV Loader/Writer]
        I3[Report Generator]
        I4[Experiment Storage]
        I5[Experiment Reader]
        I6[Config Loader]
        I7[Market Data / Broker Adapters]
    end

    subgraph Core
        C1[Data Validator]
        C2[Indicators]
        C3[Strategy Protocol]
        C4[Risk]
        C5[Backtest Engine]
        C6[Analytics]
        C7[Optimizer]
        C8[Validation]
        C9[Ports / Interfaces]
    end

    A1 --> I1 --> I2
    A2 --> I2 --> C1
    A3 --> I2 --> C5
    A3 --> C3
    A3 --> C6 --> I3 --> I4
    A4 --> C7 --> C5
    A6 --> I5 --> C9
    AG -.-> I4
    AG -.-> I5
```

## Directory Layout

```
apps/           Entry points only — load config, wire deps, call services
core/           Pure business logic — no I/O, no framework imports
infrastructure/ Filesystem, brokers, config, visualization adapters
agents/         AI agent integration (placeholder)
research/       Immutable experiment artifacts (EXP0001, EXP0002, …)
configs/        Split YAML configuration (data, backtest, risk, strategy, …)
tests/          unit/, integration/, regression/
ai/             Documentation for AI coding assistants
dashboard/      Next.js experiment dashboard (reads API)
```

## Core Domain

The core layer owns all business rules. It operates on in-memory structures (primarily `pandas.DataFrame` and dataclasses) and has zero knowledge of where data came from or where results are stored.

### Modules

| Module | Types / Contracts | Notes |
|--------|-------------------|-------|
| `core/common` | `CandleColumns` | Shared column constants |
| `core/data` | `validate_candles()` | Raises on invalid OHLC data |
| `core/indicators` | `add_ema`, `add_rsi`, `add_atr` | Pure transforms on DataFrames |
| `core/signal` | `Signal`, `TradeSignal` | Domain signal vocabulary |
| `core/strategy` | `Strategy` protocol, `EMARSIStrategy` | Strategy plug-in point |
| `core/risk` | `calculate_position_size()` | Fixed fractional sizing |
| `core/backtest` | `BacktestEngine`, `Position`, `BacktestResult` | Event loop over candles |
| `core/analytics` | `PerformanceSummary`, `build_summary()` | Metrics from backtest output |
| `core/optimizer` | `OptimizationRunner` | Grid search without I/O |
| `core/validation` | Walk-forward, OOS, Monte Carlo | Strategy robustness tests |
| `core/journal` | `ExperimentId`, `ExperimentArtifacts` | Pure domain types only |
| `core/experiment` | `ExperimentService`, models | Dashboard service (no I/O) |
| `core/ports` | `ExperimentRepository`, `ReportWriter`, … | Abstract interfaces |

### Core Import Rules

Core must **never** import:

- `pathlib`, `os`, `shutil`, `requests`, `yaml`
- `FastAPI`, `matplotlib`
- Filesystem APIs or broker SDKs

Core may import: `pandas`, `numpy`, `pydantic`, standard library pure modules.

### Strategy Protocol

Every strategy must implement:

```python
@property
def indicator_columns(self) -> tuple[str, ...]: ...

def prepare(self, df: pd.DataFrame) -> pd.DataFrame: ...

def generate(self, row: pd.Series) -> TradeSignal: ...
```

New strategies are added under `core/strategy/` without modifying the backtest engine.

## Infrastructure Layer

Infrastructure adapts external systems to core types.

| Adapter | Responsibility |
|---------|----------------|
| `MT5CsvConverter` | Tab-separated MT5 export → standard candle schema |
| `CandleCsvLoader` / `CandleCsvWriter` | Filesystem candle persistence |
| `ReportGenerator` | Writes trades.csv, equity.csv, summary.json |
| `ExperimentFolderGenerator` | Creates immutable `research/experiments/EXPxxxx/` |
| `ExperimentReader` | Reads experiment artifacts for dashboard API |
| `ConfigLoader` | Merges split YAML configs from `configs/` |
| `EquityCurvePlotter` | Matplotlib equity chart |
| `MarketDataProvider` | Read-only live/historical market data |
| `ReadOnlyBrokerClient` | Read-only broker connection |

## Apps Layer

Apps are thin orchestrators:

1. Configure logging via `apps._bootstrap.setup_app_logging()`
2. Load merged config via `ConfigLoader`
3. Load and validate data via infrastructure
4. Construct strategy and engine from config (dependency injection)
5. Run core logic
6. Persist artifacts to experiment folder

No business rules belong in apps.

## Configuration

Split configuration files in `configs/`:

| File | Contents |
|------|----------|
| `data.yaml` | Raw/processed dataset paths |
| `backtest.yaml` | Initial balance |
| `risk.yaml` | Position sizing, cooldown, daily loss limits |
| `strategy.yaml` | Strategy parameters |
| `optimizer.yaml` | Grid search ranges |
| `validation.yaml` | Walk-forward, OOS, Monte Carlo settings |

Apps load via `ConfigLoader(ROOT / "configs").load()` which merges sections into the structure apps expect.

Domain-specific configs (papertrade, marketdata, broker) remain in subdirectories.

## Experiment Artifact Contract

Each experiment folder is an immutable research record:

```
EXP0001/
├── config.yaml       Full run configuration + timestamp
├── dataset.json      Source dataset metadata
├── summary.json      Standardized performance metrics
├── trades.csv        One row per closed trade
├── equity.csv        Balance after each closed trade
├── equity.png        Visual equity curve
└── notes.md          Human-readable research log
```

Runs never overwrite previous experiments — each creates the next `EXPxxxx` folder.

## Dependency Rules

```
apps → infrastructure → core
apps → core (orchestration types only)
infrastructure → core
core → (pandas, numpy, pydantic — no I/O, no plotting)
agents → infrastructure, core (future)
```

## Extension Points

| Future capability | Extension approach |
|-------------------|-------------------|
| New data source | Add `infrastructure/datasource/<source>/` |
| New strategy | Implement `Strategy` in `core/strategy/` |
| New broker | Implement `ReadOnlyBrokerClient` in `infrastructure/broker/` |
| AI agents | Add agent under `agents/`, read/write via `ExperimentRepository` |
| New app command | Add `apps/<command>/main.py`, wire in Makefile |

## Testing Strategy

- **`tests/unit/`** — core validators, indicators, position sizing, experiment ID logic
- **`tests/integration/`** — paper trading, portfolio, API, market data
- **`tests/regression/`** — backtest summary must match golden `EXP0001` results

No I/O in core unit tests — construct DataFrames in memory.

## Logging

Apps configure logging at startup. Core never prints. Use `logging` module with levels INFO, WARNING, ERROR, DEBUG.
