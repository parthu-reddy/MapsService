# Phase 1 checklist

Pitfalls to read first: CP-099, CP-102, CP-110, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P1.1 · Sonnet** (ready): Write `scripts/deploy/pipeline_report.py` and `tests/deploy/test_pipeline_report.py` with recorded GitHub
      responses: a clean ship, a refused run, a failed check, a retried run, and a deploy with no publish.
- [x] **P1.2 · Sonnet** (ready): Add the ship receipt to `scripts/deploy/ship.py` and `elapsed_ms` per stage to the deploy receipt in
      `scripts/deploy/stack.py`, including the web build and the public and map checks. A failed ship must also leave a receipt.
- [ ] **P1.3 · Sonnet** (ready): List every evidence manifest that pins a file this plan changes, and mark which are current ledger rows. Keep the
      list as `receipts.json` in this folder, written by a script mode of `pipeline_report.py`.
- [ ] **P1.4 · Sonnet** (after P1.1): Write `scripts/testing/pipeline_checks.py` with the phase 1 checks, its tests, and a planted-defect spec that
      each check must catch.
- [ ] **P1.5 · Opus** (after P1.2, P1.3, P1.4): Take the baseline from the next ordinary ship and keep it as `baseline.json` here. Explain the
      untimed deploy seconds, correct the README's targets if they are wrong, review and commit.
