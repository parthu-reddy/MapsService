# Who does what

**Sonnet does 29 of the 43 work packages. Opus does 14.** Opus also briefs and reviews all of Sonnet's.

Sonnet gets the bounded building work with tests that say when it is right. Opus keeps the work where a mistake would look like
success: what counts as "unchanged", when a pin may be written, which live services restart, and which acceptance receipts still stand.

| Phase | Sonnet | Opus |
| --- | --- | --- |
| 1 | P1.1, P1.2, P1.3, P1.4 | P1.5 |
| 2 | P2.1, P2.3, P2.4, P2.5, P2.6 | P2.2, P2.7 |
| 3 | P3.2, P3.3, P3.4, P3.6 | P3.1, P3.5, P3.7 |
| 4 | P4.2, P4.3, P4.4, P4.5 | P4.1, P4.6 |
| 5 | P5.2, P5.3, P5.4, P5.6 | P5.1, P5.5, P5.7 |
| 6 | P6.1, P6.2, P6.3, P6.5, P6.6 | P6.4, P6.7 |
| 7 | P7.1, P7.2, P7.3 | P7.4 |

## Testing: only the few main things

The user decided this on 23 December 2026: "test only few tests that are needed, I don't want to waste this much time". For this plan it replaces every wider
instruction elsewhere, AGENTS.md's full run at final acceptance included. Do not widen it without asking the user.

1. **While building:** the unit tests of the changed code, the build and the type check. Nothing else.
2. **Once per phase:** the few main checks named in that phase's `validation.md`, and nothing wider.
   Plan about 15 minutes for them. If they need more, stop and tell the user why, and offer a smaller scope.
3. **A failure:** fix it and rerun that test only. A pass stays valid until the code or the test it used changes.
4. **Planted defects:** one for each new check, and one by the reviewer only for private data, access rules or what gets deployed. No run of every defect, no repeated timed runs.
5. **Not done:** five-browser matrices, full suites, reruns of finished phases, reruns of acceptance procedures. List what was not tested in the checklist as **not tested**,
   never as passed. An older browser test that a change breaks and no main check covers is listed as out of date.
6. **Never cut:** the automatic checks in CI and in the ship, the secret scan before a push, and the unit tests for private data and access rules.
7. **One heavy run at a time on this Mac,** with no parallel session beside it.

## How a package runs

The working rules, the brief template and the review steps are the ones in
[LiquidGlassMapsUX/EXECUTION.md](../LiquidGlassMapsUX/EXECUTION.md#how-a-package-runs). In short: Opus reads the current source and writes the
brief; one Sonnet subagent (`model: "sonnet"`) builds, tests and leaves its changes uncommitted; Opus reviews the diff, reruns only the tests it
doubts and commits; the testing rule above says when it plants a defect. After two misses Opus finishes the package.

## Rules for this plan

- **One owner per file.** `scripts/deploy/stack.py`, `scripts/deploy/ship.py` and the publish workflow are each edited by one package at a time.
- **No push while a ship is in flight** (CP-111), and no planted-defect run beside a CI run in one checkout (CP-113).
- **Before every public window:** run the secret scan and `python3 scripts/deploy/validate_plan.py`, then tell the user when it was public.
- **The Food Delivery server is never used.**

## Sonnet stops and hands to Opus when a package would

- drop, skip, shorten or loosen any test, scan or post-deploy check;
- write a pin for an image whose job did not succeed in this run or whose inputs were not proven unchanged;
- restart the database, or change how secrets or certificates are handled, beyond its brief;
- change a file that acceptance receipts pin and that P1.3 did not list.

## Order

P1.1 to P1.4 first. Then phases 2, 3 and 5 can overlap, one package at a time in each. Phase 4 joins 2 and 3. Phase 6's preflight (P6.1) can
start straight after phase 1 and pays back at once. `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.
