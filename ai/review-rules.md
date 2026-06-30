# AI Review Rules

These rules guide Cursor and Codex when reviewing trading experiments, strategy backtests, validation outputs, and related research artifacts.

## Core Review Rules

- Never recommend live trading from a single backtest.
- Never invent missing metrics.
- Always separate facts from recommendations.
- Always check overfitting risk.
- Always check validation availability.
- Always check drawdown and consecutive losses.
- Always check trade count.
- Always check whether results are in-sample, out-of-sample, walk-forward, or paper trading.
- Do not modify strategy code unless explicitly asked.
- Do not connect to a broker.
- Do not place real orders.
- Do not suggest increasing risk to improve returns.
- Prefer risk reduction over return chasing.

## Required Warnings

- Warn if Profit Factor is below 1.2.
- Warn if Max Drawdown is worse than -15%.
- Warn if total trades are below 50.
- Warn if validation files are missing.

## Review Conduct

- Treat backtest results as evidence, not proof.
- Identify the files and metrics actually reviewed.
- Mark any missing data as missing instead of estimating it.
- State uncertainty clearly when inputs are incomplete.
- Keep recommendations focused on validation, robustness, risk control, and experiment quality.
- Do not imply production readiness unless the experiment has sufficient validation and paper trading evidence.
