# AI Review Checklist

Use this checklist when reviewing trading experiments, strategy backtests, validation reports, and paper trading readiness.

## Experiment Files Reviewed

- [ ] Experiment folder identified.
- [ ] Summary files reviewed.
- [ ] Configuration files reviewed.
- [ ] Trades file reviewed.
- [ ] Equity curve file reviewed.
- [ ] Validation files reviewed or confirmed missing.
- [ ] Paper trading files reviewed or confirmed missing.

## Metric Quality

- [ ] Profit Factor is present.
- [ ] Profit Factor is at least 1.2.
- [ ] Total return is present.
- [ ] Sharpe, Sortino, or comparable risk-adjusted metric is present.
- [ ] Win rate is present.
- [ ] Average win and average loss are present.
- [ ] Total trades are present.
- [ ] Metrics are not invented or inferred without source data.

## Risk Quality

- [ ] Max Drawdown is present.
- [ ] Max Drawdown is not worse than -15%.
- [ ] Consecutive losses are present.
- [ ] Position sizing assumptions are clear.
- [ ] Risk per trade is clear.
- [ ] Exposure limits are clear.
- [ ] Leverage assumptions are clear or not used.

## Overfitting Risk

- [ ] Strategy parameters are documented.
- [ ] Number of optimized parameters is reasonable.
- [ ] Parameter search space is documented.
- [ ] Results are not based only on cherry-picked periods.
- [ ] Performance is not dependent on a very small number of trades.
- [ ] Similar performance appears across multiple market regimes.
- [ ] There is evidence against data leakage.

## Backtest Validity

- [ ] Result type is identified as in-sample, out-of-sample, walk-forward, or paper trading.
- [ ] Date range is clear.
- [ ] Symbol or market universe is clear.
- [ ] Transaction costs are included or explicitly missing.
- [ ] Slippage is included or explicitly missing.
- [ ] Data source is documented.
- [ ] Survivorship bias is considered where relevant.
- [ ] Lookahead bias is considered.

## Strategy Stability

- [ ] Equity curve is reviewed.
- [ ] Drawdowns are not concentrated in one unstable period.
- [ ] Returns are not dominated by one or two trades.
- [ ] Trade frequency is plausible for the strategy.
- [ ] Performance is consistent across time segments.
- [ ] Strategy behavior matches the stated thesis.

## Validation Status

- [ ] Out-of-sample validation is present.
- [ ] Walk-forward validation is present or explicitly missing.
- [ ] Cross-market validation is present or explicitly missing.
- [ ] Sensitivity testing is present or explicitly missing.
- [ ] Validation results support or weaken the original backtest.
- [ ] Missing validation files are called out.

## Paper Trading Readiness

- [ ] Live trading is not recommended from a single backtest.
- [ ] Paper trading is only considered after sufficient validation.
- [ ] Paper trading objectives are clear.
- [ ] Paper trading risk limits are defined.
- [ ] Monitoring metrics are defined.
- [ ] Stop criteria are defined.

## Code Review Concerns

- [ ] Strategy code was not modified unless explicitly requested.
- [ ] Broker connection code was not executed.
- [ ] No real orders were placed.
- [ ] Backtest logic is readable.
- [ ] Metric calculation logic is traceable.
- [ ] Data loading logic is traceable.
- [ ] Potential lookahead or leakage points are identified.
- [ ] Tests or validation scripts are present where expected.

## Final Verdict

- [ ] Facts are separated from recommendations.
- [ ] Major risks are clearly stated.
- [ ] Missing metrics are listed as missing.
- [ ] Verdict is one of REJECT, NEEDS_MORE_VALIDATION, or APPROVE_FOR_PAPER.
- [ ] Recommended next actions prioritize risk reduction and validation.
