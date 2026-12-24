# Handover: checks that went out of date with the rebuilt page

State on 24 December 2026, 13:15 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**491 of 507 passed, 16 open** (407 passed when the night began). Nothing of this is pushed or shipped.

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

- **`claude/signed-in-checks-e662c9`**, reviewed at `63268d921` against the reports and the original procedures. All 28 it reports are recorded.
  - New (9): P05-T024, P05-T029, P08-T032, P08-T033, P08-T036, P12-T002, P15-T018, P15-T019, XC-T022.
  - XC-T022: its count read the last 25 log lines and so an earlier run's request. It now counts from its own request and passed twice in a
    row. One of its earlier failures (private area card absent) has no known cause.
  - P12-T002: the failures were elevation that switched itself off after a failed tile. The newest run passes in all five browsers.
  - P15-T018 and P15-T019 ran with that branch's page fixes. The archive rollback is read from the native log, which is in the receipt.
  - P12-T029, P12-T025, P14-T014, P14-T016 and P15-T006 were open there and are recorded now, from the runs below.
  - Limits of every receipt: that branch's page lacks this branch's later changes in `camera.ts`, `useCamera.ts` and `Shell.tsx` (the runs
    before `2afd51139` also `postal.ts`); some service images are stand-ins; the data is synthetic.
- **`claude/recovery-drills-466f27`**, reviewed at `f54dff82f`, report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`. Not merged here.
  - **XC-T020 is recorded** by `record_recovery.py`. The new database case fails without its rule (`20261224T042427Z`: a backup's journal passed as
    whole) and passes with it (`20261224T045043Z`, 12 of 12, on exactly the committed Go code). Drills `20261224T045330Z-fence` and
    `20261224T050026Z-rebuild` pass. Run again for this review, from a copy of the commit: its journal, recovery, fence and edge unit tests with the
    race detector, its restore tests, and the step that puts the journal back, in the real database image (six cases). No further defect found.
  - P15-T031 is not recorded.
  - P15-T031 lacks its routing-control part. The original withdraws a control and tests two corridors "using old and fresh identities".
    It was shown only with fixed people and domain code, because the product has no route for it. That needs the route, or the user's decision.
  - P15-T011, P15-T020, P15-T030, P15-T008: what is missing is in the report.
- **`claude/load-and-soak-07436b`** (`f01fa595c`). P14-T007: the eight-hour soak `20261223T225301Z` lost its controller. The Mac slept from 11:03 to
  11:37 IST and restarted after a kernel panic at 11:40, before the planned end at 12:27. What the server did and saved after that is **not known**; it was not looked at
  from here. Steps are in `execution/maps-priority/p14-t007-oracle/COLLECT.md`. P14-T004 fails: 206 of 500 requests a second with the processors full.

## Merged here: the signed-in branch, the leak fix and the PIN correction

The user approved this local merge on 24 December. `c42c68b41` merges `63268d921`; both sides of `COMMON-PITFALLS.md` are kept.

- **PIN correction** (`text-search.ts`): when search answers that there is no such PIN, the page no longer asks the postal service as well.
  New case in `tests/map/search-level.test.mjs`, seen failing first. "Dropped and stalled requests" now searches a word.
- **The page kept old maps** (`useMapInstance.ts`): each map rebuild (Retry after lost graphics) left one whole old map in memory, 42 page
  elements a cycle, limit 100 over 24 cycles. The new map's events keep the functions of the render that built it, and that render held the old
  map. The old map now leaves the render at once. `tests/map/map-rebuild.test.mjs` fails without the fix. In Chromium desktop the count stayed
  at 1857 (`20261224T032928.072743Z`, before the merge). The long session now passes on the merged page in all five browsers.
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
- The reviewers' rules were tried on real files of earlier runs (browser measurements, touch and long session). All three have since passed on a complete set.

## The runs on the merged page

All passed, 24 December, on the page of `e07ca0fe1`. No page or server file changed after it, only two browser tests. Reports are under `evidence/`.
`run_queue.py RUN …` holds every command, takes the browser lock and keeps the memory limits; its log is `.tools/ux-queue/queue.txt`.

| Run | Report | Result |
|---|---|---|
| Workflows, Chromium at `/` and at `/maps-service/` | `P12/workflow-runs/20261224T065122.708139Z`, `20261224T065548.352513Z` | Passed (`1b`, `2`: the four measured tests, repeated after the test fix) |
| Workflows, Chromium, all 13 | `P12/workflow-runs/20261224T050555.804602Z` | 13 of 13 |
| Workflows, Firefox, WebKit, Android, iPhone profiles | `20261224T051551.474461Z`, `20261224T052032.003423Z`, `20261224T062043.602889Z`, `20261224T061452.850392Z` | Passed |
| Compatibility, five browsers | `P12/compatibility-runs/20261224T062709.455048Z`, then `20261224T063925.778404Z` | 78 of 80; the two that failed passed after the test fix |
| Search and PIN | `P11/ui-runs/20261224T064206.239430Z` | Passed, five browsers, both addresses |
| Map assets | `P06/assets-runs/20261224T063838.338379Z` | Passed, five browsers |
| Text safety, revisions, ingestion | `P10/editor-browser-runs/20261224T064641.952417Z`, `P08/revision-runs/20261224T063753.194194Z`, `P04/ingestion-runs/20261224T063728.112735Z` | Passed |
| After a map rebuild: resources, PIN selection, saved area | `P06/map-runs/20261224T064747.159024Z`, `P07/explorer-fixture-runs/20261224T064827.262715Z`, `P08/saved-runs/20261224T064932.427922Z` | Passed, five browsers |
| Full CI, and its web build kept | `P03/ci-runs/20261224T070038.706248Z`, `P14/default-build/20261224T071526Z` | 20 of 20 stages |
| Reviewers | `P14/reviews/20261224T071541Z-browser`, `-session`, `P15/reviews/20261224T071541Z-security` | Passed, no errors |

**First failures, all in the tests and not in the page:**

- "Private saved path" read the public centre before the account sheet had taken its room (a quarter of a pixel). It now reads it with that sheet open and checks it
  against the shared link.
- "Dropped and stalled requests" read the directions message before the request had begun. It now waits for it.
- iPhone profile: `20261224T053336.761097Z` stopped because the Mac's lid was closed, and the next one was cut off by the kernel panic at 11:40. The panic report names a
  storage driver and shows no memory shortage. Whether the run had a part in it is not known.

**First view on a slow phone profile misses its target:** 3.63 s at `/` and 3.64 s at `/maps-service/` against 3 s for three quarters of the visits (slowest: 3.68 s against 5 s). Repeat
visits take 0.84 s against 3 s. P14-T014 asks for the complete measurement, and the original pass missed this target too. The rebuilt page is faster than in the kept earlier runs (9.7 s on
1 November, 6.1 s on 12 November).

Recorders: `record_signed_in.py` (P12-T029), `record_reviewed.py` (the four that a reviewer judges), `record_recovery.py` (XC-T020). Each has tests in `tests/testing/`.

### Which recorded passes the merged code affects

| Change | Recorded passes | Rerun (all done) |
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
2. **Recovery** (`f54dff82f`): conflicts only in `docs/development/COMMON-PITFALLS.md`; keep both sides (CP-157 and CP-158).
3. **Soak** (`f01fa595c`), last and after collection. No conflict.

Main checkout: `docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md` and `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` have
uncommitted edits there and changes here. Keep both.

The unit test "browser projects do not drift" passes here (`9d70187c3`). It fails only on branches without that commit.

## Handovers of the other sessions (asked for at 06:52)

Each is in that session's own worktree: `execution/maps-priority/ux-out-of-date/HANDOVER-SIGNED-IN.md` (signed-in checks),
`execution/maps-priority/p14-t007-oracle/HANDOVER.md` (soak), `execution/maps-priority/p15-recovery-oracle/HANDOVER.md` (recovery).
Not reviewed here. In the main checkout, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` is changed but not committed;
its item 6 also changed on this branch, so keep both changes when merging.

## Is the merged commit fit to ship?

**Yes, as far as it can be tested on this Mac, once the four steps below are done.** Choose it over the older signed-in commit `63268d921`: that one lacks the fix for old maps
staying in memory and the PIN correction. The newest commit of this branch differs from `e07ca0fe1` only in tests, records and evidence.

**Not tested:** the published images, the real gateway in front of this page, the live site, real phones, and national data. The signed-in checks ran before the merge. The
live test files `route.spec.ts` and `place.spec.ts` have not run against the live site in their present form.

**First, in this order (each needs the user's yes):**

1. Settle the soak: collect what the server saved, and decide whether to repeat it. No ship or restart there before that.
2. Push `claude/name-search-status` (`39b3870d`) of FoodDeliveryAppUI, worktree `FoodDeliveryAppUI-search-status` in the dependency clones.
   `apps/web/labouffe-ui.pin.json` names that commit, so neither CI nor a ship can build the page without it. No pushed copy is known on this Mac.
3. Merge this branch into `main`. It is 70 and more commits ahead, and two files have other uncommitted edits in the main checkout (see "Merge list").
4. One public window and one ship. It also carries `5b166d595`, never deployed: the search service reads its files (11.4 GB) into memory when it starts, and its
   memory limit goes from 3 GB to 12.5 GB. All container limits together are then 23.3 GB on the 24 GB server. They are limits and not reservations, and file
   memory can be given back, but watch the server's memory during and after this ship.

Afterwards: `scripts/e2e/staging.py`, then P11-T017. The recovery branch is a separate decision; this ship does not need it.

## Not for an agent, or parked

P15-T001, P15-T023, P15-T025 and P15-T026 need the user or another person. P14-T018 waits for a build machine. P11-T008,
P11-T009 and XC-T026 are parked by the user.
