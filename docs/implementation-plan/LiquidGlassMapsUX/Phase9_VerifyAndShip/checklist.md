# Phase 9 checklist

Pitfalls: CP-009, CP-046, CP-095, CP-102, CP-110, CP-111, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P9.1 · Sonnet** (after P8.10): List which main checks in `validation.md` already passed on the same code, and which are left.
- [ ] **P9.2 · Sonnet** (after P9.1): Run the ones that are left, once. Report failures; do not edit product code to make them pass.
- [ ] **P9.3 · Opus** (after P9.1): List with a script every acceptance manifest that pins a changed file, as journey changed or bytes only.
- [ ] **P9.4 · Sonnet** (after P9.2, P9.3): Mark the receipts whose journey changed as out of date, not passed. Do not rerun their procedures unless the user asks.
- [ ] **P9.5 · Sonnet** (after P9.3): Rebind the bytes-only receipts with `rebind_ledger.py`. Run its `--check` first and keep both outputs.
- [ ] **P9.6 · Opus** (after P9.4, P9.5): Check the receipts and record the new ledger count with its reason. It will drop by the receipts marked out of date.
- [ ] **P9.7 · Sonnet** (after P9.6): Ship and check staging with the skills. Measure after the deploy and print the
      before-and-after table.
- [ ] **P9.8 · Sonnet** (after P9.7): Record physical-device gaps as open, update the deployment record, and run
      `archive-and-cleanup` when idle.
- [ ] **P9.9 · Opus** (after P9.8): Final review against plan §5, `PROGRESS.md`, lessons to COMMON-PITFALLS, and a
      summary with screenshots for the user.
