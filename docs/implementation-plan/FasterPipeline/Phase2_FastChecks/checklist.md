# Phase 2 checklist

Pitfalls to read first: CP-066, CP-102, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P2.1 · Sonnet** (after P1.2): Make `scripts/dev/ci.py` record seconds per test for the Python and Node suites, by test ID or by file and line only. Save the full set of test IDs as `tests-before.json` here.
- [x] **P2.2 · Opus** (after P2.1): Fix the groups and shards from those times. Confirm by reading each suite which tools and files it needs, and which tests
      are sensitive to a busy machine.
- [x] **P2.3 · Sonnet** (after P2.2): Split `tests/performance/p14-load.test.mjs` by procedure with a shared fixture module. Update the seven planted-defect
      specs, `tests/foundation/test_ci_diagnostics.py`, `tests/performance/test_p14_oracle.py` and `tests/performance/test_p14_t017_t018.py`, which name it.
- [x] **P2.4 · Sonnet** (after P2.3): Add `--group` to `scripts/dev/ci.py`, with tests that every stage is in exactly one group and that no option runs all of them.
- [x] **P2.5 · Sonnet** (after P2.4): Rewrite the foundation workflow as parallel jobs with the strict `verify` job, callable by another workflow. Only the `go`
      job uses the Go cache.
- [x] **P2.6 · Sonnet** (after P2.5): Add the phase 2 checks and their planted defects. Run each group alone in a clean worktree.
      Every group passed alone in a clean copy (`scripts/testing/clean_group.py`). The relay admission step of `go` needs PostgreSQL, which this Mac lacks; the hosted runs of P2.7 cover it.
- [x] **P2.7 · Opus** (after P2.6): Review, run the hosted workflow twice, keep the hosted seconds per test and rebalance the shards from them, compare test IDs, rebind the current receipts, commit, write
      `mistakes_and_improvements.md`.
      Done so far: merged and pushed; suites rerun; P14-T005 and P14-T006 rebound, with P14-T021 and P14-T023, which read T005. P14-T004 and P14-T007 record failed runs,
      which the audit never accepts, so their bytes stay.
      Hosted runs on `59418b260`, 22 December (public 15:43:49 to 15:46:56 UTC): 51099544073 passed in 169 s with no new skips.
      Seven recorded tests of the old planted-defect runner were gone with its journal and lock (P6.5); `tests-before.json` now names what replaced each, and `same_tests` requires those to run. 51099535130 failed in 179 s on one
      deploy test, `test_a_failed_command_keeps_its_stderr_privately_and_logs_only_the_path`, which passed in the other run. Its check for `502` could match the random
      run ID (28 of 6,000 local tries); now fixed (CP-133). The shards took 90 to 101 s and need no rebalancing. The relay admission step passed in both runs.
      Second pair on `a991d9e64` (public 16:05:27 to 16:08:24 UTC): 51104465313 and 51104474535 passed in 157 s each. `pipeline_checks.py phase2` passes all five checks on them.
