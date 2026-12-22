# Phase 6 checklist

Pitfalls to read first: CP-066, CP-099, CP-102, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P6.1 · Sonnet** (after P1.5): Write `scripts/deploy/preflight.py` and `tests/deploy/test_preflight.py`, and call it first in `scripts/deploy/ship.py`. Always remove the
      temporary worktree, also after an interruption.
- [ ] **P6.2 · Sonnet** (after P3.7, P5.7, P6.1): Add `ship.py --plan` and end early when nothing served changed, using the phase 3 and phase 5 fingerprints and no separate path list.
- [ ] **P6.3 · Sonnet** (after P6.2): Add `ship.py --status` and the refusal while a staging measurement is running. Look for an existing lock in `scripts/performance` first.
- [x] **P6.4 · Opus** (after P1.3): Design how `scripts/testing/mutate.py` runs defects in separate copies: what is copied, which tools are linked, how many at once, and which
      specs must stay alone.
- [x] **P6.5 · Sonnet** (after P6.4): Build it and delete the in-place path with its journal. Update `tests/foundation/test_mutate.py`. Every existing spec must give the same
      verdicts as before.
      Reviewed 22 December. Every spec was run with the new runner. Three old catches were false: two rested on the title of a passing Node test and one on a planted file that
      did not parse (CP-132). All three are caught properly now. Not run: six `p14_phase1` defects that need `target.json`; they are left to P6.7.
- [ ] **P6.6 · Sonnet** (after P6.3, P6.5): Add the phase 6 checks and planted defects. Update the `run-affected-tests` skill and `docs/testing/AUTOMATION.md`.
- [ ] **P6.7 · Opus** (after P6.6): Review, compare verdicts of all specs, commit and record lessons.
