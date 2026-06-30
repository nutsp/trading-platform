# Optimization Experiment EXP0004

## Objective

Grid search over EMA/RSI strategy parameters to find the best risk-adjusted configuration.

## Grid

- min_atr: [0.03, 0.05, 0.08, 0.1]
- max_atr: [0.3, 0.5, 0.8]
- cooldown_bars: [3, 5, 10, 20]
- max_daily_loss_pct: [0.01, 0.02, 0.03]
- allowed_hours: hA (7-20), hB (8-17), hC (13-20)

## Results

- Configs tested: 432
- Best config: `min0.1_max0.3_cd3_dl0.02_hC`
- Profit factor: 1.18
- Max drawdown: -9.56%
- Total return: 8.59%

## Next Steps

- Run a single backtest with the best config for full trade-level analysis.
- Review top 10 configs in `top10.csv` for parameter sensitivity.
