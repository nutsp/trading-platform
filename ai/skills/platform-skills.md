# AI Skills

Reusable capabilities for AI agents on this platform.

## run-backtest

Execute a backtest with the current or overridden config.

```bash
make backtest
```

**Inputs:** `configs/default.yaml`, `data/processed/candles.csv`  
**Outputs:** New folder in `research/experiments/EXPxxxx/`

## run-optimization

Execute parameter grid search and save best configuration.

```bash
make optimize
```

**Inputs:** Optimization grid in `configs/default.yaml`  
**Outputs:** Experiment folder with `optimization.csv` plus best-run artifacts

## validate-data

Check processed candle schema and integrity.

```bash
make validate
```

## analyze-experiment

Read an experiment folder and summarize key metrics.

**Steps:**
1. Load `research/experiments/EXPxxxx/summary.json`
2. Load `config.yaml` for parameter context
3. Compare profit_factor, max_drawdown_pct, expectancy against prior runs
4. Write findings to `notes.md`

## propose-parameters

Given an experiment ID, suggest next parameter grid based on:

- Profit factor vs drawdown tradeoff
- Trades per day (too few = over-filtered, too many = noise)
- Consecutive loss streaks

Always document the hypothesis before running.
