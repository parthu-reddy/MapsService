# Handover: checks that went out of date with the rebuilt page

State on 24 December 2026, 10:22 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**485 of 507 passed, 22 open** (407 passed when the night began). Nothing of this is pushed or shipped.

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
   refuses a check whose newest result failed, even if an earlier run passed. Compare the test's changes with the original procedure before `--write`.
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

- **`claude/signed-in-checks-e662c9`**, reviewed at `63268d921` against the reports and the original procedures. It reports 28; 27 are recorded.
  - New (9): P05-T024, P05-T029, P08-T032, P08-T033, P08-T036, P12-T002, P15-T018, P15-T019, XC-T022.
  - XC-T022: its count read the last 25 log lines and so an earlier run's request. It now counts from its own request and passed twice in a
    row. One of its earlier failures (private area card absent) has no known cause.
  - P12-T002: the failures were elevation that switched itself off after a failed tile. The newest run passes in all five browsers.
  - P15-T018 and P15-T019 ran with that branch's page fixes. The archive rollback is read from the native log, which is in the receipt.
  - **Refused: P12-T029.** Its twelve journeys pass in five browsers, but the original also ran the workflow and compatibility suites in five
    browsers. Compatibility passes here (`20261224T011946.547918Z`, 16 tests each). The workflow suite now runs, but one test
    failed on a page defect that is now fixed (see "The page kept old maps" below); the five-browser runs are still to do.
  - Blocked: P12-T025, P14-T014, P14-T016, P15-T006. See "The runs still to do" below.
  - Limits of every receipt: that branch's page lacks this branch's later changes in `camera.ts`, `useCamera.ts` and `Shell.tsx` (the runs
    before `2afd51139` also `postal.ts`); some service images are stand-ins; the data is synthetic.
- **`claude/recovery-drills-466f27`**, reviewed at `b67e32022`, report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`.
  - Its fix is real: a restored database no longer signs people back in.
  - **XC-T020 and P15-T031 are not recorded.** `b67e32022` answers every finding of the first two reviews; its runs `20261224T040249Z` (fails
    first), `20261224T041123Z` (12 of 12) and `20261224T041408Z` (`fence`) show it. The third review found one more case for XC-T020 and two
    things to fix before shipping. Findings, proof, limits that are acceptable and the exact list of what is needed are in the private notes of
    this session group (`recovery-approval-review.md`, third review), not here.
  - P15-T031 also lacks its routing-control part. The original withdraws a control and tests two corridors "using old and fresh identities".
    It was shown only with fixed people and domain code, because the product has no route for it. That needs the route, or the user's decision.
  - P15-T011, P15-T020, P15-T030, P15-T008: what is missing is in the report.
- **`claude/load-and-soak-07436b`** (`f01fa595c`). P14-T007: the eight-hour soak `20261223T225301Z` runs on the server until
  12:27 IST on 24 December, collection until about 12:50, steps in `execution/maps-priority/p14-t007-oracle/COLLECT.md`. **No ship,
  restart or load there before then.** P14-T004 fails: 206 of 500 requests a second with the processors full.

## Merged here: the signed-in branch, the leak fix and the PIN correction

The user approved this local merge on 24 December. `c42c68b41` merges `63268d921`; both sides of `COMMON-PITFALLS.md` are kept.

- **PIN correction** (`text-search.ts`): when search answers that there is no such PIN, the page no longer asks the postal service as well.
  New case in `tests/map/search-level.test.mjs`, seen failing first. "Dropped and stalled requests" now searches a word.
- **The page kept old maps** (`useMapInstance.ts`): each map rebuild (Retry after lost graphics) left one whole old map in memory, 42 page
  elements a cycle, limit 100 over 24 cycles. The new map's events keep the functions of the render that built it, and that render held the old
  map. The old map now leaves the render at once. `tests/map/map-rebuild.test.mjs` fails without the fix. In Chromium desktop the count stayed
  at 1857 (`20261224T032928.072743Z`, before the merge); the other four browsers are not run yet.
- **Reviewers** in `scripts/testing/`, with `review_parts.py` and `tests/foundation/test_review_parts.py`:
  - All three want every stage of `ci.py`, by name and in order (20), instead of 14 commands. A `--group` run is refused.
  - They pick the named test and its file in the named browser out of a wider run, so one run can serve several checks. Every test of that run must still pass.
  - `review_browser_failover.py`: area identity, bridge and failover reports are optional. Its two counts of 55 tables stay, so a new bridge
    or failover report would be refused until they are looked at; both checks have passed.
  - `review_cache_session.py`: `--cache` is optional; graphics memory, imports and session polls follow the rules of the tests.
    `route-selection.spec.ts` now also writes its poll count, which that rule needs.
  - `keep_default_build.py` is the missing tool behind `--default-build`. It refuses a file not written by that CI run's web build.
  - `review_search_and_compression.py`: takes the Go results from the `go-race` stage, and wants the eight known surfaces and a pass of each Go
    test the list names.
- **`security-surfaces.json`** is the new hand-reviewed list for P15-T006: the eight surfaces and two new ones (saved places and routes, release
  commands). It holds file hashes; if one of those files changes, review that surface again before renewing its hash.
- **Two things that would have stopped the full CI run here.** The `deploy` stage needed 289 s on this Mac against a limit of 120 (now 420), and
  `tools/api-types/node_modules` was missing (copied from the main checkout; same lock file). One deploy test was wrong since
  `1d750ce02`: the pinned hash of the synthetic map bundle. Its only difference is that commit's 24 px place icon, so the pin is renewed.
- The reviewers' rules were tried on real files of earlier runs (browser measurements, touch and long session). No reviewer has run on a complete set yet.

## Checked after the merge (no Docker, no browser)

Passed: page and browser-test types, repository guard, foundation, map contracts, browser scopes, contracts check, maintenance, deploy (alone, 289 s), API
types, web build, `tests/testing`, and the Go tests of `internal/releasepool` and `internal/releases`. Not run: the full CI run and every browser suite.

## The runs still to do

**Progress, 24 December, on `e07ca0fe1`** (parent runs under `evidence/P12/workflow-runs/`): run 1 `20261224T050555.804602Z`, 13 of 13, with the "long
session" that used to fail on the leak; run 2 `20261224T051116.598184Z`; run 3 Firefox `20261224T051551.474461Z`. All passed.
Run 3 Android `20261224T052512.598647Z` failed one test: it read the public centre before the account sheet had taken its room, a quarter of a pixel of
difference and nothing private. The test now reads it with that sheet open, and checks that it is within a pixel of the shared one. This changed
`flows.spec.ts`, so the four measured tests of runs 1 and 2 run again (`1b` and `2`). iPhone profile: `20261224T053336.761097Z` stopped halfway because the
Mac's lid was closed (11:03 to 11:37), the next one was cut off by a kernel panic at 11:40, and `20261224T061452.850392Z` passed, 13 of 13.
All runs are started by `run_queue.py RUN …`; its log is `.tools/ux-queue/queue.txt`.
Recorders: `record_signed_in.py --only P12-T029` for that check, `record_reviewed.py` for the four that a reviewer judges.

Wait until **no other session starts or stops containers**: `searchui` and its children fail with `unrelated resources missing` when that happens, and
P15-T006 needs a clean report. One at a time, at least 35% memory free. The commands take the lock that every other session's runner uses.

```bash
cd /Users/parthureddy/Documents/MapsService.nosync/.claude/worktrees/ux-phase-8-9-finish
export MAPS_E2E_ANGLE=metal MAPS_E2E_MAX_FAILURES=0
lock="/usr/bin/lockf -k /Users/parthureddy/Documents/MapsService.nosync/.tools/browser-run.lock"
archive="--archive-report evidence/P06/archive-runs/20261223T185245.086361Z/build-a/report.json"
probe="python3 scripts/implementation/probe_metadata_browser.py"
```

In `zsh` write `${=lock} ${=probe} … ${=archive}`; in `bash` plain `$lock $probe … $archive`. `\|` in the table stands for a plain `|`.

| # | Command (after `$lock`) | Serves | About |
|---|---|---|---|
| 1 | `$probe --workflows --project chromium-desktop $archive` | P12-T029, P14-T014, P14-T016 at `/` | 5 to 8 min |
| 2 | `$probe --workflows --base /maps-service/ --project chromium-desktop --grep "cold warm viewports\|long session\|private saved path\|repeated saved route" $archive` | P14-T014, P14-T016 at `/maps-service/` | 5 min |
| 3 | `$probe --workflows --project <name> $archive`, once each for `firefox-desktop`, `webkit-desktop`, `chromium-android-emulated`, `webkit-ios-emulated` | P12-T029 | 4 to 8 min each |
| 4 | `$probe --compatibility $archive` (five browsers in one run) | P12-T029, P12-T025; also P12-T024, P12-T026, P12-T028 | 11 min |
| 5 | `python3 scripts/searchui/probe.py --grep "same-name state\|PIN and coordinate\|reverse and category"` | P15-T006; also P11-T001, T013, T019, T020, T021 | 8 to 10 min |
| 6 | `python3 scripts/mapassets/probe.py $archive` | P14-T014; also P06-T016 | 2 min |
| 7 | `$probe --project chromium-desktop --grep "arbitrary metadata round trips" $archive` | P15-T006 | 1 to 2 min |
| 8 | `python3 scripts/arearevisions/probe.py` | P15-T006 | 1 to 2 min |
| 9 | `python3 scripts/implementation/probe_ingestion.py` | P15-T006 | under 1 min |
| 10 | `python3 scripts/mapexperience/probe.py --base / --grep "superseded resource"` | P06-T022, P06-T023 | 1 to 2 min |
| 11 | `python3 scripts/postalexplorer/probe.py --base / --grep "canonical selection survives"` | P07-T029 | 1 to 2 min |
| 12 | `python3 scripts/areasaved/probe.py --base / --grep "save reload and canonical" $archive` | P08-T008, T009, T010, T037 to T040 | 2 min |
| 13 | `python3 scripts/dev/ci.py` (no lock, last, on the final files), at once followed by the next line | all four reviewed checks | 12 to 20 min |
| 14 | `python3 scripts/testing/keep_default_build.py --ci <13> --output evidence/P14/default-build/<time>` | P14-T016 | seconds |

About 75 to 100 minutes in all. Times come from earlier runs of the same suites; those of 3, 5 and 13 are the least certain. Stop at the first failure
that needs a file change: any change to `apps/web/src`, `tests/e2e` or `internal` makes the earlier reports stale for the reviewers.
`<n>` below is `report.json` of the parent run (`evidence/P12/workflow-runs/…`, `P12/compatibility-runs`, `P06/assets-runs`, `P11/ui-runs`,
`P08/revision-runs`, `P04/ingestion-runs`, `P10/editor-browser-runs`, `P03/ci-runs`):

```bash
python3 scripts/testing/review_browser_failover.py --performance <1> --performance <2> --assets <6> --mobile <4> --ci <13> --output evidence/P14/reviews/<time>-browser
```
```bash
python3 scripts/testing/review_cache_session.py --browser <1> --browser <2> --selection-browser <1> --selection-browser <2> --ci <13> --default-build <14> --output evidence/P14/reviews/<time>-session
```
```bash
python3 scripts/testing/review_search_and_compression.py --search <5> --compression <8> --security-inventory execution/maps-priority/ux-out-of-date/security-surfaces.json --ingestion <9> --metadata-browser <7> --ci <13> --output evidence/P15/reviews/<time>-security
```

### Which recorded passes the merged code affects

| Change | Recorded passes | Rerun |
|---|---|---|
| PIN answer (`text-search.ts`) | The five search checks of "PIN and coordinate" | Run 5. P07-T004 and P07-T029 "malformed unknown" behave as before the merge |
| Leak fix (`useMapInstance.ts`) | Only what happens when a map is **rebuilt** (Retry, another release). First load and a change of style are untouched | The recorded tests that check something after a rebuild: runs 4, 5, 6, 10, 11 and 12 |
| Test file `client.spec.ts` | P12-T024, P12-T026, P12-T028: their own tests are unchanged | Come along in run 4 |
| Signed-in branch's Go, stack and probe files | Its own 27 checks ran with them | None |
| This branch's `camera.ts`, `useCamera.ts`, `Shell.tsx`, `shell.ts` under the signed-in checks | Shown here by the map and compatibility suites | None; it stays a named limit of those receipts |

Judged and left out: P15-T018 and P15-T019 also rebuild a map, inside a long server test. Runs 1 to 4 do the same rebuild with a route and a
selection in five browsers.

### The repaired workflow tests, Chromium desktop only

12 of 13 passed in one run on the present page (`20261224T032114.361449Z`). The 13th is "long session"; its last wording fix came after that run, and it
then ran all 24 cycles and failed on the leak that is now fixed (`20261224T032512.211465Z`). Changes are controls and wording, with these exceptions to look at:

- "selected public tile": the old test expected a selection to end when the map moves. The new page keeps it on purpose (decision 5 in
  `LiquidGlassMapsUX/README.md`). The test now expects that, and that filtering the layer ends the selection and leaves it out of the link.
- "restored search": the place card stays to say why there is no place. The test now demands no actions, no place name or number in the card, and no
  place in a shared link, instead of no card.
- "public selection": after a reload the first stop has no source line and an empty field, where the old page said "Manual coordinate".

## Merge list

All four branches start at `f549916ce`, seven commits ahead of `main` (`d6a79968d`). Signed-in is merged here. The rest needs the user's yes,
one at a time:

1. **This branch** into `main`.
2. **Recovery** (`b67e32022` or newer): conflicts only in `docs/development/COMMON-PITFALLS.md`; keep both sides (CP-157 and CP-158).
3. **Soak** (`f01fa595c`), last and after collection, because its controller runs from that worktree. No conflict.

Main checkout: `docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md` and `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` have
uncommitted edits there and changes here. Keep both.

The unit test "browser projects do not drift" passes here (`9d70187c3`). It fails only on branches without that commit.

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
