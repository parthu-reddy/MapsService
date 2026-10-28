# OG09 — Public map experience implementation

**20 October 2026: P06-W04 public maps implementation slice verified. Full
P06-W04/OG09 acceptance remains in progress.** Next maps work is the independent
public-client slice of P06-W06 / OG27. Login/sessions and P06-W05 stay deferred.

The owning plan/checklist/validation, exact W02/W03 prerequisites and evidence,
maps-first schedule, shared architecture/tile/filter/view/location contracts and
automation rule were inspected. OG01's observed lessons were read. OG08 is not
closed and has no completed-unit lessons file. Current original sources, uploaded
data, earlier previews, inactive releases and scenario statuses are preserved.

## Implemented public slice

`apps/web/src/map/Workspace.tsx` is the actual React product workspace. An
operator-configured `VITE_PUBLIC_MAP_RELEASE` selects a versioned W03 asset index;
without it the existing unavailable-release screen remains in use. The shared
loader verifies the local assets before rendering. MapLibre requests are bounded
to the configured public asset/tile prefixes and omit account cookies. Worker
modules are bundled locally by the existing W03 helper. No Go service or identity
implementation changed. Current hosting still accepts bounded synthetic inputs.

Streets/Dark controls, road/POI visibility and whitelisted highway classes operate
on public presentation. Filter order is canonical, while immutable public tile
routes reject query/SQL/role/state/filter parameters. These controls are not ACLs.
State, PIN and private-area controls explain their unavailable prerequisites.
The map supports ordinary renderer navigation/compass/metric-scale controls,
finite longitude/latitude entry and picking, effective-view readout and UI z0–22.
Native detail ends at z14; viewport constraints can raise the requested z0 minimum.
Input precision is retained, including explicit handling of Mercator latitude limits.

Map clicks and a keyboard-accessible visible-feature list inspect actual rendered
MVT properties. Type-qualified string references distinguish node/way/relation
IDs, preserve large IDs and include the pinned public tile release. Missing
attributes stay unknown; unloaded features are not called deleted. View/filter
changes clear selection and lists, and inspection waits for the current idle
frame. Request generations reject superseded resource successes and failures.

Safe public view links include only validated centre/zoom/bearing/pitch/style and
public presentation filters. Unknown, duplicate, private and forged-role values
produce visible default-view feedback. Location is requested only through the
Locate button, uses bounded browser/application timers, has explicit adverse
states and stores no history. Sharing is paused after locating. Permission and
location faults leave manual browsing/coordinates usable.

## Current evidence

- [Canonical public-slice proof](../../../evidence/P06/P06-W04/manifest.json).
- [Fresh root inventory, 60/60](../../../evidence/P06/map-runs/20261020T081134.594333Z/report.json).
- [Fresh subpath inventory, 60/60](../../../evidence/P06/map-runs/20261020T081613.618109Z/report.json).
- [Foundation regression, 70/70](../../../evidence/P03/foundation-e2e/20261020T082037.137577Z/report.json).
- [Current CI](../../../evidence/P03/ci-runs/20261020T081018.956805Z/report.json).
- [Reviewed desktop/mobile images and limitations](../../../evidence/P06/map-visual-review/20261020T081903.767751Z/report.json).
- [Acceptance receipt and previous state](../../../evidence/P06/map-acceptance/20261020T082228.134518Z/receipt.json).

The two fresh public inventories each cover all twelve tests across Chromium,
Firefox, WebKit and Android/iOS emulation. Retries are off; failed and selective
runs remain separate. Each also passes six Go asset/public-hosting race methods,
five pure public-state methods, reproducible asset builds, locked style checks
and 47 retained HTTPS observations. Four explicit public query/role/injection
requests deny with HTTP 404. The real application uses actual Go edge, asset and
public servers plus an owned capped Martin and unchanged W01 archive. Platform
faults are labelled; the normal journeys use rendered controls without app state
injection. Local fixture TLS uses an explicit certificate exception.

CI validates the current first-party build/type/HTTP/module/race/contracts
boundary; its source inventory now hashes nested browser modules. The existing
foundation suite verifies that the unavailable-release, keyboard/retry and
account-outage paths still work at root and subpath. Sixty-four affected earlier
canonical proofs were versioned before narrowly refreshing their incidental
shared-client/CI inputs. Their unchanged Go/data/identity/native scope is reused,
not counted as new execution. Exact prior shared source bytes were recovered and
verified against pre-work accepted hashes. Original scenario outcomes did not change.

## Retained failed attempts and visual observation

The first builds exposed the locked renderer's missing ambient GeoJSON namespace
and its narrow Fetch credential declaration. Existing installed GeoJSON types
and an explicit compatibility adapter fixed compilation without changing locks.
Build diagnostic transcriptions are retained separately from raw browser runs.
The first browser attempt was sandbox-blocked before a test ran; the owned local
browser inventory subsequently ran with the required process access.

Early click inspection selected the previous view's bench immediately after a
coordinate jump. The map now clears stale selection, reports its updating state
and waits for idle before hit inspection. Current full inspector journeys pass.
Intermediate point-hitbox experiments, the incorrect compass accessible-name
assumption and the silent-timeout assertion that originally waited only seven
seconds are retained in `evidence/P06/map-runs/`; they are not fresh full passes.

One original Android full-page screenshot showed an updating map and cleared
selection after its assertions. It is retained, not used as ready-state visual
proof. The [supplemental same-build capture](../../../evidence/P06/map-visual-capture/20261020T081758.283Z/report.json)
used normal rendered actions, retained viewport/inspector images and recorded
before/after capture metrics with the ready status and selected lake preserved.
The transient did not reproduce; its cause remains unconfirmed. No extra full
inventory or physical-device result is inferred from that capture.

## Open acceptance and handoff

All nine complete OG09 scenarios retain their original pending status. Private
actors/ACLs, protected overlays, private-resource view links and complete
tile/feature/release races require later integration. Stable administrative/PIN
data and canonical detail/deletion APIs remain with their source/feature owners.
Gesture/browser matrix completion and the independent minimal client continue
under OG27; physical touch and broad accessibility remain under OG03/OG25.

No actual India coverage, data rights/admission, DEM/imagery, national capacity,
publication, deployment or production readiness is claimed. Existing source
follow-up remains parked; no new human request is introduced. The package and
owner remain `in_progress`, with a separately recorded verified public maps
slice. No whole-unit `mistakes_and_improvements.md` is due. See
[MAP-EXPERIENCE.md](../../../docs/development/MAP-EXPERIENCE.md) for reusable commands
and operator configuration.

[W04 maps-slice final integrity checks](../../../evidence/P06/map-final-checks/20261020T082445.782556Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.

[W04 maps-slice final integrity checks](../../../evidence/P06/map-final-checks/20261020T082532.831146Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J49/J50/J53/J56: public source IDs now follow the unchanged discovery schema and Go 19-digit decimal contract; frozen input filters, generated invalid views and decoded duplicate query keys are covered. Routing edge IDs retain their separate contract.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.

## Functional regional application continuation — 26 October 2026

Participating feature work is verified only within the nine-item local Bengaluru
batch. The normal Go server/ordinary workspace uses real regional source data,
exact pins and honest missing/unavailable states. Full original/source/India/device/
identity/operator/production and whole-unit gates remain open.

See OG07 implementation.md, `docs/development/REGIONAL-FUNCTIONAL-BATCH.md` and
`evidence/P13/regional-functional/20261026T081129.396771Z/report.json` for exact
commands, existing coverage/reuse, 12 native source canaries, four rendered
Chromium/Firefox root/subpath cells, restart/outage proof and retained failures.
Applied CP-001/002/006/009/012/013/018/023/026/027/028/030/031/033.


## Regional location visibility correction — 26 October 2026

User reported a fresh accepted location with no visible marker. Owned inside/east-outside sensor diagnostics reproduce it: the inside marker lies within the map; the outside marker is thousands of pixels beyond the viewport because maxBounds clamps the camera. The UI incorrectly says Location shown. No actual user coordinates are requested or recorded. Runtime diagnostics and retained restart attempts: `evidence/P13/runtime-restoration/20261026T162153.935039Z/`.

Coverage/reuse preflight (CP-001/002/006/009/013/018/038): inspected OG09 plan/checklist/validation, OG01 observed lessons, common pitfalls, mapexperience granted/fault tests, compatibility cancellation/revocation tests, location model, regional journey and HTTPS recorder. Existing tests prove marker existence and permission/privacy boundaries but do not prove the marker lies inside a bounded regional viewport. Add a separate small regional location journey for this distinct coverage boundary, reusing the existing pinned regional projects, fixture and verifier via --location. It checks a visible inside marker and four outside edges, no false shown status, no off-screen marker, manual browsing and sharing privacy. Preserve original tests and whole-unit gaps.

Planned checks: an unfixed Chromium reproduction, strict browser build and existing location model, then the new location journey in desktop Chromium/Firefox and three emulated device profiles, plus one ordinary regional Chromium journey after the shared recorder correction if needed. Expected 2–4 minutes excluding builds; no native/India import or broad Go regression is justified for a browser-only location change. Existing native/source binaries and sealed bundle are reused. The first restored HTTPS check preceded tunnel registration; the next hit the retained browser response-body recorder failure and unrelated workdashboard/model.go drift from the active dashboard reconciliation chat. Neither is reported as a passing full journey.

The first location journey attempts retained Chromium scroll/click stability deadlines at Locate or the map region (`20261026T163156.061823Z`, `20261026T163520.443605Z`, `20261026T164651.927523Z`). Cause remains unconfirmed; there is no change to product timeouts, forced clicks or visibility assertions. The focused regression now uses the existing focusable map region and standard button Enter activation, exercising rendered keyboard controls. It still requires the actual marker to be in the viewport and entirely within map geometry. Pointer journeys remain owned by the existing regional functional test.

The current browser build and location model pass; both local and HTTPS web directories receive asset files before an atomic index swap, retaining old hashed assets for already-open clients. Exact install hashes and the previous indexes are retained at `evidence/P13/runtime-restoration/20261026T162153.935039Z/web-location-install.json`. The earlier full HTTPS retry passed its product assertions but failed teardown because Chromium had evicted PBF response bodies. The shared recorder now captures actual binary PBFs before browser delivery (same existing fetch recorder as APIs) while keeping textual assets on the direct browser transport for WebKit charset. No MIME/hash/pin/credential assertion is removed.

The actual HTTPS keyboard retry `20261026T164941.579726Z` received the valid bootstrap body but exceeded the unchanged 5-second discovery deadline while decoding it (safe startup log elapsed 5746 ms); the unavailable-map fallback is retained. It does not verify the location contract. The local 8810 deployment has the exact same installed index/assets as the phone deployment. The verifier now labels --local receipts as loopback, records application/index/source-manifest hashes, and runs the same five-profile location selection locally. Public HTTPS health and a later focused HTTPS rendered observation remain separate; no timeout or required assertion is relaxed. This avoids multiplying the real tunnel dependency into every sensor-boundary check.

The full byte recorder produces 22–43 MB per location cell even though this test only asserts URL/storage privacy, bounds and marker rendering. The existing mapexperience suite already uses request/response metadata plus console/errors, screenshot/video/trace for that contract. The location test now reuses that observer pattern directly instead of the releasepool byte transport; it retains origin rejection, all request URLs/statuses, browser version, errors, console, failure traces/videos and ready-state screenshots. The ordinary regional journey remains on its complete binary/text byte, hash, pin and credential recorder. No product assertion, timeout or source fingerprint is reduced. This isolates the observer dependency and preserves the distinct immutable-byte verification in its existing owner.


## Verified regional location correction — 26 October 2026

An accepted one-shot fix is checked against the configured regional bounds before
creating a marker or moving the camera. Outside coverage, the UI gives an explicit
message and retains browsing; sharing stays paused. Inside coverage, the map is
focused/brought into view and its actual marker is visible. No user location was
collected. All original acceptance checkboxes and external gates remain unchanged.

Five current local browser profiles pass across two selective receipts:
`evidence/P13/phone-preview-checks/20261026T170248.095446Z/report.json` and
`evidence/P13/phone-preview-checks/20261026T170406.097653Z/report.json`.
Actual HTTPS iPhone emulation passes at `evidence/P13/phone-preview-checks/20261026T165923.457174Z/report.json`.
The full local Firefox regional map/search/routing journey, including exact pins,
bytes and recovery, passes at `evidence/P13/phone-preview-checks/20261026T170041.577057Z/report.json`.
Strict browser build, existing location model and contracts-check pass. Earlier
startup, recorder and pointer/idle timing failures are retained separately.
Source snapshots, runtime restoration and final receipt: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.
This is scoped browser engineering; physical Safari/GPS/VoiceOver, national/source,
private identity, operator, full original scenarios and production remain open.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 14 to 13. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Authenticated actor/ACL and protected-product integration, approved administrative/postal geography and the complete independent-client/physical-device original matrix remain open. Public regional map/source-detail/location composition is verified.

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

## 27 October 2026 — reviewed acceptance execution

P06-T024/T025 accepted through the full browser permission/fault procedures; platform fault injection is explicit, with no real-device sensor claim. See the canonical per-scenario manifests linked from validation and `evidence/acceptance/session/20261027T033159.374242Z/`.

Coverage preflight reused existing methods/helpers and source/proof closures; source HTTP replacement/recovery, CRS non-mutation, safe redirects, postal zero-length corner labels, rejected-graph reads, exact invalid-input hashes, whitespace PINs and cold DB-outage recovery extended their owning cases. CP-001/002/006/007/009/018/023/033 apply. Source tests passed 18/18 after retained first failures; current postal native/API/cache and browser inventories passed. The local browser runner now works without a preview tunnel. No whole-unit completion or lessons file is claimed.


## Next100 batch01 review —27October2026

Read current owning plans/checklists/validation, actual OG01 prerequisite lessons and common pitfalls CP-001/002/005/006/007/009/010/012/013/014/018/023/033. The exact coverage/reuse/runtime selection is `evidence/acceptance/session/20261027T093122.960964Z/batch-01-preflight.json`. Existing public render/control/empty/dense/graphics assertions are reused and refreshed only where source closure changed; missing full-procedure variants remain pending. Historical sources/manifests are preserved before changes; no package, Java/source/operator/whole-unit or production promotion.

## 28 October 2026 — P06-T026 original fixture procedure review

Read owning plan/checklist/validation, current source, original procedure and
OG01 lessons; CP001/002/006/007/009/014/018apply. Reuse only exact-current
independent consumer50cells and archive bytes, with complete input/artifact
rehash. Existing public model assertions were reused for parser negatives; the
current A/B private fixture supplies the shared original fixture precondition.
No duplicate seam/client suite was added. Every original precondition/step/result
is mapped in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T044913.887822Z/reviews/P06-T026.json`.
The original fixture-only procedure is accepted; full product/Java/source/India/
deployed/whole-unit gates remain open. Public link opening under B is explicit
owned-fixture setup, not Java authentication. Final shared integrity and required
plan checks are recorded in the continuation final-checks.json.
