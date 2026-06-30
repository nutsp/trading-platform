# AI Agent Rules

Rules for future AI agents operating on this platform.

## Hard Constraints

1. **Never modify `core/` to add I/O** — filesystem, network, and plotting belong in infrastructure.
2. **Never overwrite experiment folders** — always allocate the next `EXPxxxx` ID.
3. **Never bypass risk rules** — position sizing and daily loss limits are non-negotiable in backtests.
4. **Never commit secrets** — API keys and broker credentials stay in environment variables (future sprints).
5. **Never run live trading commands** until Sprint 5 is explicitly enabled.

## Research Workflow

1. Read the latest experiment's `summary.json` and `config.yaml`.
2. Propose parameter changes with a stated hypothesis in `notes.md`.
3. Run backtest or optimize via Makefile targets, not ad-hoc scripts.
4. Compare new `summary.json` against prior experiments before promoting to `research/best/`.

## Code Changes

- Match existing naming and module boundaries.
- Add type hints to all new functions and classes.
- Prefer extending the `Strategy` protocol over modifying the backtest engine.
- Write unit tests for any new core logic.

## Communication

- Use glossary terms consistently (see `ai/glossary.md`).
- Reference experiment IDs when discussing results.
- Document assumptions in experiment `notes.md`, not in code comments alone.
