# AI Teams

Future multi-agent research teams and their responsibilities.

## Quant Research Team

| Role | Responsibility |
|------|----------------|
| **Data Agent** | Validates datasets, runs convert/validate pipelines |
| **Strategy Agent** | Implements and tests new `Strategy` implementations |
| **Optimization Agent** | Designs parameter grids, runs optimize, ranks results |
| **Analyst Agent** | Interprets summary.json, writes notes.md, suggests next experiments |

## Platform Team

| Role | Responsibility |
|------|----------------|
| **Architecture Agent** | Enforces layer boundaries, reviews core/infrastructure separation |
| **Test Agent** | Maintains unit tests, proposes integration test coverage |
| **Docs Agent** | Keeps ai/ documentation aligned with code changes |

## Coordination

- All agents share experiment artifacts as the source of truth.
- No agent writes directly to another agent's owned module without architecture review.
- Promotion to `research/best/` requires Analyst Agent recommendation and human approval.
