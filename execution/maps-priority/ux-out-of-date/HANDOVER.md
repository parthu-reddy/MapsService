# Handover: checks that went out of date with the rebuilt page

State on 24 December 2026, 07:02 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**451 of 507 passed, 56 open** (407 passed when the night began). Nothing of this is pushed or shipped.

## How to carry on

1. Work in the worktree `.claude/worktrees/ux-phase-8-9-finish`, branch `claude/rerun-84-checks`. The evidence is there and Git
   ignores most of it; only the receipts (`evidence/*/*/rebuilt-page/`) are committed.
2. Read CP-150 to CP-156 in [COMMON-PITFALLS.md](../../../docs/development/COMMON-PITFALLS.md). One suite at a time while another
   session's stack is up. Change nothing a suite hashes while it runs (`apps/web/src`, `tests/e2e`, its own script).
3. Run suites: `execution/maps-priority/ux-out-of-date/run_suites.sh map-scale publication` (names are in the file).
4. Record: `python3 execution/maps-priority/ux-out-of-date/rerun.py SUITE=RUN --write`. For one failed test that passed when
   run alone add `--retry "SUITE=RUN:why the first run failed"`, which keeps the first failure in the receipt. Then
   `git add -f` the new `rebuilt-page` folders and commit named files.
5. A runner that exits 1 with only `unrelated resources missing` is fine: other sessions' containers changed.
   `inputs changed during run` is not, and the tool refuses it.

## Open: this branch

| Checks | What is left |
|---|---|
| P06-T022, P06-T023, P12-T001, P12-T005, P12-T027 | `map-scale` in the two phone browsers. The other browsers and tests passed (`evidence/P06/map-runs/20261223T233035.516233Z`). Record with that run as `map=` and the new one as `--retry`. The page is right: a phone shows the scale only after a zoom, and its centre is that of the free part of the map |
| P08-T031 | `publication`: 4 of 5 browsers passed at 06:34, iOS lost its connection on the last request. Its database step needs a quiet Mac (750 ms limit, about 300 ms when quiet) |
| P11-T017 | Not started. Read-only on the live site after the soak: one place is the same source object on the tile, in its detail and in category search |
| P06-T026 | Needs a mapping first: map links in five browsers, and another person who opens a link to a selected private area. The second half may be covered by P12-T004 in the signed-in branch |

## Open: other branches (their results are reports, not yet checked or recorded here)

- **`claude/signed-in-checks-e662c9`** (`4fd63aea9`), details in its `signed-in-results.json`.
  - Reported passed (11): P06-T018, P06-T020, P06-T030, P10-T025, P11-T011, P11-T025, P13-T013, P13-T015, XC-T001, XC-T014, XC-T022.
    Before recording: check each run's report, and rerun the root-address half of P13-T013 and XC-T014.
  - Left: P05-T004 (with P05-T011), P05-T024, P05-T029, P06-T013, P06-T027, P06-T028, P06-T029, P08-T032, P08-T033, P08-T036, P11-T007,
    P12-T002, P12-T003, P12-T004, P12-T029. No complete run yet: P15-T018, P15-T019.
  - Waiting for fresh suite reports and one full local CI run: P12-T025, P14-T014, P14-T016, P15-T006.
  - Its 19 `maps-review-signedin` containers are stopped, not removed. Start them again before a rerun.
- **`claude/recovery-drills-466f27`** (`71abefc50`), report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`.
  - Its fix is real and reviewed: a restored database no longer signs people back in. 38 tests rerun here pass.
  - XC-T020 is **not** passed although the report says so: the original also asks for an administrator's approval when the
    security history is lost, and that is not built (decision R4). P15-T031 waits for the same.
  - P15-T011, P15-T020, P15-T030, P15-T008: what is missing is in the report.
  - Its CP-150 is a different entry from this branch's CP-150. Renumber one when merging.
- **`claude/load-and-soak-07436b`** (`1c6600218`). P14-T007: the eight-hour soak `20261223T225301Z` runs on the server until
  12:27 IST on 24 December, collection until about 12:50, steps in `execution/maps-priority/p14-t007-oracle/COLLECT.md`. **No ship,
  restart or load there before then.** P14-T004 fails: 206 of 500 requests a second with the processors full.

All three branches changed some of the same browser tests as this one, so merge one at a time and rerun what conflicts.

## Handovers of the other sessions (asked for at 06:52)

Each is in that session's own worktree: `execution/maps-priority/ux-out-of-date/HANDOVER-SIGNED-IN.md` (signed-in checks),
`execution/maps-priority/p14-t007-oracle/HANDOVER.md` (soak), `execution/maps-priority/p15-recovery-oracle/HANDOVER.md` (recovery).
Not reviewed here. In the main checkout, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` is changed but not committed;
its item 6 also changed on this branch, so keep both changes when merging.

At 07:00 `map-scale` (corrected test, commit `33e25f014`) and `publication` were still running in the old session. Their folders are the
newest under `evidence/P06/map-runs/` and `evidence/P08/editor-browser-runs/`; if they passed, only recording is left.

## Before the next ship (each needs the user's yes)

1. Push `claude/name-search-status` (`39b3870d`) of FoodDeliveryAppUI, worktree `FoodDeliveryAppUI-search-status` in the dependency
   clones. `apps/web/labouffe-ui.pin.json` names that commit, so neither CI nor a ship can build the page without it.
2. Merge this branch: the search timeout fix, the page fixes found by these tests, the tests and the receipts.
3. One public window and one ship, after the soak is collected.
4. Afterwards run `scripts/e2e/staging.py` with the updated `tests/e2e/staging/route.spec.ts`, not run against the live site yet.

## Not for an agent, or parked

P15-T001, P15-T023, P15-T025 and P15-T026 need the user or another person. P14-T018 waits for a build machine. P11-T008,
P11-T009 and XC-T026 are parked by the user.
