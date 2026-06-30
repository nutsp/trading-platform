# Review Experiment Workflow

Use this workflow when Cursor or Codex reviews a trading experiment, backtest run, validation result, or paper trading candidate.

## Step 1: Identify Experiment Folder

- Locate the experiment folder or report path requested by the user.
- Record the absolute or project-relative path.
- Identify the strategy name, market, symbol universe, timeframe, and date range when available.

## Step 2: Read Summary Files

- Read summary files first, such as `summary.md`, `metrics.json`, `report.json`, `README.md`, or equivalent outputs.
- Extract only metrics that are present in the files.
- Do not invent missing metrics.
- Note whether the result is in-sample, out-of-sample, walk-forward, or paper trading.

## Step 3: Read Trades and Equity

- Read trades files when available.
- Read equity curve files when available.
- Check total trades, trade distribution, large winners, large losers, and consecutive losses.
- Check Max Drawdown and whether the equity curve shows unstable behavior.
- Warn if total trades are below 50.
- Warn if Max Drawdown is worse than -15%.

## Step 4: Check Validation Files

- Look for out-of-sample, walk-forward, sensitivity, cross-market, and paper trading validation files.
- Record which validation files exist.
- Warn if validation files are missing.
- Never recommend live trading from a single backtest.

## Step 5: Apply Review Rules

- Apply the rules in `ai/review-rules.md`.
- Warn if Profit Factor is below 1.2.
- Check overfitting risk.
- Check validation availability.
- Check drawdown and consecutive losses.
- Check trade count.
- Separate facts from recommendations.
- Do not modify strategy code unless explicitly asked.
- Do not connect to a broker.
- Do not place real orders.
- Do not suggest increasing risk to improve returns.
- Prefer risk reduction over return chasing.

## Step 6: Produce Verdict

Use one of these verdicts:

- `REJECT`: The experiment has serious flaws, missing critical data, poor risk profile, weak metrics, likely overfitting, or insufficient evidence for further action.
- `NEEDS_MORE_VALIDATION`: The experiment is promising or inconclusive but requires more validation before paper trading.
- `APPROVE_FOR_PAPER`: The experiment has sufficient validation quality, acceptable risk, adequate trade count, and clear monitoring criteria for paper trading only.

Do not use `APPROVE_FOR_PAPER` as approval for live trading.

## Step 7: Recommend Next Actions

- Recommend validation and risk-reduction actions first.
- Suggest out-of-sample, walk-forward, sensitivity, or cross-market tests when missing.
- Suggest paper trading only when validation quality supports it.
- Do not recommend increasing risk to improve returns.
- Keep recommendations tied to reviewed evidence.

## Output Template

```markdown
# Experiment Review

## Verdict

REJECT | NEEDS_MORE_VALIDATION | APPROVE_FOR_PAPER

## Files Reviewed

- 

## Key Metrics

- Profit Factor:
- Max Drawdown:
- Total Trades:
- Consecutive Losses:
- Result Type:
- Validation Available:

## Strengths

- 

## Weaknesses

- 

## Overfitting Risks

- 

## Risk Management Issues

- 

## Validation Status

- 

## Recommended Next Actions

- 
```
