# Phase 6 checklist

Pitfalls to read first: CP-066, CP-099, CP-102, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P6.1 · Sonnet** (after P1.5): Write `scripts/deploy/preflight.py` and `tests/deploy/test_preflight.py`, and call it first in `scripts/deploy/ship.py`. Always remove the
      temporary worktree, also after an interruption.
      Built 23 December. It adds about 80 s before a ship (three runs: 87.6, 78.9 and 79.1 s; load 3 to 4), so the 75 s target of `preflight_quick` is missed by about 4 s. The
      deploy tests take nearly all of it. In its first real ship it took 198 s, because browser suites ran on the same Mac (load 17 to 25). Tests that need Go skip there; the hosted `go` and `quick` jobs still run them.
- [x] **P6.2 · Sonnet** (after P3.7, P5.7, P6.1): Add `ship.py --plan` and end early when nothing served changed, using the phase 3 and phase 5 fingerprints and no separate path list.
      Finished 23 December, after the usage limit had stopped it with a failing fixture. A clean copy of the commit decides; a question without an answer never ends a ship.
      17 planted defects, all caught. The reviewer's fourth defect survived at first: no test had a pins commit among the waiting ones. The plan takes about 2 s against a fake
      server; the real server is not measured, because the copy needs this code on `main`. `test_ship_plan.py` takes 28 s alone, over its 20 s aim. The `foundation` tests now run
      four files at a time (32 s instead of 84 s), which the preflight needs for `preflight_quick`.
- [x] **P6.3 · Sonnet** (after P6.2): Add `ship.py --status` and the refusal while a staging measurement is running. Look for an existing lock in `scripts/performance` first.
      Built 23 December. One lock in the main checkout serves every worktree, and a deploy left behind by a stopped ship keeps it. The controllers' own `controller.lock` is read
      on this Mac; the server is asked for labelled containers. The review found that a build calibration was not seen: it takes no lock and its builders have the national builds'
      label, which is now asked for too. 17 planted defects and four of the reviewer's, all caught. The server question ran only against a fake `docker`. Browser measurements
      hold no lock and stay unseen.
- [x] **P6.4 · Opus** (after P1.3): Design how `scripts/testing/mutate.py` runs defects in separate copies: what is copied, which tools are linked, how many at once, and which
      specs must stay alone.
- [x] **P6.5 · Sonnet** (after P6.4): Build it and delete the in-place path with its journal. Update `tests/foundation/test_mutate.py`. Every existing spec must give the same
      verdicts as before.
      Reviewed 22 December. Every spec was run with the new runner. Three old catches were false: two rested on the title of a passing Node test and one on a planted file that
      did not parse (CP-132). All three are caught properly now. Not run: six `p14_phase1` defects that need `target.json`; they are left to P6.7.
- [x] **P6.6 · Sonnet** (after P6.3, P6.5): Add the phase 6 checks and planted defects. Update the `run-affected-tests` skill and `docs/testing/AUTOMATION.md`.
      Built 23 December: six checks, of which four run real preflights, a real plan and a real planted-defect run over scratch repositories in 34 s. 12 planted defects, all
      caught. One of the reviewer's four survived at first: nothing tested a file that stays changed after a planted-defect run.
- [x] **P6.7 · Opus** (after P6.6): Record the verdicts already compared and the missed `preflight_quick` target, commit and write the lessons. No further defect or timed runs.
      Closed 23 December with one missed target: median 107.5 s against 75 s. See `mistakes_and_improvements.md`.
