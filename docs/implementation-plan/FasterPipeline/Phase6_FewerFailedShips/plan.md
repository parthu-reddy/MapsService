# Phase 6: fewer failed ships and less waiting before one

**Goal.** Cheap failures are caught in a minute on the Mac, needless ships do not start, and preparing a change takes less time.

## Evidence

- Of 13 real check failures with a named stage, 11 were in the repository guard, `foundation` or `deploy`. Hosted, those take about 1, 4 to 12 and 21 to 26 s.
- Several passed locally only because the working folder held ignored files (CP-110). A clean copy of the commit finds those. It cannot find Linux-only failures, such as the
  one on 22 December.
- Six of 24 publishes carried a served change more than 3 hours old. Five of those six had two or more served commits waiting.
- Planted-defect runs took about 4.6 hours of waiting in the recent session logs, partly because only one may run in a checkout.

## Design

1. **`scripts/deploy/preflight.py`** makes a clean temporary worktree of the exact commit and runs the guard, `foundation`, `deploy`, contracts and the plan's address scan side by
   side. It aims for a minute. `ship.py` runs it first and stops on a failure, before any run is dispatched or the repository opened. It adds to the hosted checks and
   replaces none.
2. **`ship.py --plan`** prints which images would be built, which services would restart and which served commits are waiting, and for how long. When nothing served
   changed, a ship says so and ends without deploying.
3. **One status.** `ship.py --status` shows the ship in progress and its stage from the ship receipt, so sessions stop writing their own wait loops (CP-099). It also refuses to
   start while a staging measurement holds the server. P6.3 first looks for an existing lock to reuse.
4. **Parallel planted defects.** `mutate.py` runs each defect in its own disposable copy, a few at a time within the machine's limits. The user's checkout is never edited, which
   removes the CP-113 fault at its root. Tests that measure time still run alone.

**Risks.** The preflight becoming slow and ignored: it has a time budget, and stages move out rather than being weakened. A copy that lacks ignored tools a defect needs: those are
named explicitly in the spec, never copied silently.
