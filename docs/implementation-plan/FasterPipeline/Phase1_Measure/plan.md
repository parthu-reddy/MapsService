# Phase 1: measure every ship the same way

**Goal.** One command shows, for any ship, how long each stage took and what it waited for. Later phases are judged by it.

## What is missing today

- `scripts/deploy/ship.py` prints stage times to the terminal and keeps no receipt. The figures in the README had to be rebuilt from session logs.
- The deploy receipt has a start time and stage names but no stage durations. The web build and the public checks are not timed at all, which
  leaves 80 to 145 s of each deploy unexplained.

## Design

1. **`scripts/deploy/pipeline_report.py`** joins GitHub run and job times, ship receipts, deploy receipts and git history. For each ship it gives:
   the oldest served commit, each attempt, refused runs, failed runs with the stage, each stage's seconds, and commit-to-live time.
   `--json` for checks, a table for people. It only reads. GitHub responses are fetched in parallel and cached by run ID once complete.
2. **Ship receipt.** `ship.py` writes `evidence/deploy/oracle-staging/ship/<UTC>-ship.json` on success and on failure: commit, stages with
   seconds, run IDs, error kind.
3. **Deploy receipt.** Every stage in `run_deploy` records `elapsed_ms`, with the web build, public checks and map checks as named parts.
4. **Receipts at risk.** `receipts.json` lists the evidence manifests that pin a file this plan changes. Measured on 22 December: 7 pin the foundation
   workflow and 7 `scripts/dev/ci.py` (none a current ledger row), 12 pin `deploy/compose.production.json` (11 current) and 4
   `tests/performance/p14-load.test.mjs` (all current). The first draft's 155, 156, 47 and 14 could not be reproduced.

**Risk.** Low. Nothing on the server changes.
