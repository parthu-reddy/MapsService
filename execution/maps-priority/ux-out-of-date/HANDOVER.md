# Handover: checks that went out of date with the rebuilt page

State on 24 December 2026, 07:53 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**476 of 507 passed, 31 open** (407 passed when the night began). Nothing of this is pushed or shipped.

## How to carry on

1. Work in the worktree `.claude/worktrees/ux-phase-8-9-finish`, branch `claude/rerun-84-checks`. The evidence is there and Git
   ignores most of it; only the receipts (`evidence/*/*/rebuilt-page/`) are committed.
2. Read CP-150 to CP-156 in [COMMON-PITFALLS.md](../../../docs/development/COMMON-PITFALLS.md). One suite at a time while another
   session's stack is up. Change nothing a suite hashes while it runs (`apps/web/src`, `tests/e2e`, its own script).
3. Run suites: `execution/maps-priority/ux-out-of-date/run_suites.sh map-scale publication` (names are in the file).
4. Record: `python3 execution/maps-priority/ux-out-of-date/rerun.py SUITE=RUN --write`. For one failed test that passed when
   run alone add `--retry "SUITE=RUN:why the first run failed"`, which keeps the first failure in the receipt. Then
   `git add -f` the new `rebuilt-page` folders and commit named files.
5. Record runs of the signed-in branch: `python3 execution/maps-priority/ux-out-of-date/record_signed_in.py --from
   ../signed-in-checks-e662c9 [--only ID ...] [--write]`. It reads each run's own report, not that branch's results file, and
   refuses a check whose newest result failed, even if an earlier run passed. It does not cover P12-T025, P14-T014, P14-T016,
   P15-T006, P15-T018 or P15-T019 yet. Compare the test's changes with the original procedure before `--write`.
6. A runner that exits 1 with only `unrelated resources missing` is fine: other sessions' containers changed.
   `inputs changed during run` is not, and the tool refuses it.

## Open: this branch

| Check | What is left |
|---|---|
| P11-T017 | The live check is written, never run. Command and warnings below. Only after the soak is collected |

**P11-T017**, read-only (GET), one place as the same source object on the tile, in its detail and in category search
(`tests/e2e/staging/place.spec.ts`):

```bash
python3 scripts/e2e/staging.py --grep "one source object" --project chromium-desktop --project firefox-desktop --project webkit-desktop --project chromium-android-emulated --project webkit-ios-emulated
```

- Checked without a browser only: the test is listed for five browsers and its types compile. Its first run may need selector fixes.
- It also joins the ordinary staging run after a ship, in the two default browsers.
- On the live site a place picked **from the map** has no source-detail button, because the page also has the national search
  release (`PlaceCard.tsx`). The test reads the detail from the search result's card. Name this in the receipt.

**P06-T026 is recorded.** No new run was needed:

| Step | Proof |
|---|---|
| Only public state restored; unknown, malformed and hostile parameters rejected | The nine "public view link" tests of `mapexperience/workspace.spec.ts`, five browsers, receipt of P06-T019. The tests are unchanged since; `camera.ts`, `useCamera.ts`, `postal.ts` and `Shell.tsx` changed later |
| Parser variants (role, area, token, duplicates, not-a-number) | `node --test tests/map/model.test.mjs tests/map/workflows.test.mjs`: 14 of 14 pass (24 December) |
| Link with a private area selected, opened by another person and by nobody signed in | `original P12-T004` of `maps-live/workflows.spec.ts`, part `private_area_selected`, five browsers |

## Open: other branches

- **`claude/signed-in-checks-e662c9`**, reviewed at `e82599110` against the reports and the original procedures.
  - Recorded (19): P05-T004, P06-T013, P06-T018, P06-T020, P06-T026 to P06-T030, P10-T025, P11-T007, P11-T011, P11-T025, P12-T003,
    P12-T004, P13-T013, P13-T015, XC-T001, XC-T014. The root-address half of P13-T013 and XC-T014 was rerun there
    (`20261224T020039.502156Z`, 10 of 10).
  - **Refused although reported passed:** XC-T022 passed once (`20261224T001338`), then failed four times, first 44 seconds later on
    the same inputs (one cache hit expected, two counted). P12-T002 passed in Chromium (`20261223T225138`), but its newest
    Chromium run failed (`20261224T000343`); the other four browsers hold. Each needs a clean Chromium run whose result is the newest:
    `maps_session.py --live-stack --origin https://localhost:8447 --project chromium-desktop --grep "original XC-T022"`, then
    the same with `original P12-T002`. Find out why XC-T022 varies; do not repeat it until it passes.
  - Left: P05-T024, P05-T029, P08-T032, P08-T033, P08-T036, P12-T029. Failed there: P15-T018, P15-T019.
  - Waiting for fresh suite reports: P12-T025, P14-T014, P14-T016, P15-T006.
  - Limits of every receipt: that branch's page lacks this branch's later changes in `camera.ts`, `useCamera.ts`, `postal.ts` and
    `Shell.tsx`; some service images are stand-ins; the data is synthetic.
- **`claude/recovery-drills-466f27`** (now `5929d7058`; the points below were read at `71abefc50`), report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`.
  - Its fix is real and reviewed: a restored database no longer signs people back in. 38 tests rerun here pass.
  - XC-T020 is **not** passed although the report says so: the original also asks for an administrator's approval when the
    security history is lost, and that is not built (decision R4). P15-T031 waits for the same.
  - P15-T011, P15-T020, P15-T030, P15-T008: what is missing is in the report.
  - Its newest commit says the approval is now built, without a Docker proof. Not reviewed here.
- **`claude/load-and-soak-07436b`** (`f01fa595c`). P14-T007: the eight-hour soak `20261223T225301Z` runs on the server until
  12:27 IST on 24 December, collection until about 12:50, steps in `execution/maps-priority/p14-t007-oracle/COLLECT.md`. **No ship,
  restart or load there before then.** P14-T004 fails: 206 of 500 requests a second with the processors full.

## Merge list (nothing is merged)

All four branches start at `f549916ce`, seven commits ahead of `main` (`d6a79968d`). Compared with `git merge-tree` at the heads
above. Proposed order, one at a time:

1. **This branch**: page fixes, shared browser helpers and the ledger the others build on.
2. **Signed-in**: merges cleanly. It has uncommitted work in `tests/map/postal.test.mjs` (also changed here) and
   `tests/e2e/releasepool/workspace-live.spec.ts` (expects this branch's wording); look again once committed.
3. **Recovery**: the only text conflict, in `docs/development/COMMON-PITFALLS.md`. CP-150 and CP-151 are used twice: keep this
   branch's, and renumber recovery's to CP-157 ("One drill's containers make another drill fail") and CP-158 ("New entries make a
   lost history look complete"), with every reference to them in its files.
4. **Soak**, last and after collection, because its controller runs from that worktree. Edits the pitfalls file, adds no new number.

| Changed by more than one | By |
|---|---|
| `docs/development/COMMON-PITFALLS.md` | this branch, recovery, soak |
| `docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md`, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` | this branch and uncommitted edits in the main checkout: keep both |

Files that differ but work together, so rerun after merging: signed-in's `scripts/releasepool/browser.py` with this branch's
`registry.py`; signed-in's `maps-live` and `releasepool` tests with this branch's `tests/e2e/shell.ts`, `playwright.config.ts`
and the four page files.

## Handovers of the other sessions (asked for at 06:52)

Each is in that session's own worktree: `execution/maps-priority/ux-out-of-date/HANDOVER-SIGNED-IN.md` (signed-in checks),
`execution/maps-priority/p14-t007-oracle/HANDOVER.md` (soak), `execution/maps-priority/p15-recovery-oracle/HANDOVER.md` (recovery).
Not reviewed here. In the main checkout, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` is changed but not committed;
its item 6 also changed on this branch, so keep both changes when merging.

## Before the next ship (each needs the user's yes)

1. Push `claude/name-search-status` (`39b3870d`) of FoodDeliveryAppUI, worktree `FoodDeliveryAppUI-search-status` in the dependency
   clones. `apps/web/labouffe-ui.pin.json` names that commit, so neither CI nor a ship can build the page without it.
2. Merge this branch: the search timeout fix, the page fixes found by these tests, the tests and the receipts.
3. One public window and one ship, after the soak is collected.
4. Afterwards run `scripts/e2e/staging.py` with the updated `tests/e2e/staging/route.spec.ts`, not run against the live site yet.

## Not for an agent, or parked

P15-T001, P15-T023, P15-T025 and P15-T026 need the user or another person. P14-T018 waits for a build machine. P11-T008,
P11-T009 and XC-T026 are parked by the user.
