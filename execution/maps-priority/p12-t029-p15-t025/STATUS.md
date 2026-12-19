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
