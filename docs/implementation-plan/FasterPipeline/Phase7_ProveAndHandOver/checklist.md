# Phase 7 checklist

Pitfalls to read first: CP-099, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P7.1 · Sonnet** (after P4.6, P5.7, P6.7): Add `config/deploy/pipeline-budgets.json`, the over-budget line in `scripts/deploy/ship.py`, and the phase 7 checks with planted defects.
- [ ] **P7.2 · Sonnet** (after P7.1): Collect the receipts of five consecutive ordinary ships and generate the before and after table.
- [ ] **P7.3 · Sonnet** (after P7.1): Update the ship, deploy and diagnose skills and `docs/testing/AUTOMATION.md` to match the code, and run every command they name in its
      read-only form.
- [ ] **P7.4 · Opus** (after P7.2, P7.3): Recompute the key figures from the raw receipts, judge the targets, write the pitfalls and lessons, and close the plan.
