# Handover: checks that went out of date with the rebuilt page

State on 28 December 2026, 17:00 IST. The counts live in
[CURRENT-LEDGER.json](../pr-5-followup/CURRENT-LEDGER.json); update this file when a row below changes.

**494 of 507 passed, 13 open**, after 84 of the passes were taken back and renewed on 28 December.

## 28 December 2026: the 84 checks on the MapExperience page

The page of 27 December made 84 recorded passes out of date ([list](../../../docs/implementation-plan/MapExperience/Phase5_TestsAndOneShip/out-of-date.md)). `outdate.py` takes such a list and marks them;
the recorders below then renew each one from its own run. Receipts are in `evidence/<phase>/<check>/map-experience-page/`. The sections after this one describe 24 December and are kept as written.

**Three faults of the page were found and fixed**, and every page suite then ran on the fixed page: a message covered the search bar on phones (CP-171), removed maps stayed in memory (CP-172), and a
cancelled question could go on for ever in WebKit (CP-170).

| Part | Runs | Recorder |
|---|---|---|
| Page suites, five browsers | `.tools/ux-queue/queue.txt`; `run_queue.py` holds every command | `rerun.py` |
| Signed-in journeys | `evidence/integration/java-identity/browser/20261228T*`, own stack (`review_stack.py`, `maps_session.py --live-stack`), no public tunnel | `record_signed_in.py --from .` |
| Release pool and composition | `evidence/P13/pool-browser`, `evidence/P13/release-composition-runs` | `record_signed_in.py --from .` |
| Reviews | `evidence/P14/reviews/20261228-*`, `evidence/P15/reviews/20261228-*`, on the CI run `20261228T075512.230291Z` | `record_reviewed.py` |
| Live site, reading only | `scripts/e2e/staging.py` | `record_live.py` |

- P06-T020 needs `MAPS_REVIEW_FILTER_IDENTITY=1`: without it the journey passes and leaves out the filter and cache comparison. The recorder noticed.
- First failures stay named in the receipts. Apart from the three faults they were tests of the page before (CP-175), sign-ins left open (CP-173) and a Mac without memory (CP-176).
- One failure has no known cause: a tap on "Add stop" was lost once on the iPhone profile (`evidence/P09/directions-runs/20261228T024902.389433Z`). It has not come back.
- The first view on a slow phone profile takes 3.5 s for three quarters of the visits against a target of 3 s (3.6 s on 24 December). Repeat visits: 0.8 s.
- `security-surfaces.json` was read again for every listed file that had changed; the inputs of the places in view and the car drawing are on it now.

**Shipped 28 December 2026, 17:04 IST**, `abda48c23` in 393 s: the web page only, no image built, nothing restarted. The live files hold all three fixes. `staging_main_checks.mjs`, signed out: 32 of 32 (it
needs `PLAYWRIGHT_BROWSERS_PATH` at the main checkout's `.tools/playwright-browsers`; its four `homes-*` visits run only with a preview index). The café check of P11-T017 passed again on the shipped page.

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

Nothing. **P11-T017 is recorded** from `20261224T085412Z` on the live site, five browsers, by `record_live.py`. Three earlier runs failed and stay named in the receipt: one real fault (next
paragraph), a wrong tile address in the test, and a phone view that held no café.

**Shipped in `132d191a0`:** the first search for cafés near a point after the ship of `b18a57f7f` took 3.3 s and was answered with 504. The index it asks (`idx_placex_geometry`,
437 MB) was not on the list of files that search reads into memory at start. It is now (`187358c1f` on `main`, `3720d8883` here).

**The signed-in API works on the live site at `132d191a0`.** With the user's yes, `scripts/performance/load_users.py smoke` ran once on 24 December (`20261224T093952Z`): ten owned fixture accounts
signed in, made two areas each, read and changed one, wrote and read a note and asked for a relation. All answers were right and the page's own checks accept them. It deleted its 30 items; a second
clean-up found none. Not covered: the signed-in page in a browser, sharing, publishing, imports and exports on the live site.

## The checks still open

| Check | What is missing | Who |
|---|---|---|
| P15-T011 | The backup bucket and the hourly backup exist since 25 December. Still needed: a clean server (R3), a decision on sign-in data (R10), the origin certificate and DNS, the approval key; then a timed restore with the real data and the public and editor journeys | User, then an agent |
| P15-T020 | The new public certificate (to 5 February 2027) is issued but not yet served; look on 30 December, the old one ends on 6 January. Did the daily alert's email arrive; a yes to a five-minute certificate swap with the site down; the analytics setting in Cloudflare | An agent looks; the rest is the user's |
| P15-T031 | Public approval key and a yes for the live run. Control withdrawal is out of scope since 25 December | User, then an agent |
| P15-T023 | The [policy](../../../docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md) is adopted; five parts are to be built, after a yes to start. The live publishing address answers 404 | User, then an agent |
| P15-T025 | The [screen-reader checklist](../../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/screen-reader-checklist.md), now with the present button names | A person |
| P15-T026 | The restore from the runbook | A person who did not write it |
| P14-T004 | A load generator on another host, probably a larger server | User |
| P14-T018 | A separate build machine | User |
| P15-T030, P15-T001 | They come last, after the others | An agent, then a reviewer |
| P11-T008, P11-T009, XC-T026 | Parked by the user (languages) | User |

**Shipped 25 December, 01:38 IST** (code `220030833`, pins `9f42b7ce0`): the daily certificate alert, service logs for 14 days, the closed publishing address,
6 searches instead of 12 for a refused long route, and recovery's live check. `a902e3a4e` gave `secrets-init` a log the job can limit.

**Live since 27 December, 22:04 IST (`1a543a85e`, pins `5dfd8d60b`), approved by the user.** The new map design: one search bar, places and category filters on the map, mistyped names, a place card
(`docs/implementation-plan/MapExperience`), with gateway `d3a80b7`. Suggestions were away about 2 min 50 s, PIN codes about 30 s. Afterwards: main journeys 31 of 31, `live_check.py`, all services, backups, 102 of 102
samples in ten minutes. `national_services_check.py` passed on 28 December, 22 of 22 (`20261228T003825Z`), after a first try that did not; the phase 5 checklist says why. With 200 places the map draws 60 frames a second on a desktop (limit 55). Not tried: a real iPhone, load.

**Live before that, from 26 December, 21:03 IST (`6f2e2de30`, pins `649b7dd4a`), approved by the user.** Live navigation phases 2 and 3 (a new route by itself, voice) and the
gateway's budget for directions (ApiGateway `6b29d74b`, PR #15 open for Java review). Edge, gateway, proxy, release, routing and spatial restarted. Directions, PIN codes and search were away for
at most 25 s, in two parts; the page answered throughout. A first try with `aac2bfded` stopped before the deploy: a test of the load tool allowed 50 ms for a reading, too little on the hosted
runner. It now waits for the reading itself. CI 20 of 20. Afterwards: main journeys 32 of 32, `live_check.py`, 196 of 196 samples in ten minutes, 15 services, backups, directions 50 of 50 (medians 722
and 665 ms; 806 before) with headings and spoken texts, a made-up trip with one new route by itself, and the budget: 37 quick requests admitted, then 429 with `Retry-After: 1`. One directions answer
a minute after the restart stopped arriving for 20 s although the server had finished every one in under 0.2 s; it did not happen again and its place is not known. Not tried on a real phone.
CI on the Mac needs just over 8 GB of free disk: `cmd/maps-postal-geometry` refuses less, and its test then fails.

**Live before that, from 26 December, 18:17 IST (`b98e890eb`, no new image pins), approved by the user.** Live navigation phase 1: Start, marked Beta, on a car route between two stops (`docs/implementation-plan/LiveNavigation`). Only the web page
changed: no image, no restart. 108 of 108 deploy checks; the page and the API never failed in 254 samples during the ship. CI 20 of 20. Afterwards: main journeys 32 of 32, `live_check.py`, 15 services, backups, 200 of 200 samples in ten
minutes, and a made-up trip on the live page in emulated iPhone: Start, one turn, End; then no watch and no screen lock was held, and no position was in the address, storage, console or request addresses. Not tried on a real phone.

**Live before that, from 26 December, 17:16 IST (`db73cf775`, pins `8fa1c9ff9`), approved by the user.** The full search gives the homes it missed, a society before a place in it (`place-search/README.md`), and location waits up to 10 s for a usable
position. 108 of 108 deploy checks. Only release, edge, gateway and proxy were replaced. Directions, PIN codes and search were away about 45 s; the page never failed in 142 samples, the API failed four times. Afterwards: main journeys 32 of 32,
`live_check.py`, 15 services, 202 of 202 samples in ten minutes, and location on the live page in Chromium and emulated iPhone with positions given by the test: an old one and then a good one is shown, only old ones give the reason and Try again.
Before it: 85 location cases of the search, compatibility and map suites in five browsers. Not run: `regional/location.spec.ts`, whose local map bundle is older than the page's format ("Invalid map asset release", also on 23 December).
CI: `web-build` failed once with ENOTEMPTY while Vite emptied `apps/web/dist`, cause unknown, then passed five times in a row on the same commit.

**Live before that, from 26 December, 14:14 IST (`e8ae100de`, pins `77120bb0a`), approved by the user.** A name with its locality finds an apartment society (`place-search/README.md`). 108 of 108 deploy checks. Only release, edge, gateway
and proxy were replaced. Directions, PIN codes and search were away about 90 s; the page never failed in 161 samples, the API failed four times. Afterwards: main journeys 32 of 32, `live_check.py`, 15 services, backups, and 200 of 200
samples in ten minutes. The first ship, of `08aeecf9b`, stopped in its preflight, before any deploy, on two tests that depended on the speed of the Mac; both are fixed. Low Power Mode makes the `performance` stage miss its 120 s: turn it off before a ship.

**Live before that, from 25 December, 14:45 IST (`ff92233a5`), approved by the user.** After a reboot search lets the release service read first; deploy, verify and reboot-check wait for directions, PIN codes and
search. 108 of 108 deploy checks. Only search, release, edge, gateway and proxy were replaced. Directions, PIN codes and search were away about 97 s; the page never failed in 173 samples, the API failed twice.
Checked at 18:23 to 18:33 IST: 15 services, backup timer and recent backup, `live_check.py`, and 182 of 182 samples in ten minutes. Main journeys: 31 of 32. The iPhone visit failed `no-page-errors` on a session
request; one of two repeats failed there too, on two font files. The visit reloads the page before the route, which cut the session request in each of three traced runs, and WebKit sometimes reports a cut request as a
page error. Proven on 26 December: 39 of 74 reloads of a small local page gave that error with nothing wrong in the page. The checks now set aside only that text, only while they load the page again
(`scripts/testing/page_errors.mjs`); every other page error still fails them.
A second reboot, approved by the user, tried the new order of reading at 18:39 IST: 53 of 53 checks (`20261225T131753Z-reboot-check.json`), the page and the API away 72 s, search, routing and postal 214 s
(460 s before). The coordinating session ran it and sampled the times from outside every 2 s.

**Live before that, from 25 December, 12:49 IST (`bc33b143a`).** The new boot unit is installed (its content was read on the server) and hourly backups stay on. No service restarted, and 304 of 304 samples
of the page and the API during the ship answered 200. Afterwards the main journeys (32 of 32) and `live_check.py` passed. An earlier ship of `693b47496` had changed nothing on the server (CP-165). One reboot, approved by the user, tried the new order at 13:31 IST:
50 of 50 checks (`20261225T080743Z-reboot-check.json`), the page away 80 s, search, routing and postal 460 s. `ff92233a5` shortened that to 214 s, and the check now asks for those three (CP-163).

- After a reboot the page and sign-in start before search (`e042849de`, approved by the user for this ship). The reboot of 25 December showed it.
- Recovery's `live_check.py` also reads the edge's plain log lines (`d8862d060`).
- `host_setup.py` turns the server's crash reporter off. It ran on the server on 25 December, 02:29 IST; P15-T008 passed after it.
- The VoiceOver journeys follow the present page. Their silent check passed; they have never been run with VoiceOver, which needs the user at the Mac.
- The isolated recovery stack starts again: since `90f1da74c` no recovery drill could.

The silent check and the drills need the newest Valhalla image on this Mac. It was not pulled; both ran with the one before.

## Did the ship of 24 December, 22:02 IST make a pass out of date?

**No.** The rule ([phase 9 plan, section 3](../../../docs/implementation-plan/LiquidGlassMapsUX/Phase9_VerifyAndShip/plan.md)): a pass goes out of date when its journey changed, not when only recorded file bytes changed.
Between `fa9ae0857` and `eb2bf02a8` no page, sign-in, data or contract file changed. All 493 receipts were read (297 of them from the main checkout) and the files they name compared with the files that changed.

| Recorded passes | What changed under them | Judgement |
|---|---|---|
| P14-T007 (soak), P14-T005, P14-T006, P14-T017, P14-T020, P13-T011: runs on the server | The Valhalla image, its serving file (`timeout_seconds` 60) and the pins | Pass stands for the release it ran on. **The soak matters most:** the growth it saw is the leak that the patched engine fixes, and the patched engine has not been under load on the server. One load run would show it; needs the user's yes |
| P15-T002 (supply chain) | The images | Pass stands for the images it names, as after every ship |
| P12-T025, P14-T014, P14-T016, P15-T006: they use the full CI run | Routing constants, the deploy tool and its tests | Rerun here on the merged code: the three Go packages and the deploy tests of the changed files. All pass |
| About 300 older receipts that name `country.go`, `country_budget.go`, `regional.go` or `P02-candidates.json` | One constant, one serving option, comments | Same three Go packages. |

Not run: the full CI on the merged code.

`execution/STATE.json` had no row for P07-T034, whose receipt passed on 13 November; it has one now, so both files agree.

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
- **`claude/recovery-drills-466f27`**, reviewed at `f54dff82f`, report `execution/maps-priority/p15-recovery-oracle/overnight-20261224.md`. Merged here in `c61251e20`.
  - **XC-T020 is recorded** by `record_recovery.py`. The new database case fails without its rule (`20261224T042427Z`: a backup's journal passed as
    whole) and passes with it (`20261224T045043Z`, 12 of 12, on exactly the committed Go code). Drills `20261224T045330Z-fence` and
    `20261224T050026Z-rebuild` pass. Run again for this review, from a copy of the commit: its journal, recovery, fence and edge unit tests with the
    race detector, its restore tests, and the step that puts the journal back, in the real database image (six cases). No further defect found.
  - P15-T031 is not recorded.
  - P15-T031 lacks its routing-control part. The original withdraws a control and tests two corridors "using old and fresh identities".
    It was shown only with fixed people and domain code, because the product has no route for it. That needs the route, or the user's decision.
  - Its follow-up `a5cdcc1ae` is merged here: the live check also tells when a warning was logged.
- **`claude/load-and-soak-07436b`**. P14-T007 passed and is recorded: soak `20261223T225301Z`, 15 of 15 gates. The load and its samplers ran on the server, so the
  Mac's sleep and kernel panic only stopped the controller; the run was then resumed once, collected and cleaned up. **Do not collect it again: the server's copy is
  gone**, and the only raw rows (922 MB) are in that worktree's Git-ignored `evidence/`, so keep that worktree. P14-T004 fails: 206 of 500 requests a second with the
  processors full. After the load the routing engine reached its memory limit without being stopped. A higher limit (3 GB) and a patched engine
  that forgets answered requests are live since 24 December ([VALHALLA-MEMORY.md](../p14-t007-oracle/VALHALLA-MEMORY.md)).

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

Nothing waits: signed-in, recovery and soak are merged here and in `main`.

The unit test "browser projects do not drift" passes here (`9d70187c3`). It fails only on branches without that commit.

## Handovers of the other sessions (asked for at 06:52)

Each is in that session's own worktree: `execution/maps-priority/ux-out-of-date/HANDOVER-SIGNED-IN.md` (signed-in checks),
`execution/maps-priority/p14-t007-oracle/HANDOVER.md` (soak), `execution/maps-priority/p15-recovery-oracle/HANDOVER.md` (recovery).
Not reviewed here. In the main checkout, `docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md` is changed but not committed;
its item 6 also changed on this branch, so keep both changes when merging.

## Shipped

| Commit | Live since (24 December 2026) | What of this branch |
|---|---|---|
| `b18a57f7f` | 14:03 IST | The rebuilt-page checks and page fixes, recovery, the search and routing memory limits. Deploy recorded as FAILED (`20261224T083208Z`): three checks failed while search loaded its files; `stack.py verify` passed right after |
| `132d191a0` | `20261224T092338Z`, passed | The café index is read at start |
| `eb2bf02a8` | 22:03 IST, `20261224T163344Z`, passed | All up to `fa9ae0857`; also the patched Valhalla with its serving file, and a deploy that waits until search has loaded before it restarts what follows |

The browser runs and the full CI run above cover `e2d102aaf`. The newer commits were tested by the ship's own checks.
