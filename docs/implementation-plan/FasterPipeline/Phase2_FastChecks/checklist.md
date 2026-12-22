# Phase 2 checklist

Pitfalls to read first: CP-066, CP-102, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P2.1 · Sonnet** (after P1.2): Make `scripts/dev/ci.py` record seconds per test for the Python and Node suites, by test ID or by file and line only. Save the full set of test IDs as `tests-before.json` here.
- [x] **P2.2 · Opus** (after P2.1): Fix the groups and shards from those times. Confirm by reading each suite which tools and files it needs, and which tests
      are sensitive to a busy machine.
- [ ] **P2.3 · Sonnet** (after P2.2): Split `tests/performance/p14-load.test.mjs` by procedure with a shared fixture module. Update the seven planted-defect
      specs, `tests/foundation/test_ci_diagnostics.py`, `tests/performance/test_p14_oracle.py` and `tests/performance/test_p14_t017_t018.py`, which name it.
- [ ] **P2.4 · Sonnet** (after P2.3): Add `--group` to `scripts/dev/ci.py`, with tests that every stage is in exactly one group and that no option runs all of them.
- [ ] **P2.5 · Sonnet** (after P2.4): Rewrite the foundation workflow as parallel jobs with the strict `verify` job, callable by another workflow. Only the `go`
      job uses the Go cache.
- [ ] **P2.6 · Sonnet** (after P2.5): Add the phase 2 checks and their planted defects. Run each group alone in a clean worktree.
- [ ] **P2.7 · Opus** (after P2.6): Review, run the hosted workflow twice, keep the hosted seconds per test and rebalance the shards from them, compare test IDs, rebind the current receipts, commit, write
      `mistakes_and_improvements.md`.
