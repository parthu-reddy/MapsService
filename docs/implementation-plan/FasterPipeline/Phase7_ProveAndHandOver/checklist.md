# Phase 7 checklist

Pitfalls to read first: CP-099, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P7.1 · Sonnet** (after P4.6, P5.7, P6.7): Add `config/deploy/pipeline-budgets.json` and the over-budget line in `scripts/deploy/ship.py`, with unit tests and one planted defect.
- [ ] **P7.2 · Sonnet** (after P7.1): Read the receipts of the next two ordinary ships, made for real work, and generate the before and after table. No ship is made only to measure.
- [ ] **P7.3 · Sonnet** (after P7.1): Update the ship, deploy and diagnose skills and `docs/testing/AUTOMATION.md` to match the code. Run only the commands whose text changed, in their read-only form.
- [ ] **P7.4 · Opus** (after P7.2, P7.3): Check the key figures against the raw receipts, state missed targets, write the pitfalls and lessons, and close the plan.
