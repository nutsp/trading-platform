# Research Workflows

## Standard Backtest Workflow

```mermaid
flowchart LR
    A[Place MT5 CSV in data/raw/] --> B[make convert]
    B --> C[make validate]
    C --> D[Edit configs/default.yaml]
    D --> E[make backtest]
    E --> F[Review research/experiments/EXPxxxx/]
    F --> G[Update notes.md]
```

## Optimization Workflow

```mermaid
flowchart LR
    A[Validated candles] --> B[Configure optimize grid in default.yaml]
    B --> C[make optimize]
    C --> D[Review optimization.csv]
    D --> E[Inspect best config artifacts]
    E --> F{Promising?}
    F -->|Yes| G[Copy to research/best/ manually]
    F -->|No| H[Adjust grid and re-run]
```

## Experiment Comparison Workflow

1. List experiments: `ls research/experiments/`
2. For each candidate, open `summary.json`
3. Rank by profit factor, then max drawdown, then total return
4. Open `trades.csv` for the top candidates to inspect trade distribution
5. Record decision in the winning experiment's `notes.md`

## Data Refresh Workflow

1. Export new candles from MT5 to `data/raw/input.csv`
2. `make convert && make validate`
3. Re-run backtest with same config to compare against prior experiment
4. Note data date range change in `notes.md`

## Pre-Live Checklist (Future Sprints)

Not applicable in Sprint 1. When paper/live trading arrives:

- [ ] Walk-forward out-of-sample validation passed
- [ ] Best config promoted to `research/best/`
- [ ] Risk limits verified in config
- [ ] Human approval recorded in notes.md
