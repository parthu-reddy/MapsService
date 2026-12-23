# Phase 4 checklist

Pitfalls to read first: CP-099, CP-102, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P4.1 · Opus** (after P2.7, P3.7): In an ordinary public window, find out whether a running and a queued job survive the switch to private. Fix the job graph and
      the closing rule from the answer.
      Done 23 December, run 51232475305: running jobs survive, a job that starts later is refused for billing. Graph and rule: [plan.md](plan.md#result-and-decision).
- [ ] **P4.2 · Sonnet** (after P4.1): Join checks, builds and pins in the publish workflow with the exact-commit gate. Rewrite `tests/deploy/test_publish_gate.py` for the
      new rule and delete the API lookup.
- [ ] **P4.3 · Sonnet** (after P4.2): Move cleanup and the scan behind `pins`, with the scan limited to the images just built and a weekly full scan. Update
      `scripts/security/ci_scan.py` and its tests.
- [ ] **P4.4 · Sonnet** (after P4.2): Make `scripts/deploy/ship.py` dispatch one run, watch its jobs, cancel on the first failure and go on when `pins` succeeds. Keep every
      deadline and the tolerance for failed polls.
- [ ] **P4.5 · Sonnet** (after P4.3, P4.4): Close the window in `scripts/deploy/ship_public.py` by the P4.1 rule. Update the `ship-to-staging` skill. Add the phase 4 checks and
      planted defects.
- [ ] **P4.6 · Opus** (after P4.5): Review, follow one real ship end to end, confirm the repository is private and that the scan produced a report. Commit and record lessons.
