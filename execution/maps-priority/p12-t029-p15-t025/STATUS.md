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
