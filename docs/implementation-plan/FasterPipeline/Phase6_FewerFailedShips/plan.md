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

## How planted defects run (P6.4, decided 22 December from the source)

There are 41 specs with 710 defects and 119 distinct commands; 549 defects run a Python suite.

1. **Copies.** Each worker gets one disposable git worktree of `HEAD`, brought to the exact state of the checkout: changed, deleted and untracked files that git does not
   ignore. Tests that ask git questions still work. Preparing one took 3 s. The checkout itself is never written to, so the journal, recovery and lock are deleted.
2. **Within a copy** defects run one after another. After each, the original bytes are written back and their hash checked. A copy whose restore fails is thrown away.
3. **Ignored tools** are linked, never copied, and only those a command needs: `.tools/go`, its build and module caches, and named `node_modules`. A spec entry lists
   anything else under `needs`. A missing one stops the run by name.
4. **Workers:** four, or half the processors when that is fewer. Entries that measure real time (`tests/performance` through `node --test`, and any marked `"alone": true`)
   run afterwards, one at a time, with nothing beside them.
5. **The named test first.** For a `unittest` command the runner first adds `-k <expect>`. If that run fails and shows `expect`, the verdict is `killed`, exactly what the whole
   suite would say, because the same test fails in it. Any other result, including no test matched, is not a verdict: the whole command then runs and decides.
   The report says which of the two decided.
6. **Baseline.** Every distinct command must still pass unmutated, in a copy, before a defect is planted. Baselines run side by side under the same limits.
7. **Interruption.** On Ctrl-C, SIGTERM or SIGHUP the running commands are stopped and the copies removed. After a kill nothing needs restoring; the next run removes copies whose
   owner process has gone, and only those under its own folder.

Workers are started from Python. A shell `&` makes children ignore SIGINT, which on 22 December made a passing deploy test fail.

**Risks.** The preflight becoming slow and ignored: it has a time budget, and stages move out rather than being weakened. A copy that lacks ignored tools a defect needs: those are
named explicitly in the spec, never copied silently.
