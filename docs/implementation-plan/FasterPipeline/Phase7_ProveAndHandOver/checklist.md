# Phase 7 checklist

Pitfalls to read first: CP-099, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P7.1 · Sonnet** (after P4.6, P5.7, P6.7): Add `config/deploy/pipeline-budgets.json` and the over-budget line in `scripts/deploy/ship.py`, with unit tests and one planted defect.
      Done on 23 December: warnings only, app-only judged by `pipeline_checks.deploy_kind`; defect planted (app-only budget on every deploy), seen failing, restored.
      The checks budget is judged on the `foundation` stage, so only `--skip-publish` ships have it; a publishing ship records no checks stage and dispatch to pins bounds it.
      Not tested: no real ship has printed a warning.
- [ ] **P7.2 · Sonnet** (after P7.1): Read the receipts of the next two ordinary ships, made for real work, and generate the before and after table. No ship is made only to measure.
      Open. The first ship to measure is the shared one of 23 December 2026: `ba347ff28`, started 20261223T132703Z, passed in 467 s. One more ordinary ship is needed.
- [x] **P7.3 · Sonnet** (after P7.1): Update the ship, deploy and diagnose skills and `docs/testing/AUTOMATION.md` to match the code. Run only the commands whose text changed, in their read-only form.
      Done on 23 December: the three skills and `AUTOMATION.md`. Run: `ship.py --status`, the receipt listing, and a syntax check of `staging_main_checks.mjs`.
      Not run: `ship.py --plan` and the main checks (both reach the server), and `stack.py deploy --expect-noop` (a real deploy, which the skill had called read-only).
- [ ] **P7.4 · Opus** (after P7.2, P7.3): Check the key figures against the raw receipts, state missed targets, write the pitfalls and lessons, and close the plan.
      Open. It waits for the two ships of P7.2; the shared UI ship is the first of them.
