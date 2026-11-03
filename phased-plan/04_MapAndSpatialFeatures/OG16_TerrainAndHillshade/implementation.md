# OG16 — supporting implementation record

## 27 October 2026 — public controls and unavailable capability review

Inspect/reuse the existing two public coordinate/view-link journeys and model/native-asset prerequisites. Extend only missing rendered malformed URL variants, known-centre coordinate oracle, latitude scale and style persistence. Ten expected cases across five profiles at root; expected 2–4 minutes, one worker. CP-001/002/006/009/018/023/033 apply. `evidence/acceptance/session/20261027T053759.450866Z/public-controls-preflight.json` records per-row scope. Terrain/imagery/Java/private/whole-unit gates remain; no lessons file is due.

### 27 October 2026 — negative imagery navigation only

Read owner plan/checklist/validation, current tracker and completed OG01 lessons.
CP-001/002/006/009/010/012/014/018/023/026 apply. Reused existing satellite/hybrid
navigation cases, without new source or test duplication. All10cells across five
supported browser profiles passed at
`evidence/P06/map-runs/20261027T114324.409807Z/report.json`: truthful unavailable
notice, usable Streets fallback, no third-party source and no page errors.
P12-T008 is scoped to this negative capability procedure. Actual DEM-derived
terrain/hillshade, source admission and package acceptance remain open; neither
Streets nor Dark is terrain. No hardware or production result is inferred.


## 28 October2026 — scoped procedure status reconciliation
Read owner plan/checklist/validation, shared CP-006/007/018 and actual prerequisite limits. Only unavailable-satellite capability acceptance has started. DEM-derived terrain/hillshade implementation and P12-W02 acceptance remain unstarted/source-gated. No terrain generation, workload execution, whole-unit completion or new scenario promotion is claimed. The existing P12-T008 receipt required unit review status to move from planned to in_progress; work-package states, dependencies, completion dates and gates are unchanged. First failed75-check plan receipt is retained in `evidence/acceptance/session/20261027T093122.960964Z/closeout-attempts/20261027T195738Z`. Full historical byte audit and main execution validation already pass; reverse-dependency inspection isolates the policy-source rebind below to one canonical manifest. No runtime inputs or suites changed.

## 28 October2026 — isolated raster terrain engineering preflight

Read owning plan/checklist/validation, commonpitfalls CP001/002/006/018/023/040and actualOG01lessons. P12-W02original dependencies P04-W06/P06-W06andG-DEM-SOURCEare still open; only unmounted fixture engineering proceeds. Existing route elevation sampling covers different risk and is reused unchanged. New Go RGB/height-derived hillshade tile core will take a source sampler, preserve date/datum/model/resolution/attribution, refuse any no-data/outside sample atomically, bound native zoom and derive pixel centers globally for tile continuity. No actual DEM/admitted rendering/application capability is enabled by this work. Exact assertion mapping and source primary references: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/terrain-preflight.json`. Existing unavailable-terrain/imagery journeys stay intact.

## 28 October 2026 — unmounted DEM raster, RGB and hillshade engineering verified

P12-W02 source/dependency gates remain open. Go implements immutable north-first Float32 raster sampling, manifest/data hash checks, exact point/bilinear grid edges, no interpolation through voids, global XYZ pixel centers/halo, Mapbox RGB encoding and actual height-derived shading. It refuses missing coverage/voids/cancellation/changed releases/overzoom atomically. A read-only CLI seals new inactive PNG outputs with source/date/model/datum/resolution and quantization distinct from source accuracy. Seven renderer/raster contracts and one CLI contract pass under race; three independent COG conversion contracts pass using existing pinned Pillow12.3.0.

One bounded Copernicus GLO30 Bengaluru cell was acquired and retained as received_not_admitted (41,962,096bytes, SHA256a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02). Actual TIFF tags show WGS84 PixelIsPoint/3600² Float32/1arcsecond; datum is the product declaration, local epoch/fill provenance remains unverified. Conversion preserves original source, peaks122,798,080bytes within256MiB and takes4.622s. macOS rejected RLIMIT_DATA; failure retained, conversion measures peak after native load/each row and explicitly makes no OS reservation claim. Four actual adjacent DEM/hillshade tiles complete in2.367s including build; all262,144pixels independently match the original TIFF (DEM maxerror<0.05m quantization; shading byteerror0). This is a surface model, not surveyed road-deck height. It is not mounted or admitted, and proves no country terrain coverage.

A test initially used exact equality after floating multiply0.1; changed independent decoder to integer /10. Failure and passing retry retained. Primary product declaration/licence references and all source/conversion/pixel receipts: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/terrain-source-candidate` and `terrain-original-pixel-qa.json`. Shared13-gate CI passes. P12-T006/T007 and whole-unit acceptance remain unfinished; no completion-only lessons file is due.


## 30 October 2026 — existing DEM candidate and human-action clarification

Reviewed owning plan/checklist/validation and retained prerequisite limits, OG01 lessons and CP-006/018/037/040. The existing 28 October Bengaluru sample is present, with its original SHA-256 verified again; no new data acquisition/conversion/render test was needed. All-pixel conversion and 262,144 independently compared output pixels remain exact same-source conversion proof, not external surveyed accuracy or admission. Current publisher/product/mirror/licence documents were captured with URL/time/byte hashes. Exact local epoch and fill history, absent NoData declaration and source-use/quality review remain explicit. The initial continuation note incorrectly treated no admitted sample as no prepared candidate; corrected after inspecting this owner and retained evidence. No new user upload, purchase, credential or blanket quality approval is requested. Source/DEM actions and exact evidence: `evidence/acceptance/next18/20261030T040914.109098Z/dem-source-review/ACTIONS.md` and `review.json`. No P12-W02/P06-T017/P12-T002/P12-T006/T007 or whole-unit acceptance advances.


## 30 October 2026 — remaining Maps terrain transport/client work

The user assigns Java to another agent; this work changes only Go/TypeScript and
owned tests. Read owning plan/checklist/validation, OG01 observed lessons and
CP-001/002/006/009/012/013/018/023/032/033/040. Pre-implementation coverage/risk/
runtime selection is recorded at `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/preflight.json`.
Existing raster/RGB/halo/void/overzoom/cancellation tests and original-TIFF QA
are reused. Their conversion/source proof does not admit actual terrain.

Missing implementation: a bounded HTTP transport and rendered main-workspace
elevation controls. New transport checks current admission and immutable source
metadata before/after each response, bounds active rendering at two and total
pending requests at sixteen under a two-second deadline, rechecks queued work,
and refuses partial, cancelled, outside, stale or overzoom content. Source
capabilities are explicit and no-store; CORS never grants credentialed access.
Safe failures name operation/stage/correlation/duration/class without raw paths,
coordinates or arbitrary error text.

The optional same-origin client binds exact source/tile identity, omits credentials,
escapes attribution, respects native zoom and restores source layers after map
recreation. No elevation URL is enabled by default. The actual DEM candidate is
not mounted. The browser fixture uses owned analytic heights and an explicit
fixture-only source gate; it does not establish actual-source admission.

Retained first failures: Node/TS module-resolution mismatch, narrow MapLibre
callback type, wrapper import shadowing and correctly refused stale W01 default.
The existing model resolver hook and exact-current27OctoberW01report are reused;
no limits or hash checks are relaxed. The first actual hillshade pixels/HTTP
passed but auxiliary full-page3Dscreenshot exceeded6s; retain its trace/video.
Conditional renderer cleanup avoids redundant state updates; loaded elevation
status and bounded canvas capture now separate resource readiness from capture.
All command/source snapshots and subsequent results remain in the selected run
reports. P06-T017/P12-T002/P12-W02 and source/Java/full original gates stay open
until their complete assertions pass. No completion-only lessons file is due.


### Current verified terrain client result — 30 October 2026

Final frozen inputs pass Firefoxroot1case in17.336seconds and Chromiumsubpath1case
in45.566seconds. Readysource metadata, real height-derived renderedpixels,
separate3D/hillshadesourcemanagers, style restoration,z22ordinarycontrols while
DEMrequests never exceed14, automaticcurrentadmissionwithdrawal and Streets
recovery all pass. Firefox61/Chromiumnetwork requests and exact source/build/
HTTP/rawbrowser inventories remain in their reports. Inspect captured canvas
rather than treating checkboxes as rendering proof. The current source was
frozen before the finalruns; one earlier run correctly refused telemetry edits
made while it was executing. All failures are retained separately.

The HTTP/typedclient contracts and reusable commands are documented in
`docs/development/TERRAIN-TRANSPORT.md`. No new original procedure, actual-source
admission, Java path, whole-unit acceptance or production readiness is claimed.
Final shared CI and evidence reconciliation follow once after grouped changes.


### Final current-source cycle — 30 October 2026

Source review corrected the unconfigured-elevation status reset; old successes
remain historical. Final Firefoxroot1case17.325s: `evidence/P06/map-runs/20261030T120050.942778Z/report.json`. Final Chromium
subpath1case48.917s: `evidence/P06/map-runs/20261030T120142.024480Z/report.json`. SameactualHTTP/pixels/style/nativezoom/
withdrawal/recovery assertions pass; no skips/retries/flakes. Shared14gateCI
passes at `evidence/P03/ci-runs/20261030T120248.359747Z/report.json`. No actual DEM admission or Java activation.
Historical canonical evidence is preserved at `evidence/P13/regional-history/20261030T115728.968725Z/report.json`.

## Nine original Maps acceptance procedures — 1 November 2026

The user explicitly requires nine original procedures per delivery, superseding
the earlier flexible single-item delivery boundary. Current targets, complete
original preconditions/steps/assertions, exact dependency edges, before-ledger,
coverage gaps and runtime strategy are frozen in execution/CURRENT-BATCH.json.
Batch record: `evidence/acceptance/maps-nine/20261101T062328.772647Z/preflight.json`.
No count changes at this internal checkpoint. Original Java/source/operator/
deployment variants retain their actual gates, not blanket labels. Java is owned
by another agent; no Java source/configuration/library/service changes occur.

Read the relevant owner plan/checklist/original validation and current source,
OG01 actual completed lessons, shared automation/telemetry and applicable
CP-001/002/005/006/007/008/009/012/014/018/023/024/025/026/027/033/037/040.
Extend existing fixtures/test families; every added case covers a distinct missing
original assertion. Heavy native/browser suites stay serial. Group changes before
one current shared CI/native/browser verification cycle and one historical
preservation audit. All code/helper/test before copies are inert `.snapshot`.

The existing road native fixture now shares one new load/geometry/pool/revocation
case, one before/after actual test-only index comparison, and real scheduled
job success/failure clocks. Its standard enrichment/matching/template/authority
assertions and DB/process restart stay intact. The first attempt observes a
transient acquired pool connection during cancellation release; preserve it at
`evidence/P10/road-runs/20261101T063738.608897Z/report.json`. Wait up to1s for exact
zero acquired connections while retaining the four-connection maximum. The
complete retry `20261101T063816.671891Z/report.json` passes, including restart.
Freshness uses existing durable checkpoints rather than a duplicate scheduler.

Freshness browser preparation correctly refuses a changed external test-source
inventory. Fresh compiling the actual native roads binary yields the exact
executed SHAe78d71b3d82c0c14c6fc67dc0ce4753916e2fd97d3cab208d599e1c781472940;
only a non-owning release-pool test changed. Historical source snapshots and all
artifact checks remain intact. Restricted Chromium launch then fails before the
journey; normal macOS host launch passes one exact rendered freshness case.
These retries are separate from source/test failures and original acceptance.

Remaining internal checks cover independent client sparse/dense/style A/B
measurements and stale-context refusal; analytic DEM adjacent-pixel/void/native
zoom and actual rendered controls; real Nominatim country-code/product-polygon
disagreement with permitted endpoint selection; three real HTTP200canary faults
against native directions plus compatible rollback retaining acknowledged user
state. These do not admit actual sources, rate capacity or close whole units.

## Verified nine-procedure delivery — 1 November 2026

This owner's selected original procedures pass their complete declared local
criteria in the shared nine-procedure delivery. Canonical recording and full
criterion observations are at
`evidence/acceptance/maps-nine/20261101T062328.772647Z/reviews/`; raw/current
reports are named by `proof-registry.json`. Fresh current sharedCIpasses14gates
without retries. No component/test count is counted as an original procedure.

Final road proof `evidence/P10/road-runs/20261101T065823.041223Z/report.json`
adds actual private-document projection and25simultaneous revoke/read/write
clients, alongside24initial clients and dense4097vertex SQL work. Independent
GEOarea/cover, exact repeated MATCHoccurrences, complete metadata values/pages,
current owner/other/anonymous authority and unchanged canonical path/graph-error
oracles are frozen before the real test-only index and compared after it.
The standard road fixture and actual DB/process restart remain intact.

Country native disagreement, root/subpath endpoint journeys and all required
shared native strata pass in `evidence/P11/ui-runs/20261101T065610.245769Z/report.json`.
The first current-quality/UI source mismatch and subsequent wrong subpath test
URL remain failed, with original fixture/test bytes. Source nodes/way absent in
the older UI fixture are reused from existing authored quality fixtures, sorted
by typed entity ID, not substituted by weakening assertions or source admission.

Two exact terrain browser cases pass with all131,072adjacent pixel oracles,
void/no-partialPNG503, nativez15refusal, visible sourceprecision and rendered
terrain/hillshade/style/withdrawal recovery. The cancelled expensive per-pixel
reporting attempt and exact-label failure remain separate. Sparse/dense actual
client A/Band four-tile seam cases pass; measured wire22123bytes and decoded
76159bytes retain separate meanings. Old client proof is refused after actual
style/data changes; capacity_rated remainsfalse.

Three native-direction HTTP200faults are all vetoed; useful compatible native
rollback takes6000.461ms and preserves55actual user-table hashes/grants.
An older host hash correctly refused selective retention reuse, so the full
current native startup/retention/browser/object rollback ran. Later unrelated
road-test inventory changed: newly compiled Linux routing and composition test
executables exactly match those actually executed. Exact historical source
snapshots and both identity receipts are retained; no heavy execution is invented.

All437prior canonical closures pass with178historical path rebindings in435.456s
and607,654unique file hashes. Preserve that exact full audit and audit the nine
new canonical receipts plus changed metadata afterward; no unchanged full scan
or runtime rerun is needed. Full unit/work-package/source/operator/Java/rated/
soak/deployment/production gates stay open. No completion-only lessons file is
created. Java source/configuration/libraries/services remain untouched.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P12-T006. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Original procedures completed: P12-T006. Exact user-approved local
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
