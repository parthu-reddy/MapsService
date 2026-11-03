# OG08 — Public map hosting implementation

**Current: P06-W01/W02 are locally verified in bounded synthetic engineering
scope. Next is P06-W03 local styles/assets, then P06-W04 map UI.** The W01 record
below preserves its historical next-step notes; current W02 evidence follows it.

## P06-W01 locally verified — 20 October 2026

The versioned regional schema/profile and reproducible archive build are locally
verified on tiny self-authored OSM. The owning plan/checklist/validation, shared
tile/architecture/test contracts, maps-first schedule, actual OG01 lessons and
P02-W02/P04-W04 prerequisite records were read. OG03 and OG06 remain unfinished
and have no whole-unit lessons files. The original source documents, uploads,
active resources and existing identity evidence are preserved.

`cmd/maps-basemap-prepare` is a Go source-preparation command that reuses P04's
bounded acquired-object/reference validator and byte-exact immutable bundle
exporter without a database or activation operation. It rejects unadmitted
actual sources. `pipelines/basemap/MapsProfile.java` is the pinned Planetiler
profile for seven layers: land, water, roads, buildings, boundaries, labels and
POIs. The schema declares types, string OSM references, zooms, generalisation,
buffer and optional properties. `promoteId=feature_ref` avoids numeric precision
loss and distinguishes node/way/relation IDs. Canonical OSM remains unchanged.

The source-engineering builder checks P04 bundle hashes/roles, freezes copies,
round-trips complete OSM through the existing locked converter and runs the
digest-pinned engine without networking. It validates every decoded tile and
exports an inactive MBTiles candidate with archive/schema/profile/policy/source/
semantic hashes. It never replaces an output or changes an active pointer.
The bounded profile has no coastline/context/DEM or implicit remote dependency.
The operator/reproduction contract is [BASEMAP-ARCHIVES.md](../../../docs/development/BASEMAP-ARCHIVES.md).

## Actual evidence

Reusable command: `python3 scripts/basemap/probe.py`.

- [Canonical scoped proof](../../../evidence/P06/P06-W01/manifest.json).
- [Current fresh eight-case native inventory](../../../evidence/P06/archive-runs/20261020T044240.680458Z/report.json).
- [Current local CI](../../../evidence/P03/ci-runs/20261020T044246.945418Z/report.json).
- [Acceptance receipt and retained prior state](../../../evidence/P06/archive-acceptance/20261020T044555.065959Z/receipt.json).

The eight inventories verify real Go command success and specific rejection
codes; source/bundle hash identity and closed artifact paths; two isolated
builds/no-clobber; independently frozen seven-layer memberships, property types,
Unicode, unknown names, grade/access attributes, node/way/relation ID collision,
ID `9007199254740993` and zoom transitions; quantised point position, a water
multipolygon hole/winding and adjacent buffered road geometry; exactly 127/128
boundary features preserved and 129 rejected; actual engine rejection of a
bow-tie polygon; and preservation of originals/unrelated resources. Intended
negative cases retain nonzero exits and their actual diagnostic evidence.

The 42-element fixture produces 29 tiles through z14 in a 36,864-byte MBTiles
archive. Its largest decoded tile is 1,675 bytes. The repeated archive hashes are
both `025668308d4aedc22de08838c10a276f92fa3d510b276b3517d7e54a591b4ae2`;
the common semantic inventory hash is
`09dbf4922a828f50d46f925481e12fe365d296ac77b5a40fe1071d97a181de1c`.
Semantic equality is the reproducibility contract; raw equality is this fixture's
observation. The highest measured worker cgroup peak across the six current
builds is 166,445,056 bytes under the 1,610,612,736-byte cap. Remaining scratch
size is retained, but scratch peak and country capacity are unclaimed.

CI passes seven Python methods, 52 ordinary top-level Go race methods, 54 HTTP
observations, vet, integration-test compilation, module checks, generated API
types, the locked browser build and contracts. No UI or existing service logic
changed; prior native database/OSM and browser/identity evidence is reused only
for unchanged behavior and inputs. No new rendered map result is claimed.

## Failures and corrections retained

The [first run](../../../evidence/P06/archive-runs/20261020T043935.261170Z/report.json)
failed at profile compilation because the all-zoom minimum-size convenience API
accepts an integer. The two explicit double-valued setters preserve the intended
0.25-pixel threshold. The [second run](../../../evidence/P06/archive-runs/20261020T044014.310245Z/report.json)
compiled but failed to map SQLite's bundled native library from a non-executable
tmpfs. An executable, capped `/tmp` fixes that native dependency; a fixed local
hostname also removes logger name-resolution errors while networking stays off.
The [targeted corrected build](../../../evidence/P06/development-builds/sqlite-runtime-check/report.json)
and [superseded eight-case pass](../../../evidence/P06/archive-runs/20261020T044130.969682Z/report.json)
remain separate from the current fresh inventory. The current run strengthens
density checks to exact L−1/L/L+1 and verifies specific failure reasons. There
were no automatic retries and no failed evidence was removed.

## Open work and next safe action

Next: **P06-W02**, public Martin sources/versioned URLs, TileJSON, ingress,
encoding, byte ranges, CORS and cache behavior. Follow with **P06-W03** local
styles/assets and **P06-W04** map UI. The maps-first policy stays active; no new
login/session/private-overlay development is started.

W01 is engineering acceptance only. The full P06-T001/T002 procedures retain
their original integrated fixture/client preconditions; this work supplies their
native archive assertions without marking full scenarios passed. P06-T003 still
needs served/rendered seam/label proof, and T005 needs its independent-client
performance/integration assertions. W02/W03, public hosting, PMTiles ranges,
styles/fonts/glyph rendering, real-source rights/quality/admission, actual India
coverage, national resources, physical devices and whole-unit/production
acceptance remain open. Source follow-up stays parked and no new human input is
needed. No whole-unit lessons file is due.

[Final integrity evidence](../../../evidence/P06/archive-final-checks/20261020T044812.207567Z/report.json) records current proof, plan, source, format and contract checks. This does not rerun the product inventories.

The [first final-integrity attempt](../../../evidence/P06/archive-final-checks/20261020T044812.207567Z/report.json)
retained and repaired the stale derived traceability hashes, then exposed a
report-link ordering error: the plan validator ran before the linked final report
existed. Execution, contract, format and staging checks passed in that attempt.
The finalizer now creates an explicitly in-progress report before checking links
and excludes that report from its own artifact hashes. No product code or test
result changed; final integrity is rerun separately below.

[Final integrity evidence](../../../evidence/P06/archive-final-checks/20261020T044904.485580Z/report.json) records current proof, plan, source, format and contract checks. This does not rerun the product inventories.

## P06-W02 locally verified — 20 October 2026

The public hosting slice now has a separate Go process (`cmd/maps-public`),
explicit Martin configuration, dedicated TLS ingress example and additive SQL
migration 0008. The owning plan/checklist/validation, maps-first policy, shared
contracts, OG01's actual lessons and W01/foundation prerequisite evidence were
read. Existing application/identity/browser code, prior SQL migrations, original
source documents, uploads and previews remain unchanged. OG03/OG04/OG06 remain
open and have no whole-unit lessons files.

`internal/publicmaps` verifies a bounded manifest, schema/archive hashes and
every decoded tile fetched from the pinned named Martin source before opening
its listener. It copies verified bytes into a public snapshot: filesystem
mutation or Martin outage cannot mutate a served revision. There is no HTTP
write, catalogue, arbitrary proxy, activation or private-resource route.
Manifest SHA-256 identifies versioned TileJSON, schema, tiles and PMTiles URLs.
Published URLs use operator configuration, never Host/Forwarded request fields.
Native XYZ tile addressing, valid 200 empty MVT, gzip/identity with representation
ETags and Vary, immutable no-transform caching, 304, GET/HEAD and exact single
byte ranges are implemented. Invalid, unsatisfiable, zero-suffix and multipart
ranges return 416 with the archive length. Public CORS is credentialless; private
cookies/credentials are not forwarded. See the [reusable operator/developer
contract](../../../docs/development/PUBLIC-MAP-HOSTING.md).

Martin auto-publication is disabled; only `basemap`, `packed` and the synthetic
`public_fixture` function are named. The login inherits `maps_martin`, with
public SELECT/EXECUTE and no private schemas, writes or owner privileges. The
invoker SQL function is STABLE, reads a positive revision, reflects newly
committed data under a prepared plan, and rejects excess features/bytes without
truncating. Optional live fixture URLs use no-store. A bounded source-engineering
PMTiles v3 packer derives a 29-tile single-root fixture from verified W01 bytes;
the actual independent Martin reader checks every MBTiles and PMTiles tile hash.
This helper is neither a national archive writer nor a Python application.

### Actual evidence and checks

- Reusable command: `python3 scripts/publicmaps/probe.py`.
- [Canonical scoped proof](../../../evidence/P06/P06-W02/manifest.json).
- [Ten current native inventories and 67 HTTPS observations](../../../evidence/P06/hosting-runs/20261020T050556.756757Z/report.json).
- [Six current native database regression inventories](../../../evidence/P03/database-runs/20261020T050443.572077Z/report.json).
- [Current CI](../../../evidence/P03/ci-runs/20261020T050644.522968Z/report.json): seven Python methods, 54 top-level Go race methods, 54 HTTP contract observations, vet, integration compilation, module verification, generated types and locked browser build/contracts.

The native inventories verify read-only/private denial; current prepared-plan
revision reads; malformed/duplicate SQL arguments and feature-budget rejection;
the explicit catalogue and 58 native archive byte comparisons; trusted local TLS
and untrusted CA rejection; operator URLs/schema/TileJSON/conditional identity;
first/middle/end/open/suffix ranges and If-Range; every served XYZ tile decoded
against the W01 schema, empty-tile policy and one gzip decode; CORS/preflight and
private/error/write routes; actual Martin SQL response revisions; and bounded
outage/corruption handling while verified prior bytes remain available.

The PMTiles SHA-256 is
`ec452eb6535ce8eeb6f0fd44f3fc3d15c5761a1962a906745ac67a1a29e4d72a`;
the exact manifest/public revision is
`79b3d582bedf93d22aebcf3b80ae3939e035e3880b9857ec2814be0fa846e41c`.
Fixture containers, networks and database volume are labelled and removed;
unrelated existing resources are preserved. Only loopback HTTPS is published.
No active release/pointer or production application stack is changed.

### Failed attempts retained and corrected

The first unit fixture used macOS's symlinked temporary path, which the strict
snapshot-directory guard correctly rejected; the fixture now resolves its own
path. The [first full inventory](../../../evidence/P06/hosting-runs/20261020T045843.797975Z/report.json)
found Go's zero-suffix range behavior differed from the adopted contract. The
[second inventory](../../../evidence/P06/hosting-runs/20261020T045916.202060Z/report.json)
passed native database/archive assertions but Caddy's capability-bearing binary
could not start with every capability dropped; the existing foundation-compatible
NET_BIND_SERVICE capability fixes that startup boundary. The [third inventory](../../../evidence/P06/hosting-runs/20261020T050031.428533Z/report.json)
reached HTTPS but Docker's copy API could not export the certificate from tmpfs;
the public certificate is now read through exec, with no key exported. The
[first database regression](../../../evidence/P03/database-runs/20261020T050031.394921Z/report.json)
found the synthetic future-ledger probe collided with the new real migration 8;
all fault probes now use unique next-version IDs. The [fourth inventory](../../../evidence/P06/hosting-runs/20261020T050443.628141Z/report.json)
found a reversed range received 416 without total-length metadata from Go's
fallback. Explicit bounded validation now supplies consistent 416 responses for
all invalid forms. These failures remain separate from the current fresh pass;
no automatic test retries were enabled.

### Scope and next safe action

P06-W02 is local engineering acceptance only. Full P06-T003/T004/T006–T014/T020/
T032 procedures retain their original independent-renderer, complete asset-chain,
private-overlay, filter/client and integrated release preconditions; their
native assertions are supported here without marking whole scenarios passed.
The fixed fixture cannot establish actual India coverage/rights/admission,
national resources, public deployment, physical devices or production readiness.

Next: **P06-W03** local streets/dark styles, fonts/glyphs/sprites and attribution,
then **P06-W04** rendered map shell/controls/inspection. Login/session/private
integration remains deferred under maps-first priority. Source follow-up stays
parked; no new human action or whole-unit lessons file is due. Existing scoped
proof versions are retained when the two database-test catalogue/probe IDs are
refreshed with current native database/CI evidence; other prior behavior is reused
only in its unchanged scope.

[W02 final integrity checks](../../../evidence/P06/hosting-final-checks/20261020T050923.467105Z/report.json) retain current proof, plan, source, format and contract results. Product inventories are not repeated.

## P06-W03 locally verified — 20 October 2026

The local asset slice now supplies two matching streets/dark styles, three
unmodified pinned Noto fonts, OFL/provenance, three native glyph ranges,
original 1x/2x POI sprites, attribution and explicit unavailable DEM/imagery
capabilities. The owning plan/checklist/validation, maps-first schedule, shared
tile/test contracts, OG01's actual lessons and W01/W02/P02 font evidence were
read. OG03/OG04/OG06 remain open without whole-unit lessons files. Existing
application/identity/database/tile-server code, source originals, uploads,
previews and active-release state are preserved.

The new Go `cmd/maps-assets` snapshots an immutable bounded bundle before
listening and binds its identity to exact manifest bytes plus operator asset
and TileJSON URLs. It validates the complete declared style/font/source chain;
no private/catalogue/write/activation/arbitrary proxy routes exist. Public assets
have explicit MIME, immutable no-transform cache identity, ETag/304/HEAD and
credentialless CORS. The source-engineering builder performs no network calls
and never overwrites an output directory. The **1,190,538-byte** fixture bundle
reproduces byte-for-byte, including its manifest SHA-256
`fd65d9d85501e9181c1219410dc1b5206d27b9e00d4013d05903779db3f0bf0f`.

The reusable typed browser verifier checks every required local asset before
rendering, with capped streaming reads and a 20-second deadline. Missing or
corrupt assets identify the exact resource and can be restored through Retry;
renderer fallback cannot hide a missing file. MapLibre 6.15.0's locally inspected
font-face/grapheme path renders the reviewed Hindi `परीक्षण` and Kannada
`ಪರೀಕ್ಷೆ` fixtures from the declared font bytes. Latin uses the local native PBF
glyph range. `scripts/dev/maplibre-assets.mjs` keeps the renderer's ESM worker
and its shared module in Vite output, including subpath deployments. W04 can
reuse these helpers. This independent engineering page is not the W04 product
map shell. See [the developer/operator contract](../../../docs/development/MAP-ASSETS.md).

### Actual commands and evidence

- `python3 scripts/mapassets/probe.py`: [20/20 fresh root cells](../../../evidence/P06/assets-runs/20261020T052552.761380Z/report.json).
- `python3 scripts/mapassets/probe.py --base /maps-service/`: [20/20 fresh subpath cells](../../../evidence/P06/assets-runs/20261020T052753.604673Z/report.json).
- Each inventory also passes four native Go race methods, reproducible bundle
  comparison, **43 HTTPS observations**, exact served hashes/MIME/ETag/304/CORS,
  denied writes/credentials/paths and locked style/schema agreement. The current
  five browser projects cover Chromium, Firefox, WebKit and emulated Android/iOS;
  all retries are disabled and both full inventories have zero failures/skips.
- `python3 scripts/dev/ci.py`: [current CI](../../../evidence/P03/ci-runs/20261020T052751.772730Z/report.json) passes seven Python methods, **58 top-level Go race methods**, 54 HTTP contract observations, vet, integration compilation, module verification and locked typed client/build/contracts.
- [Visual review](../../../evidence/P06/assets-visual-review/20261020T052858.211908Z/report.json) inspected five exact screenshots across all five projects, covering both themes in the reviewed set: fixture scripts, POI symbols, dark/street contrast, attribution and narrow-layout controls are visible. Other screenshot assertions remain automated; no native-language-wide certification is inferred.
- [Canonical W03 proof](../../../evidence/P06/P06-W03/manifest.json) and [acceptance receipt](../../../evidence/P06/assets-acceptance/20261020T052946.523901Z/receipt.json) retain input/build/browser/source hashes, commands, artifacts, unchanged scenario/release state and all historical attempts.

### First failures and fixes

The [first attempt](../../../evidence/P06/assets-runs/20261020T051855.544549Z/report.json)
failed the locked style spec because font-face objects require an array. The
[second attempt](../../../evidence/P06/assets-runs/20261020T051935.642629Z/report.json)
retains a sandbox-denied Chromium launch; subsequent authorised local isolated
browser execution succeeded without weakening the browser sandbox. The
[third attempt](../../../evidence/P06/assets-runs/20261020T052036.604959Z/report.json)
exposed a missing ESM worker in Vite output; the reusable local module plugin
fixes the worker and shared-module chain. The
[fourth attempt](../../../evidence/P06/assets-runs/20261020T052143.412381Z/report.json)
rendered the map but hid the required city label behind a nearby POI/road;
explicit anchors/offsets now keep that label visible without disabling
collisions. Conditional multilingual lines also remove empty-name slashes.

The [fifth attempt](../../../evidence/P06/assets-runs/20261020T052307.627811Z/report.json)
reached correct labels but a generic `summary` test locator also matched the
attribution control; the test now names the rendered evidence summary exactly.
The [sixth incomplete full attempt](../../../evidence/P06/assets-runs/20261020T052428.246545Z/report.json)
passed style switching and restored the missing glyph, then read an unopened
evidence panel. The test now opens that panel through its rendered control.
All six original failures, screenshots/traces/console/network evidence remain
separate from the two current fresh full inventories. No automatic retry or
zero-test-green interpretation was used.

### Acceptance boundary and next action

P06-W03 is locally verified for the synthetic Hindi/Kannada/Latin fixture subset.
Full P06-T015/T016/T017 and the other primary scenarios retain their original
complete asset/private-actor/product/terrain preconditions and remain unpassed;
this work supplies their public asset/render/recovery assertions only. Coverage
of other scripts, unsupported codepoints, wider typography, physical devices,
actual India/source rights/admission, national capacity, operator deployment and
production remains open. The one-day localhost browser certificate exception
is fixture-only; it does not replace W02's trusted TLS evidence.

Next: **P06-W04 / OG09**, the product map shell, filters/inspector and ordinary
navigation/scale/coordinate/location controls/capabilities. Login/session and
private-overlay integration remain deferred under maps-first priority. Existing
native/source/database/identity/foundation evidence is reused only within its
unchanged input/behavior scope. No full scenario or whole-unit acceptance is
claimed, no new human input is required, and no whole-unit lessons file is due.

[W03 final integrity checks](../../../evidence/P06/assets-final-checks/20261020T053150.804450Z/report.json) retain current proof, plan, originals, contract, format and repository results. Passing product inventories were not repeated.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 24 to 21. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Complete hosting/assets original scenarios still need admitted real-source deployment, the private/second-origin product variants, broader script/typography and physical/operator acceptance. P06-W01–W03 retain their verified bounded public build/hosting/assets scope.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.

## 27 October 2026 — current archive determinism and density review

Read owner plan/checklist/validation, exact prerequisite engineering scope, OG01 lessons and CP-001/002/006/018/023/033. Reuse all eight existing archive inventories and independent seven-layer/zoom/dense127/128/129 oracles, with no duplicate test creation. Current Go dependency closure, inert input snapshots and owned process-group cancellation replace incomplete wrapper capture/teardown; preserve all first failures and owned native caps. Existing full tiny-archive probe should take2–5minutes after the browser runner finishes. `evidence/acceptance/session/20261027T053759.450866Z/basemap-completion-preflight.json` retains selection. Only complete procedures will receive receipts; rendered/independent-client/private actor preconditions and source/India/operator/full-unit gates are not inferred from bytes.

Current archive probe `evidence/P06/archive-runs/20261027T075945.870167Z/report.json` passes all eight inventories, both isolated ordinary builds, dense127/128 mandatory IDs and whole-candidate129/invalid-polygon refusal. Next reuse all four minimal independent MapLibre client asset journeys in five profiles (20 cases, expected1–3minutes), with all existing MIME/hash/CORS and native asset gates. Full Go closure/cancellation are recorded; no duplicate tests or new app source. `evidence/acceptance/session/20261027T053759.450866Z/assets-completion-preflight.json` records remaining actor/empty/dense/terrain preconditions.


## 27 October 2026 — final bounded nine-item continuation

Reviewed this owner plan/checklist/complete candidate validation and existing native/browser bodies, exact dependencies and OG01 lessons. CP-001/002/005/006/007/018/023/028/033 apply. Shared preflight `evidence/acceptance/session/20261027T053759.450866Z/final-nine-preflight.json` maps nine candidate procedures to existing assertions and exact small extensions. Run existing fixture owners serially, reuse current archived/graph bytes with complete hash checks, preserve all original browser paths/resource bounds/failures. This is supporting engineering only; Java/source/India/operator/physical/full-unit/production gates remain open.

First explicit-archive hosting attempt `evidence/P06/hosting-runs/20261027T084540.083544Z/report.json` failed before service startup because its existing binary-build loop reuses args for command fragments and shadowed the newly added parsed CLI value. Use a distinct options binding, retaining build commands, archive/hash gates and failure. CP-032 recurrence; this was fixture setup, not an application response failure.

First north/south browser attempt `evidence/P06/assets-runs/20261027T084715.503416Z/report.json` retained a harness disclosure error: after the original case closed Rendered evidence, innerText for its hidden pre was empty. Open the existing disclosure through its real control before reading current rendered evidence; retain all source/address/geometry/screen assertions and the four unrun cells. CP-010 recurrence, not an observed tile inversion.

Current hosting run `evidence/P06/hosting-runs/20261027T084606.313914Z/report.json` passes ten native inventories and67 HTTPS observations. Current independent asset addressing run `evidence/P06/assets-runs/20261027T084843.958337Z/report.json` passes allfive selected profiles without skip/flaky/unexpected. Exact source/command/hash/network/rendering proof supports only the six declared scenario procedures in the session reviews; deployed/private/source/whole-unit gates remain open. No new archive build, parse or physical test.


## Next100 batch01 review —27October2026

Read current owning plans/checklists/validation, actual OG01 prerequisite lessons and common pitfalls CP-001/002/005/006/007/009/010/012/013/014/018/023/033. The exact coverage/reuse/runtime selection is `evidence/acceptance/session/20261027T093122.960964Z/batch-01-preflight.json`. Existing public render/control/empty/dense/graphics assertions are reused and refreshed only where source closure changed; missing full-procedure variants remain pending. Historical sources/manifests are preserved before changes; no package, Java/source/operator/whole-unit or production promotion.


## 27 October next100 prior-manifest recovery

CP-002/005/006/013: existing native outage/corrupt-candidate inventory extended with explicit real Martin/public restart on unchanged prior manifest. Current hosting125540 passes ten groups; A PMTiles full/during-outage/afterrestart hashes identical, B startup refused. Reused unchanged075945 archive and exact-current independent-client09485240cells without another archive build/browser run. P06-T032 records only this public engineering procedure. Private/Java/source/national/operator/production acceptance remains open. Preflight/review under evidence/acceptance/session/20261027T093122.960964Z.


### Browser closeout preflight — 28 October2026
See `evidence/acceptance/session/20261027T093122.960964Z/wave-20-browser-closeout-preflight.json`. Existing suites are extended for distinct retained-asset, actual process restart and independent-origin semantic compatibility risks. Reuse exact075945 archive and verified retained font/sprite bytes. First192434 and passing192550 remain separate. Applicable CP-006/013/014/018/026/033. Java/source/operator/full-unit/production gates remain open.


### 28 October2026 — browser closeout result
Assets193219 passes existing native semantic/integrity inventory, every local asset HTTPS/hash/MIME/conditional/CORS and selected independent Chromium licensed-script/sprite streets/dark rendering. The two valid-checksum old glyph/sprite-reference candidates are rejected specifically by semantic style contract. P13-T003 covers asset-reference variant, not all schema migrations. First failures remain separate. Full commands/input/artifact hashes and review observations are retained in `evidence/acceptance/session/20261027T093122.960964Z`. CP-006/013/014/018/026/033 apply; Java/source/operator/physical/full-unit/production gates remain open. Final shared selection/runtime is `evidence/acceptance/session/20261027T093122.960964Z/final-closeout-preflight.json`.

###28October2026 — seam engineering coverage gap

Read owner plan/checklist/P06-T003, exact P02-W02/P04-W04/P03-W03 engineering
prerequisites, completed OG01 lessons and current pitfalls CP001/002/006/010/012/
014/018/026. Reuse the existing independently authored archive and decoded tiles:
road buffer equality already passes; corner source membership and one rendered
label already pass. Distinct missing contract: polygon buffers through a four-
tile corner, actual road/polygon visible pixels across seams, raw rendered label
placement count and requested adjacent byte identity. Extend the independent
MapLibre public geometry inspector and add one distinct journey, retaining all
original eight. Five profiles at root, expected75s, exact archive/source/config
and served-byte checks, no archive reimport/rebuild. Private-overlay actors are
not established by this independent public client, so P06-T003 remains open until
its complete precondition is met. Java code/config/runtime remains untouched.

First seam run `evidence/P06/independent-runs/20261028T030755.875458Z/report.json` retained. Native four-tile buffers and wire-byte checks passed; the polygon pixel oracle sampled12.981 exactly where the independently authored diagonal road crosses the vertical seam. Screenshot establishes painted road, not a polygon crack. Move only the authored polygon sample to12.986 and horizontal sample to77.6045 away from overlaid road/label geometry; keep exact pixel colors, consecutive coverage and buffer/ID/label-count assertions. CP001 applies; no renderer/style change.

Seam root selective run `evidence/P06/independent-runs/20261028T030904.757695Z/report.json` passes all5profiles, zero skips/flaky/unexpected. Existing archive+semantic hashes and actual four wire tile bytes agree; road/polygon buffers are128MVTunits, corner source coordinates agree, continuous61road columns/41land columns/31land rows and one placed corner label pass in streets/dark. New public geometry inspection runs on the shared independent-client idle path, so current affected controls/dense viewport/stress/graphics recovery need regression. Run the original eight plus seam journey across all5profiles at /maps-service/ (45cells, estimated150s); root seam is already current and not repeated. This is the explicit material expansion for shared idle/allocation/clearing and hosting risks, not promotion of Java/actor/source/production acceptance.

Final seam proof: root5cells `evidence/P06/independent-runs/20261028T030904.757695Z/report.json`; full subpath45cells `evidence/P06/independent-runs/20261028T031014.250175Z/report.json` (130.537s browser), zero failures/skips/flaky. Actual wire bytes/decoded source IDs/buffer coordinates plus streets/dark road+land pixels and unique placed corner label pass. Independent client original8journeys remain, including dense128membership, stress/cancellation, styles, credentials and graphics recovery. Product Go/Java unchanged by this seam slice. P06-T003 deliberately remains unchecked: independent public consumer cannot establish its private-overlay actor precondition. Scope receipt in the current delivery continuation; no count increase.

## 28 October 2026 — P06-T003 original fixture procedure review

Read owning plan/checklist/validation, current source, original procedure and
OG01 lessons; CP001/002/006/007/009/014/018apply. Reuse only exact-current
independent consumer50cells and archive bytes, with complete input/artifact
rehash. Existing public model assertions were reused for parser negatives; the
current A/B private fixture supplies the shared original fixture precondition.
No duplicate seam/client suite was added. Every original precondition/step/result
is mapped in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T044913.887822Z/reviews/P06-T003.json`.
The original fixture-only procedure is accepted; full product/Java/source/India/
deployed/whole-unit gates remain open. Public link opening under B is explicit
owned-fixture setup, not Java authentication. Final shared integrity and required
plan checks are recorded in the continuation final-checks.json.

## 28 October 2026 — separate local country preview engineering

Read owner plan/checklist/validation, exact P06-W01/W02/W03 dependencies and existing native/asset lessons; CP-001/002/006/018/023/026/028/033/041 apply. Existing publicmaps/releasetiles/regionalmap strict size/coverage caps cannot host country archives. Reuse their pinned Martin and local style/font/sprite bundle in a separate loopback-only Go adapter. Complete native archive QA now exports a sorted44-byte XYZ/hash index; the adapter verifies complete archive/index hashes before opening, binary-searches the disk index and bounds each credential-free native tile read/decode. Native bytes must match the independently decoded hash. Empty/invalid/mismatched/encoding/redirect/busy/replaced-source cases remain distinct, with safe correlated errors. It exposes no private catalogue, source files or write API. Local UI discloses omitted geometry and unfinished national routing/search/postal/terrain.

Three new HTTP/index contract methods pass under race; actual tiny Martin startup and native canary pass after retaining internal-network/startup and Docker logging failures. Lifecycle stop verifies exact process/resource ownership and retains bounded native logs. The sandbox initially denied process inspection; the authorized guarded stop succeeded with process permission. The first sandboxed Chromium launch failed before application assertions; this is an environment result, not a rendered India pass. Separate browser probe freezes local origin and requests actual new city tiles. Current13-gate CI passes. Exact preflight/results: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-preview-preflight.json` and `preview-native-logged/report.json`. Full country archive/browser QA awaits the current build; no national source/feature/production acceptance is inferred.

## 28 October 2026 — country viewer rendered engineering verified

Current full-source lifecycle `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-preview-final-start/report.json` starts only the owned loopback viewer8830 and capped nativeMartin8831. Exact archive/index/source QA is reused without rebuild. Corrected fixedworkerquery,4active/16pending bounded queue and three-font ordered glyph composition preserve immutable source/assets and safe correlated error logs. Country-specific presentation replaces synthetic attribution, fits the full footprint without maxBounds clamping and limits road/POI label density by zoom; the original fixture bundle/caps stay intact.

Extended existing glyph and HTTP contracts instead of duplicate suites: first-font byte priority/per-font ambiguity refusal and credential-free fixedpaths;6country/command methods pass under race in5.468s. Native independent glyph comparison passes all256Latin/186punctuation records. Existing rendered journey now waits for independently calculated cityXYZ responses and checks actual attribution; `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-final/report.json` passes in15.147s,29actual native tiles/25,450,382decoded bytes, no failedHTTP/pageerrors. Screenshots for India,Bengaluru,Mumbai,Kolkata,DarkIndia inspected. Four initial browser failures, rawfontdiagnosis, exactoldbinaries/web/source snapshots remain distinct. Native country archive itself is unchanged. CP010/012/013/018/023/026apply. Localbasemap only; nationalrouting/search/postal/terrain and all93original procedures remain unfinished.

### Final TypeScript/shared-gate correction — 28 October 2026

The first grouped CI run retained one TypeScript metadata-spread error: `evidence/P03/ci-runs/20261028T153224.643779Z/report.json`, gate11. All other12gates passed, including full Go race. Replace unknown metadata spread with explicit country/schema metadata. Only countryStyle.ts differs in the531-file source closure (exact count in effective report); affected repository guard/fullwebbuild and required contracts/doctor pass in shared-ci-web-retry. Effective13gate decisions/complete current hashes: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/shared-ci-effective.json`; no unchanged native/race full rerun. Current final rendered journey `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-typed-final/report.json` passes17.353s/29tiles with explicit final home readiness. The preceding viewer restart failed with unclassifiedOSError before commands; retain `country-preview-typed-final-start/report.json`. Both ports were free on inspection; a separate unchanged-source retry succeeds. Do not infer its exact cause. Full source lifecycle: `country-preview-typed-final-retry/report.json`. Existing map/source acceptance counts unchanged.


## 29 October 2026 — explicit malformed-filter procedure review

Read owning and participating plans/checklists/validation, exact P06 prerequisites, completed OG01 lessons and shared CP-001/002/006/007/018/023/033. Assertion/reuse/runtime review: `evidence/acceptance/maps93/filter-review-20261029T113101.377879Z/preflight.json`. Extend the existing isolated hostile-view variants for SQL-like/unknown-highway/state values and existing public HTTP query refusal for metadata API reads. One current root/subpath selected20+20browser matrix reuses the exact immutable archive; do not rerun country jobs or promote original preconditions until individually reviewed.

P06-T019 complete declared pinned-fixture procedure accepted at `evidence/P06/scenarios/P06-T019/manifest.json`. Exact review and bound proof: `evidence/acceptance/maps93/filter-review-20261029T113101.377879Z`. Current40public browser cells and16actual HTTPS query refusals pass;5fresh A/B actor browser cells/native current-authority checks and50exact-current independent-client prerequisite cells pass/reuse. The current archive revision is identical in all fixtures. First review-only default-Go404body assumption is retained; the service’s finite Not Found body passes the corrected retained-byte oracle without rerunning UI. Scoped active-core count351/507,156unfinished; currentMaps92,Java61,parkedlanguage3. No whole-unit, Java/source/deployed/production gate is promoted.


## Original18 procedure checkpoint — 30 October 2026

Targets owned here: **P06-T017**. Reviewed full original preconditions/steps/assertions and exact dependencies against current source and existing suites. Separately admitted DEM/terrain sample is absent; truthful unavailable UI is already covered. Full protected-actor/client variant also awaits scheduled Java composition.

Applicable shared pitfalls: CP-001/002/005/006/007/009/018/023/033/037; source roles and original procedures stay unchanged. Coverage/runtime preflight, first failures, exact commands/hashes, host resource snapshot and remaining criteria are retained in `evidence/acceptance/next18/20261030T040914.109098Z`. Heavy suites remain serial. Current measured host pressure (load above150 and approximately13GiBswap at the first snapshot;16GiBphysicalRAM) stopped further heavy execution; it is an environment observation, not proven causation for the earlier native readiness refusal. The cancelled fixture removed only exact owned resources and preserved all7pre-existingcontainers. No new original acceptance pass, whole-unit completion or lessons file is claimed.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P06-T017. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Original procedures completed: P06-T017. Exact user-approved local
Bengaluru DSM, current Go loader/guard/profile/HTTP, original-TIFF references and
8finalroot/subpathdesktop/Androidcells pass. Four actual m/ft forward/reverse
profiles/108samples match independent original-TIFF values and spherical
chainage/endpoints. Native source-use fences retain zero/no-data/outside/revoked
semantics. This is accepted local fixture/source-reference scope, not general
production/India/surveyed road-deck accuracy or Java login acceptance.

Actual source/quality review, exact commands/tool/input/artifact hashes and
complete criterion reviews: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z`. CP-001/002/005/006/007/009/012/018/023/033/040/042/043 apply. Existing fixture/oracles were
extended, not weakened; no alternate postal parse, duplicate upload, national
build or source-manifest production promotion occurred. Shared14CIgates are an
exact-current composite:73passingracepackages before the retained120stimeout,
only unfinishedreleasepool rerun, then four remaininggates.74testpackages and
20no-default-testpackages accounted. All first failures remain distinct.

Full work-package/unit/dependency/source/operator/identity/production gates stay
open. Do not create completion-only lessons before full unit acceptance.
