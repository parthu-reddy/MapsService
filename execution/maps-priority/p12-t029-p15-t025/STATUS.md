# P12-T029 and P15-T025: local browser run, 18 December 2026

Neither row advanced. No browser cell ran. No product code, test or ledger file changed. maps.labouffe.in was not contacted.

## Attempts (first failures; reports stay in this worktree, evidence/ is not tracked)

| Attempt | Report | Stopped at |
| --- | --- | --- |
| compatibility matrix 1 | evidence/P12/compatibility-matrix/20261218T002250.297748Z | retained replay-source evidence absent from a fresh worktree |
| compatibility matrix 2 | evidence/P12/compatibility-matrix/20261218T002429.413567Z (run evidence/P12/compatibility-runs/20261218T002429.548432Z) | pull of the pinned PostGIS image from hyd.ocir.io refused: user not authorized |
| independentmaps probe, mapexperience probe | evidence/P06/independent-runs/, evidence/P06/map-runs/ (20261218T0025*-0026*) | first untracked glyphs, then archive evidence, then "stale W01 archive" |

"Stale W01 archive": no retained P06 basemap archive matches current inputs (config/technology/P02-candidates.json and
scripts/basemap/build.py differ in all three retained runs). Rebuilding it has not been tried.

## What unblocks

1. Docker on this Mac must be able to pull the pinned images in config/toolchain/stack-images.json (registry access is
   the user's to grant).
2. Rebuild the P06 W01 basemap archive with scripts/basemap/probe.py, then run scripts/compatibility/matrix.py
   (five projects, both base paths) and scripts/independentmaps/probe.py.
3. A fresh worktree also needs: scripts/dev/labouffe_ui.py build, npm ci in apps/web and tests/e2e, links to
   .tools/{go,go-path,go-cache,npm-cache,playwright-browsers}, copies of .tools/mapassets and of the files named in
   tests/fixtures/workflows/replay.json.

## Remaining on the rows even after that

- Composed product workflows with real identities (private overlays, ACL, downloads, copy link) on Firefox and WebKit:
  tests/e2e/maps-live runs Chromium only, and the kept maps-local-identity stack is weeks old with spatial and routing
  crash-looping. It was not modified. A current review stack has to be provisioned.
- P15-T025 only: weak-network variants, native-script glyph readability and screen-reader checks have no evidence
  I found. Screen-reader and readability judgements need a human review.
- Physical devices stay parked under the current scope amendment.


## Update 18 December (after registry login as the pull-only user)

Still neither row advanced; no browser cell ran. Causes found and removed, in order:

1. The worktree was behind main. The old PostGIS pin (fd54ca04) is gone from the registry; main pins d64293f6, which
   exists. The branch is now rebased onto main. Planetiler and PostGIS pins from main were pulled with the pull-only login.
2. `.tools/pyosmium` was missing in the fresh worktree (symlinked from the shared checkout; git-ignored).
3. Remaining first failure of the W01 archive rebuild (`evidence/P06/archive-runs/20261218T063205.318353Z`): Planetiler built
   the archive, then `decode-all` stopped with `Cannot find module '@mapbox/vector-tile'`; `experiments/P02` has no
   `node_modules` (run `npm ci` there). Not yet retried.
4. Compatibility matrix (`evidence/P12/compatibility-matrix/20261218T063223.513184Z`): the database now starts, then
   `TestNativeAreaGeometry` fails in `workflowRoutes` (`internal/areas/workflows_native_integration_test.go:45-65`) with
   `INVALID_SAVED_ROUTE`: `savedroutes.Select` rejects the retained `tests/fixtures/savedroutes/native-directions.json`
   (last changed in the initial commit) after later savedroutes/routinggraph changes (P13 routing commits). This is a stale
   fixture on main, not a browser issue; regenerating needs `scripts/implementation/record_saved_routes.py`, which needs the
   routing engine. The browsers never started because the owned fixture exits first.


## Update 18 December, later: first real browser run

Fixed in this branch (each observed failing first, then passing):
- `tests/fixtures/savedroutes/native-directions.json` replaced with fresh output of the pinned Valhalla image
  (`evidence/P09/directions-runs/20261218T070514.901603Z/results/directions.json`); `provenance.json` updated. The
  native Go tests now pass. `execution/STATE.json` still records the old hash and was not edited.
- Four probes (`scripts/{directions/browser,mapassets/probe,independentmaps/probe,mapexperience/probe}.py`) used
  `glyphs/768-1023.pbf` as a must-404 example, but the bundle now ships that range (`internal/mapassets/assets.go`
  GlyphRanges), so the probe got HTTP 200 (`denied-88`). Now `glyphs/9728-9983.pbf`, a range not shipped.
- W01 archive rebuilt (`evidence/P06/archive-runs/20261218T070712.220745Z`) after `npm ci` in `experiments/P02`; the
  matrix wrapper cannot take `--archive-report`, so `scripts/compatibility/probe.py --archive-report <run>/build-a/report.json`
  was run directly. Needed pulls: Valhalla, PostGIS, Planetiler (private registry), Martin 2.0.0 (ghcr, pinned digest).

Playwright now runs (`evidence/P12/compatibility-browser/20261218T071300.772558Z`): 1 failed, 54 skipped, 0 passed.
The failing first test, `client.spec.ts:34` (chromium-desktop), cannot find the search field: the page shows
"Place search is not available yet" because `Workspace.tsx` passes `available={searchAvailable||!!release}` and the owned
fixture's capabilities say search is unavailable. The suite was written when the fixture had search; the fixture's
capabilities response (or this test's expectation) must be reconciled. Nothing in Firefox or WebKit has run.

## Cause of the "Place search is not available yet" failure (read from source, not yet fixed)

Not a one-line capability toggle. In the public-release client (`apps/web/src/main.tsx:25`) `searchAvailable` comes from
`/api/v1/capabilities`, but `apps/web/src/api.ts:27` rejects any capabilities response where a non-map feature is
available, so it is always false there. Search, PIN lookup and directions are enabled only by `attachNational`
(`apps/web/src/map/national.ts`), which needs the public release to publish a national release set: a connectable
release client, route capabilities (`country_development`), country search options and `attribution.json`.
The compatibility ingress fixture (`tests/e2e/serve-workspace.mjs` with `tests/fixtures/workflows/replay.json`) predates
that change (commit a718d28c3, 3 December) and serves none of it. The workflows suite (`tests/e2e/workflows`) uses the same
search steps and the same fixture, so it is likely stale in the same way; it was not run here. The repair is to teach the
ingress fixture to serve a retained national release set; that is fixture design work, not a probe tweak.


## Result 18 December (late): compatibility matrix passes on all five projects at both base paths

`scripts/compatibility/probe.py` (the matrix wrapper cannot pass `--archive-report`, so it was run per base path):
- root `/`: `evidence/P12/compatibility-runs/20261218T080756.559536Z` (browser `evidence/P12/compatibility-browser/20261218T080829.896171Z`): 55 expected, 0 unexpected, 0 skipped, 0 flaky.
- `/maps-service/`: browser evidence `evidence/P12/compatibility-browser/20261218T080240.094636Z`: 55 expected, 0 unexpected, 0 skipped, 0 flaky.
- Projects: chromium-desktop, firefox-desktop, webkit-desktop, chromium-android-emulated, webkit-ios-emulated, 11 tests each.
- These are git-ignored evidence directories that exist only in this worktree.

What made it pass (each seen failing first):
1. `tests/e2e/serve-workspace.mjs` serves the retained replay as a national release set under `api/v1/release/`
   (bootstrap, context, one pinned set with graph/search/postal/tiles, search-options, attribution) when a replay file is
   configured; bodies are the retained captures unchanged. Route capabilities take their three identities from the
   current-engine saved-route fixture (the retained capability bytes came from an older engine run).
2. `client.spec.ts`: directions replay matches `.../graph/directions` and answers with the release pin headers
   (`directionsURL`, `fulfillRecorded`); `tabTo` waits for an enabled target, reverses when a press moves nothing
   (Firefox starts sequential focus where focus was last and does not wrap), budget 400 presses. One Firefox
   keyboard cell failed once in a full sub-path run (first failure `evidence/P12/compatibility-browser/20261218T075437.744660Z`),
   passed twice alone, then failed once more with a different target (`...20261218T075933.191267Z`) before the helper change;
   the final runs above are clean. Cause of the first intermittent failure was not isolated; the helper change removed it
   but a flaky Tab walk could still exist, which only repeated runs would show.

Not done:
- Workflows suite (`probe_metadata_browser.py --workflows`, 65 tests, evidence `evidence/P12/workflow-runs/20261218T081354.393009Z`):
  first cell fails (`getByLabel('Saved route reference')` not found; 0 passed, 64 skipped). It has its own older specs and
  was not repaired. Independent-client suite (`scripts/independentmaps/probe.py`) not run.
- P15-T025: weak network, native-script readability and screen-reader checks have no evidence; screen-reader and
  readability judgement need a human. Signed-in real-identity composed workflows on Firefox/WebKit (tests/e2e/maps-live is
  Chromium only). Physical devices stay parked.

## Workflows suite: not a fixture gap, the current client cannot run its journeys (read from source)

`probe_metadata_browser.py --workflows` (65 tests) fails at its first cell in both attempts
(`evidence/P12/workflow-runs/20261218T081354.393009Z`, then Chromium only `evidence/P12/workflow-browser/20261218T090200.330559Z`):
`getByLabel('Saved route reference')` is never in the page. Search and PIN lookup work now (the cell passed those steps).
Cause, from `apps/web/src/map/Workspace.tsx` (the JSX line that renders `SavedRoutePanel`): `{!release&&<><SavedRoutePanel .../></>}`
and `{!release&&<><RelationsPanel/><AnalysisPanel .../></>}`. When a national release is attached (the only way search,
PIN lookup and directions are enabled since a718d28c3, because `api.ts` rejects capabilities that report any non-map
feature as available), the saved-route, relations and analysis panels are not rendered. The suite's journeys combine
search/PIN/directions with saved-route load, edit, share and relations in one session, so they cannot run against the
current client with either fixture mode. The `!release&&` guard dates from cda1a8010 (earlier than the national work), so it
looks long-standing, not a recent accident, but whether search and saved routes are meant to be mutually exclusive on
the deployed product is a product decision I could not read from the code. Repairing the suite means redesigning the journeys
into national-mode and private-mode halves (a second ingress mode without the release set, endpoints entered as
coordinates), not editing selectors. Not done. A first 502 on `/api/v1/auth/session` seen in the first attempt was not
reproduced in the retry and is not the cause.

## Update 18 December (latest): workflows suite repaired; independent-client still open

Workflows suite (`probe_metadata_browser.py --workflows --project chromium-desktop`; it is Chromium-only by design, CDP measurements,
so a five-project run fails its own `browserName` guard in Firefox):
- root `/`: `evidence/P12/workflow-runs/20261218T105849.940459Z` (browser `evidence/P12/workflow-browser/20261218T105923.096972Z`): 13/13.
- `/maps-service/`: `evidence/P12/workflow-runs/20261218T105112.218631Z` (browser `evidence/P12/workflow-browser/20261218T105147.447466Z`): 13/13.
What changed (each failure seen before its fix):
1. `serve-workspace.mjs` has a second client origin (`privateClientPort`, `MAPS_PRIVATE_CLIENT`) that does not attach the national
   release, because the client hides saved-route, relations and analysis panels when a release is attached. Saved-route tests use it;
   search/PIN/public-link tests use the national origin; the profile test switches origin for its route and area steps.
2. Session polls revalidate the loaded route (`scopes.ts`), so the "zero saved-route reads per cycle" and "exactly one read per
   selection" assertions now allow a read only when a session poll can explain it.
3. Injected feature faults target the release set address and carry its pin headers.
4. The audit teardown awaited response bodies lost to navigation forever (3 hangs, 35 s / 90 s / 300 s); body reads are bounded to
   5 s and any response still unsettled fails the test naming its URL.
5. One run of the sub-path failed in the long-session test (saved route cleared mid-run after a 502 on `/api/v1/auth/session`);
   the same 502 appeared once in an earlier attempt. Cause not proven. The ingress now opens a fresh upstream connection per
   request (a reused keep-alive socket the upstream had closed would give exactly this 502) and logs `ingress_proxy` with the error
   code on any 502. Both final runs above were clean after that change; compatibility was last run before it.
Firefox keyboard test (sub-path, five repeats, `run-all.sh`): 5/5 passed, `evidence/P12/compatibility-browser` runs listed in
`/private/tmp` logs were not kept; rerun `run-all.sh` to regenerate.
Independent-client suite (`independentmaps/probe.py`): Chromium 3 pass, the dense-source test fails: the example client
(`examples/public-map-client/main.ts`) shows "A public map resource failed" on any map error, and the dense release's neighbouring
tiles (e.g. z14 11723/7595) return 404 because `hosting.go` answers 404 for tiles absent from the release manifest. Failing run
`evidence/P06/independent-runs/20261218T101602.382039Z`. Open question: does the rebuilt W01 archive list fewer tiles than the retired one, or should
an absent tile be an empty tile (the old probe expected 200 empty)? Not decided.


## 19 December: run on current code

Neither ledger row is advanced or edited. maps.labouffe.in was not contacted. Commits: `git log main..claude/browser-rows-4e0900`.
All evidence paths are git-ignored and exist only in this worktree.

### Results (passed/failed/skipped/flaky)

| Suite | chromium-desktop | firefox-desktop | webkit-desktop | android-emulated | ios-emulated | Report |
| --- | --- | --- | --- | --- | --- | --- |
| compatibility `/` | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | evidence/P12/compatibility-browser/20261219T133334.232518Z |
| compatibility `/maps-service/` | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | 16/0/0/0 | evidence/P12/compatibility-browser/20261219T134402.031017Z |
| independent client `/` | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | evidence/P06/independent-runs/20261219T135412.294293Z |
| independent client `/maps-service/` | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | 10/0/0/0 | evidence/P06/independent-runs/20261219T135851.564216Z |
| workflows `/` (13 each) | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | evidence/P12/workflow-browser/: 150020, 140355, 141242, 141607, 142346 |
| workflows `/maps-service/` (13 each) | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | 13/0/0/0 | evidence/P12/workflow-browser/: 142712, 143423, 143728, 151841, 144643 |
| real sign-in journey `/` | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | 1/0/0/0 | evidence/integration/java-identity/browser/review-compat-20261219T155111Z |

Matrix receipt: `evidence/P12/compatibility-matrix/20261219T133300.723972Z/report.json` (passed, no errors). W01 archive
rebuilt for the current pins: `evidence/P06/archive-runs/20261219T124700.307149Z`. The long-session test changed twice
during the workflows runs; it was rerun alone on the final code in every other cell (20261219T152657 to 154340, and
`/` desktop Chromium in 20261219T155532, passed).

### First failures, causes and fixes

- Independent dense test: tiles absent from the release manifest answered 404 with no CORS header, so a cross-origin
  client saw `net::ERR_FAILED`. Decision: a listed-archive tile that is absent is an empty tile (`hosting.go` answers 204,
  CORS `*`, immutable), because the manifest lists every tile of the archive, so absence means "nothing here", as the
  national path already does. Go test added and seen failing first.
- Independent suite, other engines: the zoom-payload test read Chromium-only heap figures; WebKit can drop a response
  body (refetched without cookies, and marked); the example client was wider than an Android screen (CSS fixed, assertion
  added); the probe expected nine tests per project (now checks the planned inventory). One refetch first carried the test's
  cookie and failed the credential audit (`20261219T131535`).
- Contrast: five muted texts were 3.99 to 4.34 against 4.5. Darkened.
- Long session: the request log started too late (a correct run could fail); Android emulation showed one-sample listener
  spikes of 40 and 58 in two of three runs (363 and 381 against 343; first failure `20261219T144053`). What held them was
  not identified. The budget is unchanged and reads the lowest of five collected samples.
- Local identity stack did not start on main: compose requires six national variables the script never set. Fixed, with a
  test.
- One run overlap: a rerun was started while the previous suite's sub-path pass was still running (about 2.5 minutes of two
  browser suites). Root run `20261219T125022` failed with unrelated resources missing and is not counted.

### Planted defects caught (all restored)

404 for an absent tile (Go test); current() check removed and `--archive-report` dropped (matrix tests); no CSS wrap
(width assertion, Android); status region without a name; raw "Failed to fetch" shown to the reader; one extra saved-route
read per cycle; retained event listeners; a required compose variable removed; sign-out that never reached the server.
The contrast and glyph checks: contrast was seen failing on the real colours; the glyph check has a built-in negative
control (U+0C8D is reported missing), no planted product defect.

### The 502

Still unproven for that run. The mechanism was reproduced outside the suite: an upstream that closes idle keep-alive
connections plus a busy proxy event loop gives `ECONNRESET` with a reused socket, and 200 with a fresh one. The ingress
already opens a fresh connection per request and logs `ingress_proxy` with the error code (on main), so a recurrence would
be identified.

### Real-identity composed journeys

Run in all five engines on an owned `maps-review-compat` stack (now removed): sign-in, cookie flags, proof and foreign-origin
refusal, a second tab after sign-out, refusal of the ended credential. Limits: loopback origin with its throwaway
certificate; base `/` only; **the gateway jar was built on 3 December**, older than ApiGateway `b769c66` (IdentityService jar
matches `7451e90`), because `mvn -o` lacks a plugin dependency and nothing was downloaded.
Not run on any engine here: private overlays, downloads, copy link, ACL between actors (`tests/e2e/maps-live` workflows,
overlays, selection, lifecycle, boundaries, P15-T004, P15-T016). Blocker: they need saved areas and feature fixtures
(coverage release, `areas_runtime` role and config, postal, discovery, routing and public map data) that no local script
builds in one step; `maps_session.py --live-stack` also requires all of those services. No `maps-local-identity`
containers or volumes existed on this Mac at the start of this run; this run did not remove them.

### What a user sees in each mode (intended: confirmed by the user on 19 December)

- National release attached (production): map, place search, PIN lookup, directions, public links, the saved-area studio
  and, except on a static public release, "My areas". Saved routes, compare-areas (relations) and analysis panels are
  **not** shown.
- No release attached: saved routes, relations and analysis panels are shown; search says "Place search is not available
  yet. The map remains available." and there is no PIN lookup or directions.

### Proposed ledger text (not applied)

- P12-T029: "Open. Public and editor workflows, styles, links, conditional loading and the independent client pass in five
  engine profiles at both base paths on fixtures (19 December). Real sign-in boundaries pass in five profiles with a
  3 December gateway jar. Private overlays, downloads and copy link with real identities are not run on Firefox or WebKit."
- P15-T025: "Open. Weak-network, accessible names, contrast, keyboard and Kannada/Devanagari glyph checks pass in five
  profiles. Screen-reader and readability checks by a person are not done. Real-identity composed journeys as above."
- `execution/STATE.json` still records `native-directions.json` as `d94865d7…`; the current file hashes to `c1dfc564…fffe`.

## 22 December: composed journeys with real accounts, five engine profiles

Branch `claude/p12-t029-real-accounts-e8edde`. Neither ledger row is edited. maps.labouffe.in and the Food Delivery VM were not
contacted; no load test and no national build ran. Evidence is git-ignored and exists only in the worktree
`.claude/worktrees/p12-t029-real-accounts-e8edde`.

### One command

`python3 scripts/e2e/review_stack.py all` (`up`, `run [--profile P] [--journey J]`, `down`): see
[AUTOMATION](../../../docs/testing/AUTOMATION.md). It prepares an owned `maps-review-*` stack with real identities, coverage release,
`areas_runtime`, saved areas and features, postal, discovery, routing and public map data, using the existing
`local_*_fixture.py` scripts and `maps_session.py --live-stack`. Pitfalls applied: CP-001, 002, 006, 009, 018, 022, 033, 037, 045,
055, 056, 066, 077, 080, 082, 088, 098, 103, 106, 110; new: CP-129.

- Setup receipt: `evidence/P12/review-stack/20261222T032704.375868Z-setup/receipt.json` (129 s, all prerequisites checked).
- Gateway: the published pinned image built from ApiGateway `b769c66`. Offline Maven could not package either Java service and
  nothing was downloaded. IdentityService jar sha256 `7be2713b…7147c`: its 145 classes equal a recompile of `7451e90`; its
  resource files were not compared.
- W01 archive rebuilt for the current pins: `evidence/P06/archive-runs/20261222T031025.951504Z`.

### Results on the final code (recorded runs after the reload fix, base `/`)

| Journey | chromium-desktop | firefox-desktop | webkit-desktop | chromium-android-emulated | webkit-ios-emulated |
| --- | --- | --- | --- | --- | --- |
| P12-T003 | passed 58 s | passed 32 s | passed 22 s | passed 68 s | passed 34 s |
| P12-T004 | passed 121 s | passed 68 s | passed 62 s | passed 152 s | passed 63 s |
| P06-T018 | passed 54 s | passed 31 s | passed 25 s | passed 62 s | passed 37 s |
| P06-T027 | passed 74 s | passed 38 s | passed 29 s | passed 98 s | passed 29 s |
| P12-T002 | passed 128 s | passed 56 s | passed 41 s | passed 110 s | passed 45 s |
| lifecycle-area | passed 67 s | passed 32 s | passed 30 s | passed 39 s | passed 27 s |
| lifecycle-route | passed 29 s | passed 15 s | passed 10 s | passed 22 s | passed 10 s |
| P11-T007 | passed 49 s | passed 23 s | passed 20 s | passed 56 s | passed 22 s |
| P07-T034 | passed 30 s | passed 13 s | passed 10 s | passed 24 s | passed 10 s |
| P15-T004 | passed 12 s | passed 7 s | passed 5 s | passed 12 s | passed 4 s |
| sign-in | passed 12 s | passed 7 s | passed 4 s | passed 12 s | passed 3 s |
| P15-T016 | passed 96 s | passed 83 s | passed 84 s | passed 95 s | passed 82 s |
| **Passed** | **12 of 12** | **12 of 12** | **12 of 12** | **12 of 12** | **12 of 12** |

Raw reports in `evidence/P12/review-stack/`, 22 December: Chromium `20261222T063627.553849Z-journeys` (its P12-T003 failed; it and
P12-T004 share the corrected file and were run again in the next Chromium report), then Firefox `…065503`, WebKit desktop `…070341`,
Android `…071057` and iOS. These runs were filmed with the same assertions as an ordinary run. Runs before the fix are superseded.

### Fixed: a reload could lose the saved selection (product defect)

Firefox P12-T002 failed twice before the fix, at two different reloads: `browser/20261222T053639.061869Z` (road section) and
`browser/20261222T055512.669114Z` (area). Cause: Firefox and WebKit cut a page's requests a few milliseconds after `beforeunload`;
the app read the failed 5-second session check as lost access and forgot the saved reference. Commit `96cb03768`: while the page is
leaving, private content is still hidden at once but the reference is kept, and the server checks access after the reload.
Sign-out, an ended session and another account still forget it. A probe lost the reference 3 of 3 times in Firefox and WebKit before
the fix and kept it 3 of 3 times after. Five new unit tests; eight planted defects caught; P12-T002 now passes in all five profiles.

### Unexplained: one missing overlay in WebKit

WebKit desktop P12-T002 failed once (`browser/20261222T062043.589436Z`): the saved area was not drawn within 12 s of switching to
Dark. It did not recur in 4 full repeats, 302 style switches, 80 create-then-switch sequences or the recorded run. Cause unknown;
nothing was changed for it. The assertion stands.

Journeys: P12-T003, P12-T004, P06-T018, P06-T027, P12-T002, lifecycle (area; route), P11-T007, P07-T034, P15-T004, sign-in
boundaries, P15-T016. The P05 authorization, revocation, private-search and hostile-content specs were not in this task and
were not run.

**Base paths.** Only `/` was run. The stack's proxy answers 404 below `/maps-service`, and its web build and `maps-live` specs
address the root. `/maps-service/` is covered with fixtures by the 19 December compatibility and workflows runs, not with real
accounts.

### First failures, causes and fixes

| First failure | Cause | Fix |
| --- | --- | --- |
| setup, 4 attempts (`…031341`, `031538`, `031740`, `032104…-failed-setup`) | worktree inputs missing; registry login hid buildx; retained routing graph sealed for Valhalla 3.9.1 | preflight names missing inputs; login used only for pulls; graph chosen by engine |
| Chromium P06-T018 `browser/20261222T032958.689085Z` | the test expected 403 for a foreign-origin tile; the gateway deliberately shares public map data with `*` and no credentials (CP-077) | expects exactly that, and adds a 403 check on a public API route |
| Chromium P06-T027, lifecycle-area `…033032`, `…033313` | HTTP 429: all actors share one address and one page load passes 100 public requests a second | fixture-only budget of 900 |
| Chromium P12-T002 `…033111` | the browser dropped a response body | the same address is read again and the report names it |
| Chromium P07-T034 `…033456` | hard-coded adjacency identity; it is a digest that names the PostGIS version | derived from the stored build, whose content is checked |
| Chromium lifecycle-area `…034358` | the app's wording differs while a release is attached | expected text updated |
| Android P12-T003, P06-T018 `…040422`, `…040720` | the state boundary is 326 px from the centre; a phone shows 206 | pan down with the keyboard; same features compared |
| Android P12-T002 `…040900`, `…050556` (timeouts) | every step had passed; the test then waited for the sent headers of tile requests the page had abandoned, which Chromium never reports (10 of 113 in one run) | 5 s limit; an unread request must never have started on the network, and its script-set headers are still checked. Sign-in cleanup also wasted 25 s twice; now 1 s |
| Android P11-T007 `…041437`, `…042857` | no whole-pixel click hit the exact shared edge at that map size | resize until it does; the longitude must now equal 77.62 exactly |
| Firefox P12-T002 `…053639`, `…055512` | the product defect above | fixed in `96cb03768` |
| Chromium P12-T003 `…063628` | the test read the drawn features once, right after a filter change, while the map was redrawing | waits for the map, then expects exactly the filtered road to join (`b3e63e466`) |
| Android "repeated saved route" (fixtures), `evidence/P12/workflow-browser/20261222T075200.630689Z` | one reading of Chrome's listener counter jumped by 58 (380, limit 343) while nodes and map listeners stayed flat | lowest of a few collected readings, as the 24-cycle test does; same limit (`c5a53f89a`) |
| iOS sign-in `…044750` | WebKit accepts text in the phone field for about 55 ms before the sheet moves focus to Cancel, and the test typed in that gap (the order is confirmed by a probe; the loss itself did not recur in 134 opens) | wait for the sheet's opening focus, then require the number in the field |

No check was removed or skipped. In Chromium the listener count that all engines share is also compared with the browser's own
inspector. The clipboard is read by a real paste in every engine.

### Unreliable check: graphics memory in the 24-cycle journey (Android profile, fixtures, not changed)

The journey allows 64 MB of growth in the browser's graphics-process memory over its first sample. On the final code the Android
workflows were run three times after the listener change: over by 1 MB while filmed (`20261222T081906.234784Z`), over by 9 MB
unfilmed (`20261222T083707.212167Z`), then 13 of 13 while filmed (`20261222T084254.648068Z`). In all three the graphics
object counts, listeners and page elements were flat and memory fell again. Filming is not the cause. An unfilmed run on 19 December,
before today's changes, also grew 66 MB (`20261219T151452`). Over 26 stored Chromium runs the first sample alone ranges from 362 to
703 MB, so one low first sample can fail the run. The limit was not changed.

### New graphics-memory rule (user, 22 December: "fix the memory check"), written before any run with it

Chromium's graphics-process memory is read after cycles 3, 7, 11, 15, 19 and 23. **Retained growth** is the median of the growth
per cycle between every pair of readings (15 pairs), times the 20 cycles between the first and the last. The check fails above
64 MB, as before.

- *Baseline and end*: there is no single one. Every reading is the baseline for all later ones and the end for all earlier ones.
- *Why*: single readings swing by tens of MB, and the first ranges from 362 to 703 MB. One reading is in 5 of the 15 pairs, so a
  high or low one, the first included, moves the median a little but cannot decide it. The old check used the first reading in
  every comparison: a low one failed clean runs, and one of 703 MB would have hidden almost 300 MB of growth.
- *Steady leak*: on paper the threshold is the old one, 64 MB in 20 cycles, so more than 3.2 MB per cycle. **Wrong in a real
  browser, see the result below**: it assumes that leaked memory stays visible in the readings.
- *Not caught*: a single jump that shows only between the first two readings or only in the last one. The old check could catch
  those, but could not tell them from noise. The graphics-object counts are a separate check and stay.
- *Known when this was chosen*: the readings of all stored runs. The planted leaks and the final runs were not.

#### First result: not accepted, because it read resident memory

The unit tests and the replay behave as written: over the 34 complete stored Chromium runs three verdicts change, all from fail
to pass (`20261219T151452`, `20261222T081906`, `20261222T083707`), and none the other way. The real browser does not agree.
Android profile, one leaking texture per cycle on a canvas that the object counts do not see. In MB, limit 64:

| Run (22 December) | Leak per cycle | In 20 cycles | Resident: old rule | Resident: new rule | Footprint: new rule |
|---|---|---|---|---|---|
| `092627` | 3.5 | 70 | 0 | -70 | not read |
| `092939` | 4 | 80 | 33 | 19 | not read |
| `093257` | 5 | 100 | 33 | -21 | not read |
| `093609` | 6 | 120 | 0 | -87 | not read |
| `093926` | 8 | 160 | 11 | -43 | not read |
| `094631` | 8 | 160 | 0 | -33 | **163** |
| `095300` | 4 | 80 | **124** | -55 | **119** |
| `094326` | none | 0 | **74** | 51 | 38 |
| `094937` | none | 0 | **82** | **82** | 36 |

- The new rule caught none of the seven leaks and failed one of two clean runs. The old one caught one leak, and failed both clean
  runs. No smallest caught leak can be stated for either.
- Cause: the check reads *resident* memory (`ps`). macOS compresses or swaps out pages that nobody touches, which is what leaked
  textures are, so they leave the reading. In a short test without the journey, resident memory followed the same leak exactly.
- macOS `footprint` also counts compressed and swapped pages. Under the new rule it read 163 MB for a real 160 MB, 119 for 80, and
  36 to 38 for the two clean runs. That is two clean runs and two leaks, a promising start and not yet proof.
- A 16 MB leak was also planted, but that texture was larger than the browser allows, so the run says nothing.
- Not done: the three Android runs and the desktop run on the final code, because the check would change again.
- These runs used the previous `P02-candidates.json`, since the current Planetiler image is not on this Mac. It was put back.
- Evidence: `evidence/P12/graphics-memory/planted` (scripts and logs) and `evidence/P12/workflow-browser`.

#### Second measurement: macOS footprint (user, 22 December: "Use footprint"), written before any run with it

- *Change*: each reading is now the graphics process's `/usr/bin/footprint`, which still counts memory that macOS compressed or
  swapped out. Resident memory is no longer read. Rule, six readings and the 64 MB limit are unchanged, and so are all other checks.
- *Not on macOS, or no figure*: the journey fails. It never falls back to resident memory.
- *Known when this was written*: two clean runs grew 36 and 38 MB, so about 26 MB of the limit is left for a clean run to vary. For the same
  reason a leak may already fail below 3.2 MB per cycle.
- *Planted leaks, Android, one run each, in this order*: 2, 3, 3.5, 3.5, 4 and 6 MB per cycle. Accepted only if every run from 3.5 up
  fails, and on this check. The 2 and 3 MB runs only show where the threshold lies; both are reported whatever they give.
- *Then, only if accepted*: the Android workflows three times in a row and Chromium desktop once, unfilmed, on the final code. Every result
  is reported; none is repeated to get a pass.

**Result: accepted.** Growth in MB, limit 64; every planted run failed on this check and nothing else:

| Run (22 December) | Profile | Leak per cycle | Readings | Growth | Verdict |
|---|---|---|---|---|---|
| `112047` | Android | 2 | 296, 306, 326, 327, 358, 358 | 65 | fails |
| `112353` | Android | 3 | 365, 361, 372, 397, 430, 449 | 96 | fails |
| `112703` | Android | 3.5 | 362, 375, 325, 353, 388, 438 | 76 | fails |
| `113011` | Android | 3.5 | 359, 373, 379, 397, 424, 459 | 93 | fails |
| `113320` | Android | 4 | 309, 325, 391, 396, 437, 417 | 116 | fails |
| `113632` | Android | 6 | 317, 398, 399, 403, 474, 462 | 143 | fails |
| `113959` | Android | none, final code | 320, 319, 321, 334, 343, 341 | 28 | passes |
| `114308` | desktop | none, final code | 390, 348, 308, 330, 321, 393 | -45 | passes |

- *Smallest steady leak caught*: 2 MB per cycle, by 1 MB in one run, so do not count on it. Each run from 3 up was caught clearly.
- *Changed plan*: the user dropped the three full Android runs ("If we don't need 'Three full Android runs in a row' immediately
  can we not run it?"). Only this journey ran, once per profile. The other workflow journeys were not rerun; nothing they use changed.
- *Not proven*: three clean Android runs grew 28 to 38 MB, too few to say how often a clean run would exceed 64. No leak was
  planted on desktop; its clean run fell by 45 MB, so a small leak could hide there.
- The stored readings in the unit test are now these footprint ones; the replay over resident readings is in `a6c6ba26d`.

### Videos (user, 22 December)

`scripts/e2e/videos.py` filmed the ordinary runs: 616 videos, 1.03 GB, every one checked to play, in the main checkout at
`evidence/P15/P15-T025/videos/20261222T060506Z-p15-t025/index.html` (git-ignored, never uploaded). Real accounts and the
independent client: everything. Workflows and compatibility: five profiles at `/`, Chromium desktop only at `/maps-service/` (the
user chose to skip the other eight runs). Three failed attempts stay on the page. No browser journey was added.

### Guards seen failing

25 defects planted in scratch copies of the setup code, each turned its suite red; the clean copy is green.
In the browser, by changing only the served copy (restored after): a page that blocks copying fails P12-T004 in WebKit
(`20261222T055613.250016Z-journeys`), and one leaked window listener per style change fails P06-T027 in Firefox
(`20261222T055638.291659Z-journeys`). A new browser test without tags was also planted and refused.

### Running only what a change needs (user, 22 December)

`run --tag FEATURE` and `run --changed [BASE]` choose journeys by feature. A shared or unrecognised file chooses all. A unit test
refuses a new browser journey without tags; the rule is in `AGENTS.md` and AUTOMATION. The five specs not run here are not tagged.

### Limits

- Fixture budgets for sign-ins and public requests are raised, so these runs say nothing about those limits.
- Place search runs through `release-fixture`, a stand-in that publishes one synthetic release set backed by the stack's own
  services. Saved routes, comparison and analysis run without a release, as the product intends (user, 19 December).
- Loopback origin with a throwaway certificate; emulated phones, no physical device; synthetic data only.
- `make contracts-test` cannot run in a fresh worktree: it needs the git-ignored `evidence/P00/P00-W01/manifest.json`. Run
  directly, 87 of its 88 contract tests pass and the other one needs that file.

### Product follow-up (not changed)

One page load reads about 45 map assets. On a very fast link one browser can pass the gateway's default 100 public requests a
second for one address and see "Map asset unavailable". Seen here only on loopback.

### Ledger

P12-T029 was recorded as passed on 22 December by `record.py`, which recounts every engine from the raw reports; its limits are in the
receipt. P15-T025 stays open. The text first proposed:

- P12-T029: "Twelve composed journeys with real Java accounts pass at `/` in all five browser profiles (22 December), after fixing a reload that lost the saved selection. Public and editor workflows and the independent client pass on fixtures: at `/` in five profiles on the final code; at `/maps-service/` in five for the independent client, and in Chromium desktop only for workflows (the other four last passed on 19 December). Private journeys at `/maps-service/` with real accounts are not run."
- P15-T025: "Open. Real-account journeys pass 60 of 60 at `/`; compatibility (weak network, names, contrast, keyboard, glyphs) passes at `/` in five profiles, all filmed (22 December). Screen-reader and readability checks by a person are not done."

### To do tonight (22 December): spoken VoiceOver journeys

The user asked to merge the runner as it is and test this tonight. No spoken journey has passed; P15-T025 stays open.

| Run (UTC, under `evidence/P15/P15-T025/voiceover/`) | Result |
|---|---|
| `20261222T120551Z`, all journeys | All 8 failed: macOS did not let Claude press keys. The user has since allowed it. |
| `20261222T121554Z`, all journeys | Stopped at the user's request during set-up. |
| `20261222T121756Z`, page-load only | Failed in both browsers: "Timed out waiting for VoiceOver to be running". |
| `20261222T122555Z`, page-load only | The same failure in both browsers. |

Observed in the macOS log: when Guidepup starts VoiceOver (`_ScreenReaderStart(0)`), it exits after about 0.5 s with code 0.
When the user pressed Command-F5 it stayed on (17:52:08 to at least 17:52:35). Why the two differ is not known.

1. Find out why a start by the runner does not last. Idea, not tried: the user starts VoiceOver with Command-F5 and the
   runner attaches to it instead of starting it. Today `run` refuses while VoiceOver is on.
2. With the user at the Mac: `python3 scripts/compatibility/voiceover.py run --user-agreed-to-this-time --journey page-load`.
3. Only if that works, and the user agrees to the time: the same command without `--journey` (up to 30 minutes).
4. The user judges the spoken wording before `approve RUN`; afterwards they can turn off the `claude` permission.

Both image lists on `main` name images that are not on this Mac; the runs above used the lists of `64b80522e`.
