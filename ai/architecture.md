# Architecture

## Layered Design

```mermaid
flowchart TB
    subgraph Apps
        A1[convert]
        A2[validate]
        A3[backtest]
        A4[optimize]
        A5[plot]
    end

    subgraph Infrastructure
        I1[MT5 CSV Converter]
        I2[Candle CSV Loader/Writer]
        I3[Report Generator]
        I4[Experiment Folder Generator]
        I5[Equity Plotter]
    end

    subgraph Core
        C1[Data Validator]
        C2[Indicators]
        C3[Strategy]
        C4[Risk]
        C5[Backtest Engine]
        C6[Analytics]
        C7[Optimizer]
        C8[Journal]
    end

    A1 --> I1 --> I2
    A2 --> I2 --> C1
    A3 --> I2 --> C5
    A3 --> C3
    A3 --> C6 --> I3 --> I4
    A4 --> C7 --> C5
    A5 --> I5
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
| `core/journal` | `ExperimentId`, `next_experiment_id()` | Pure ID logic |

### Strategy Protocol

Every strategy must implement:

```python
@property
def indicator_columns(self) -> tuple[str, ...]: ...

def prepare(self, df: pd.DataFrame) -> pd.DataFrame: ...

def generate(self, row: pd.Series) -> TradeSignal: ...
```

`prepare()` enriches candles with indicators. `generate()` evaluates a single bar and returns a signal. The backtest engine never inspects strategy internals beyond this contract.

### Backtest Flow

1. Strategy prepares indicators on the full candle series
2. Engine iterates bar-by-bar (no look-ahead on signals)
3. Open positions are checked for stop-loss / take-profit hits using bar high/low
4. New signals open positions sized by ATR-based stops and fixed fractional risk
5. Cooldown and daily loss limits gate further entries
6. Closed trades and equity snapshots accumulate in `BacktestResult`

## Infrastructure Layer

Infrastructure adapts external systems to core types.

| Adapter | Responsibility |
|---------|----------------|
| `MT5CsvConverter` | Tab-separated MT5 export → standard candle schema |
| `CandleCsvLoader` / `CandleCsvWriter` | Filesystem candle persistence |
| `ReportGenerator` | Writes trades.csv, equity.csv, summary.json |
| `ExperimentFolderGenerator` | Creates `research/experiments/EXPxxxx/` with config and notes |
| `EquityCurvePlotter` | Matplotlib equity chart |

## Apps Layer

Apps are thin orchestrators:

1. Load YAML config
2. Load and validate data via infrastructure
3. Construct strategy and engine from config
4. Run core logic
5. Persist artifacts to experiment folder

No business rules belong in apps.

## Experiment Artifact Contract

Each experiment folder is an immutable research record:

```
EXP0001/
├── config.yaml       Full run configuration + timestamp
├── summary.json      Standardized performance metrics
├── trades.csv        One row per closed trade
├── equity.csv        Balance after each closed trade
├── equity.png        Visual equity curve
└── notes.md          Human-readable research log
```

Optimization runs additionally produce `optimization.csv` with the full grid results. The best configuration's trades and summary are copied into the standard artifact set.

## Dependency Rules

```
apps → infrastructure → core
apps → core (for orchestration types only)
infrastructure → core
core → (pandas, numpy only — no I/O, no plotting)
```

Violations to avoid:

- Importing `pathlib` or `open()` inside `core/`
- Importing `matplotlib` inside `core/`
- Putting strategy rules inside apps or infrastructure

## Extension Points

| Future capability | Extension approach |
|-------------------|-------------------|
| New data source | Add `infrastructure/datasource/<source>/` |
| New strategy | Implement `Strategy` in `core/strategy/` |
| Walk-forward | New app + core module for window splitting |
| Paper trading | New infrastructure broker adapter + execution app |
| AI agents | Read/write experiment folders via defined contracts in `ai/` |

## Testing Strategy

- **Unit tests** on core: validators, indicators, position sizing, experiment ID logic
- **Integration tests** (future): full backtest on fixture candles
- **No I/O in core tests** — construct DataFrames in memory
