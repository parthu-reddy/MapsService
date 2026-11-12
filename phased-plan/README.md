## Acceptance delivery progress — 12 November 2026

Delivered 19 original acceptance procedures on branch `feature/maps-group-a-b-acceptance`.
Total scoped passes advanced to **430/507** (91/168 delivery procedures, 77 remaining).
All 17 candidate batch targets in PR #5 and Issue #6 have passed verification and audit:
- P06-T018, P12-T002, P12-T003, P12-T004, P12-T029 (Rendered Maps Workflows)
- P09-T029, P14-T019, P15-T008, XC-T022 (Quota & Telemetry)
- P14-T004, P14-T017, P14-T018, P14-T021, P14-T023 (Builder, Load & Capacity)
- P15-T012, P15-T020, P15-T031 (Transport & Recovery)
- P15-T002, P15-T025 (Supply Chain Dossier & Accessibility)

The 61 remaining Java-dependent integration procedures (`java_combined`) remain formally
pending owner delivery and contracts under `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`.

## Saved-route edit and creation recovery verified — 3 November 2026

Completed independent Maps route denial recovery.401/403/404mutations now hide
private identity/name/annotations/reference/map immediately, even for malformed
or oversized error bodies. Exact edit method/path/body/key/ETag stays hidden only
for its original account until fresh session/current route checks and explicit
retry. Revision drift does not silently discard a possibly committed command.
Offline actor changes/sign-out drop it and fence late replies. Successful creation
retry receipts open via a validated current read; unresolved edits protect their
target. Receipt identity and safe finite transport errors are checked.

**60/60 selected browser cells** pass (10contracts×3browsers×root/subpath), including
4 new route cases. The current native PostGIS saved-path workflow passes denied
rename, current check, same-key/body/ETag recovery, one persisted revision/name
change and unchanged path JSON.16 area race methods,10native schema/workflow
cases,71client models and build/E2E compiler/contracts/doctor pass. The owned
workflow fixture composes the existing Maps write handler under its fixed test
principal; no default product or Java endpoint is mounted. First read-only fixture
refusal, Node syntax refusal and hidden-input expectation correction are retained.
Current native/component images reviewed; successful owned fixtures cleaned.

[Proof and remaining assertions](../evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Mapsoriginals remain. P12-T002/XC-T022 still require actual
Java-derived product and every original selection/representation variant. Other
work is not inferred finished. Java-owned components, source decisions, active
releases and deferred P13 timing are unchanged; production_ready=false. No new
human action or whole-unit completion-only lessons file is due.

## Metadata direct failure and hidden-owner recovery verified — 3 November 2026

Completed another independent Maps repair after the saved-area recovery work.
Denied metadata reads/writes and invalid current projections now hide private
fields immediately. Exact draft/pending-command bytes reopen only after fresh
same-account session/current-resource checks; offline actor replacement discards
old fields/commands. Committed record identity/revision is checked before retry
state is removed. Safe diagnostics cover failures and superseded access checks.

**36/36 selected browser cells** pass (6 contracts ×3 browsers ×root/subpath),
including2 new metadata cases and distinct saved-area controls. The existing
native PostGIS/metadata recovery case passes through the actual nested studio:
parent saved-area access is checked after each deliberate refusal, then metadata
access and the same-key/body PUT recover revision2.16 area race methods,8 native
DB/save cases,70 client models and current build/E2E compiler/contracts/doctor
pass. Fixed-principal native and mock component scopes are explicit; no Java
login claim. First failures and corrected missing-parent test steps are retained.
Successful owned fixtures/exports are cleaned and native result image reviewed.

[Proof and remaining assertions](../evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Mapsoriginals remain. P12-T002/XC-T022 still require actual
Java-derived product and every original representation/selection variant.
Original procedures, Java-owned components, source decisions, active releases
and deferred P13 timing are unchanged; production_ready=false. Other remaining
work is not inferred finished; no new human action or whole-unit lessons file.

## Saved-area direct failure and recovery verified — 3 November 2026

Fixed a reproduced Maps bug where a denied direct read removed the record but
left its loaded private draft visible. Direct read failures now clear draft,
selection and map geometry together. Wrong-resource responses are refused.
Denied uncertain saves keep only a hidden exact command for the original account;
a fresh session/current resource check precedes explicit same-command retry.
Account changes/sign-out discard the command, including offline gaps.

**48/48 selected browser cells** pass (8 contracts ×3 browsers ×root/subpath),
including4 new direct-failure/recovery contracts. The existing injected401native
PostGIS/browser recovery passes with exact draft/key and no-storage assertions;
16 area race methods,8 native DB/save cases,70 client models and current build/
E2E compilation/contracts/doctor pass. The native fixture supplies only its
existing fixed test principal; this is not Java login. First failures and explicit
safe-check recovery remain separate. Successful owned fixtures/exports are cleaned.

[Proof and remaining assertions](../evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Maps originals remain. P12-T002/XC-T022 still need the actual
Java-derived product boundary and every original feature/representation variant.
Other work is not inferred finished. Original procedures, Java-owned components,
source decisions, uploads, active releases and deferred P13 timing are unchanged;
production_ready=false. No whole-unit lessons file or new human action is due.

## Private-area refresh repair verified — 3 November 2026

Fixed an independently reproducible Maps bug: access checks could finish while
an overlay refresh was still pending. Refresh work now belongs to each account/
map lifecycle, coalesces the latest viewport, waits under the existing session
deadline and cancels retired requests. Unavailable access clears private sources
and fails validation; late replies cannot restore old account state. Selected
permitted revisions reconstruct once through style replacement.

**126/126 final browser cells** pass (21 contracts ×3 pinned browsers ×2 paths),
including4 new overlay fault contracts with actual source/pixel oracles and
explicit mock API transport. **70 client models**, current build/E2E compilation,
contracts-test/check and doctor pass. Unchanged native68-test evidence is reused
by full current input closure. A reproduced product failure, invalid input-drift
run and pre-final screenshot timing gap remain separately retained; the final
exact pixel image and overview were visually reviewed. Final owned servers and
successful exports are cleaned.

[Proof and remaining assertions](../evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md). No original procedure closed:
407/507scoped,68/168delivery and36Maps originals remain. P06-T027/T028/T029 still
need actual Java-derived product mounting and the complete original combined
actor/public-filter/postal/native-edit variants. Other remaining work is not
inferred finished. Java-owned components, source decisions, active releases and
deferred P13 timing are unchanged; production_ready=false.

## Route-save and heavy-operation protection verified — 3 November 2026

Completed two independent Maps implementation targets. SaveSelection now hides
uncertain saves during access loss, retries their exact command/key only for the
same account, clears old private fields/commands on switch or sign-out and fences
late acknowledgements. The opt-in Maps admission adapter reuses trusted
access.Identity and existing Controls for seven operation budgets, canonical
aliases, bounded authority resolution and safe failures. It remains unmounted
until the actual Java principal contract returns; test budgets are not a rating.

**102/102 browser cells** pass (17 contracts ×3 pinned browsers ×root/subpath),
including14 real MapLibre projection contracts and3 rendered save-form contracts
with explicit mock transport. **68 distinct Go race tests**, **67 client model
checks**, current web build/E2E typecheck, contracts-test/check and doctor pass.
First failures and selective retries are preserved. Final owned browser servers
and successful disposable exports are cleaned.

[Proof and remaining assertions](../evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md). No original procedure closed:
407/507 scoped passes,68/168 delivery complete and36 Maps originals remain.
P09-T029/P14-T019 still need adopted actual ingress/client policy and Java-derived
native quota/privacy acceptance; P12-T002 still needs every complete integrated
selection/style/reload variant. Java-owned components, source decisions, active
releases, production and deferred P13 timing remain unchanged. Independent Maps
work elsewhere is not inferred complete.

## Boundary lookup and real-map verification completed — 3 November 2026

Both requested independent Maps items are complete: shared product boundary
search/reverse/click composition over the existing at-point API, and actual
MapLibre cleanup/style/source/pixel verification.84browsercells and67distinct
modelchecks pass with current build/type/race/contract checks. API transport in
the browser remains explicitly mocked; native point/ACL proof is retained at its
own scope. [Completed handoff](../evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/HANDOFF.md).
P11-T007/P12-T002/XC-T022 full integration stays pending; originaldelta0,
407/507scoped,68/168delivery,36Mapsremaining. Whole units/production remain open.

## Independent private projections verified — 3 November 2026

Metadata inspection/drafts, saved routes, saved areas and road sections now use
existing private cleanup/current-resource checks and delayed-response fences.
48renderedcomponentcells and65distinctmodelchecks pass in their declared mocked
transport scope; no map renderer or Java authentication acceptance is claimed.
The current [handoff](../evidence/acceptance/maps-preintegration/20261103T120349.931197Z/HANDOFF.md)
preserves exact proof, first failures, cleanup, remaining original assertions
and next work. P12-T002/P12-T004/XC-T022 remain unfinished; originaldelta0,
407/507scoped,68/168delivery and36Mapsremaining. Whole units and production stay
unfinished. Do not repeat these checks unchanged or infer other Maps work done.

## P09-T030 completed — 3 November 2026

Original **P09-T030 passes in its bounded actual dated-source corpus scope**.
240 distinct cases:216short+8long+8dense+8unreachable,60perprofile,all6strata.
Zero reviewed source-legality/path-coverage failures. Retained original geometry,
access/direction, dimensional/conditional/barrier/turn-restriction guards and
source-complete negative components support the judgments. No current-world-law,
optimal-route or whole-India coverage certificate is asserted.

The dated Geofabrik publisher checksum/header and retained OSM/Geofabrik terms
support a new **local corpus-only source admission**. The broad original source
manifest and all serving/production gates remain unchanged. All prior engineering
reports and their narrower flags/failures remain immutable; this later review
composes exact unchanged observations, rather than relabelling their old status.

A real Go application admission queue exercise against the existing native graph
passes24requests:oneactive,up to7pending,zero failures,complete drain. The existing
pool protocol test now checks waiting cancellation and recovery under race checking.
This measures application admission, not internal Valhalla stages. Historical route
engine queue depths remain unknown. Native memory peak456900608bytes is below the
unchanged512MiB cap; every case/run is within the existing local10s/180s QA limits.
All latency/error populations are retained, including dense initial804.754ms and
four initial engine154distance-guard failures excluded from the accepted240.
Staging SLOs and national/rated capacity are not certified by native observations.

Canonical evidence: `evidence/P09/P09-T030/manifest.json` and
`evidence/P09/P09-T030/india-corpus-and-histograms.json`.
Owning run: `evidence/P09/routing-acceptance/20261103T111836.249238Z/CURRENT-RUN.json`.
Original accounting:407/507scoped,68/168delivery,36Mapsremain;delta+1.
Whole OG14 and broader production dependencies remain unfinished; no completion-only
unit lessons are due. P13 timing stays deferred; Java identity/gateway is untouched.

# Original implementation plan — feature and work folders

**Ownership update — 2 November 2026:** [Identity/gateway-only Java boundary](../docs/implementation-plan/18-IDENTITY-ONLY-JAVA-BOUNDARY.md). The user explicitly authorises this Maps agent to fix/test unrelated Java map-building code. Earlier blanket Java restrictions and the Java-owner-only disposition of JAVA-COUNTRY-01 are superseded. IdentityService/ApiGateway and shared authentication code/services remain with their owner at the end; source reviews and long validation retain their separate deferrals.

**Execution order update — 2 November 2026:** [Maps work first; long runs and Java at the end](../docs/implementation-plan/17-DEFERRED-LONG-RUNS-AND-JAVA.md). Finish independent non-Java Maps implementation and affected short checks first. Record observed delays; defer full load/stress/soak/capacity runs to final validation. Java integration and combined acceptance remain at the end with the Java owner. Deferred original assertions stay unfinished; no acceptance count or production gate changes.

**Current acceptance amendment — 27 October 2026:** [browser/mobile scope, deployment target and final Java ordering](../docs/implementation-plan/16-ACCEPTANCE-SCOPE-AND-DEPLOYMENT.md). Physical-device testing is outside active plan/acceptance.

**Current architecture amendment — 27 October 2026:** [Reuse existing Java IdentityService and ApiGateway](../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md). Duplicate account/provider/token/gateway construction is removed; remaining identity work is integration plus Maps permissions and combined acceptance. Historical evidence is retained. The maps-first runtime schedule and separate supplemental scope remain unchanged.

**Current reviewed continuation — 64 small jobs:** primary review integrated
60 bounded patch jobs with corrections, resolved source-ID/context-log findings,
verified configuration correspondence and retained already-covered location
policy. Current 43 model methods, eight Chromium/Firefox workspace cells at
root/subpath and shared CI/lifecycle/packaging pass. See PROGRESS.md and execution
`small_agent_64_integration` for scoped evidence and final canonical status.
No original/source/India/device/operator/production or whole-unit gate advances.


**Current continuation — selected source adapter and actual catalogue review:**
nine source boundaries/14 parts and 81 matching office records stage inactive,
with exact derived lineage and no held-source polygon parse. The catalogue
consumes complete actual graph-review proofs with current authority/admission
fences and exact restart recovery. Eleven postal/eighteen graph native inventories,
222 race methods, eight lifecycle and five packaging cases pass; first failures
and all 18 uploads remain preserved. See OG06/OG07/OG18, PROGRESS.md and execution
`postal_source_catalogue_review` for scope/final evidence. Source/national/India/
authenticated publisher/operator/device/production and whole-unit gates remain.


**Current continuation — combined search jobs and larger builds:** durable
Nominatim jobs and larger synthetic routing/tile/search workloads pass all 60
native inventories. Current 216-method Go race CI, eight lifecycle and five
packaging cases pass; first failures and exact-current reuse remain explicit.
The larger selections cover 269,400 routing elements, 257 tiles and 12,100 search
places. See OG06, PROGRESS.md and execution `native_search_scale_batch` / its
final-evidence key. Next inspect public postal/canonical feature composition;
actual regional/national/source/cartographic/publication/India/operator/device/
production/full original/whole-unit gates remain open. No upload is required.

**Current continuation — four-item native tile batch:** the existing Go job
runner adds fixed pinned Planetiler build/recovery/retry/decoded-output proof.
Eleven tile inventories, nine original Valhalla inventories and fresh 215-method
CI/eight lifecycle/five packaging gates pass. The user-requested cleanup preserves
1,103 exact generated-file copies while reclaiming their redundant storage, clears
the npm cache/eight old images and retains sources/evidence/previews. About 27 GiB
is free. See OG06, PROGRESS.md and execution `native_tile_jobs` / its final-evidence
key. Next: bounded search-index jobs; larger/national/source/operator/cartography/
publication/India/device/production/full original/whole-unit gates remain open.

**Current continuation — four-item regional engine batch:** the existing native
job harness shares one independently encoded connected grid and verified compiled
workers across measured build, actual native-kill recovery/integrity, native
deadline/quota refusal with strict retries, and independent east/north/diagonal
routes. Eleven native inventories pass in 53.452 s on 150,080 synthetic elements;
peak worker memory is 267,878,400 bytes under 768 MiB/one CPU. Shared 214-method CI,
eight lifecycle/five packaging cases are reused after exact-current checks. See
OG06, PROGRESS.md and execution `native_engine_regional_batch` /
`native_engine_regional_batch_final_evidence`. Next: tile/search job adapters in
batches of four ready items. Actual regional/national capacity, source/India,
operator/cartography/publication/device/production/full original/whole-unit gates
remain; no scenario status changes. The disk monitor is not a reservation.


**Current continuation — P04-W04/W05 bounded native engine jobs:** a separate
Go worker now builds inactive Valhalla attempts from verified regional inputs.
Actual native-child/cgroup kill, retained failed attempt, fresh-attempt rebuild,
completed-build/retry reuse, exact graph bytes, an independent 1,735 m route and
actual tiny-filesystem exhaustion pass. Nine native groups, 214 Go race methods,
eight lifecycle and five packaging gates pass. Peak is 55,750,656 bytes under
768 MiB/one CPU on the tiny synthetic network. Next: measured regional-size
builds, then native tile/search adapters. See OG06, PROGRESS.md and execution
`native_engine_jobs` / `native_engine_jobs_final_evidence`. All original statuses,
source/national/operator/cartography/publication/India/device/production/full
original/whole-unit gates remain; internal native stages are not resumed.

**Current continuation — P04-W04/W05 regional inactive PostGIS staging:** separate
Go/SQL candidates now retain atomic chunk checkpoints, actual killed-process
resume, fresh/retry identity and exact payload/geometry after DB restart. Seven
native/restart inventories, 120,002 regional features and actual Bengaluru checks
pass under 256 MiB/one CPU (121,151,488-byte peak). Six database inventories at
27 migrations, nine small OSM groups/20 commands, 207 race/eight lifecycle/five
packaging gates pass. See PROGRESS.md, OG06 and execution `osm_regional_staging`
for canonical/final status and retained first failures. Next: resumable native
engine jobs. Original small limits/scenario statuses and national/source/operator/
cartography/publication/India/device/production/whole-unit gates remain.

**Current continuation — P04-W04/W05 regional owned-feature projection:** the
Go worker now uses a disk coordinate index and checkpointed feature pass with
shared exact feature policy, read-only prepared inputs and combined budgets.
Seven preparation/seven projection inventories, 120,002 independent geometries,
actual feature-pass process kill/resume, Bengaluru subset and real ENOSPC pass.
Maximum worker peak is 88,104,960 bytes under 256 MiB/one CPU. Current small/shared/
canonical/final gates are linked by execution `osm_owned_projection` /
`osm_owned_projection_final_evidence`; see PROGRESS.md and OG06. Next: inactive
large DB staging and resumable engine jobs. National/source/operator admission,
cartography/publication/India/device/production/full original/whole-unit gates
remain open. No scenario status or original small store limit changes.


**Current continuation — P04-W04/W05 regional PBF streaming:** disk-backed
reference-complete PBF build inputs now retain exact source/manifest/policy and
resume after actual process kill. Seven native groups, a 120,002-element regional
fixture, actual Bengaluru subset, measured 256 MiB/one-CPU worker, real ENOSPC,
nine original OSM native groups/20 commands and current CI/lifecycle/packaging
pass. Original small store/source/scenario scope is unchanged. Canonical/final
status: execution `osm_pbf_stream_preparation` /
`osm_pbf_stream_preparation_final_evidence`; see PROGRESS.md and OG06. Next:
large owned-feature projection/staging and native build jobs. National source
admission/operator gate, coastline/cartography, engine builds/publication and
India/device/production/full original/whole-unit acceptance remain open.


**Current continuation — P04-W04 actual PBF format adapter:** Go preparation
now accepts bounded actual PBF, retains original/derived-parent lineage and
reuses the existing reference/projection/inactive store. Nine native inventories/
20 commands, independent synthetic XML/PBF and actual Bengaluru subset, safe
diagnostics and current 196-method CI/eight lifecycle/five packaging gates pass.
Originals/scenario states/admission/budgets remain unchanged. National PBF
streaming/import, measured large-build jobs and source/India/operator/production/
whole-unit acceptance remain open. See PROGRESS.md, OG06 and execution
`osm_pbf_preparation` / `osm_pbf_preparation_final_evidence` for current closure.

**Current continuation — P13-W03 configured public startup:** the normal Go host
reconstructs durable synthetic publication and serves the ordinary browser build
through runtime discovery. Actual startup/refusal/restart, rendered discovery
retry, four native Chromium/Firefox root/subpath journeys, 380 credential-free
public requests and required affected/shared gates pass. Production mode refuses;
source/India, postal/private/identity/distributed/operator/device/full original/
whole-unit gates remain open. Canonical/final status: execution `release_startup`
/ `release_startup_final_evidence`; see PROGRESS.md and OG07. Exact dependencies
and all original scenario states remain unchanged.


**Current continuation — P13-W04 native graph upgrade:** two actual tiny
engine-built graphs feed verified native catalogues and exact graph/profile
descriptors to the existing review queue. Explicit compatible curved split,
realignment refusal/quarantine, private-draft correction and exact history after
DB/process restart and physical G1 retirement pass. All 17 native groups and
current 192-method CI/eight lifecycle/five packaging gates pass. First failures
remain separate. Canonical/final status is linked by `native_graph_upgrade` /
`native_graph_upgrade_final_evidence` in execution state. General enumeration,
source admission/old-engine replay, product/identity/distributed/operator/device/
production/full original/whole-unit gates remain open; see PROGRESS.md and OG07.



**Current continuation — OG19 complete history restart recovery:** four existing
Chromium/Firefox root/subpath pagination journeys and owning native checks pass.
Each owned fixture recovers all 44 records/86 revisions/46 pages after actual
database/process restart, including oldest pages with current record/section/road
grants. Runtime/UI/deadlines are unchanged; first launch failure remains separate.
Canonical/final/shared-gate status is linked by execution `road_history_recovery`
/ `road_history_recovery_final_evidence`; see PROGRESS.md and OG19. Next inspect
broader native catalogue/correction/product integration. Post-restart rendered
UI, full original/source/India/operator/device/identity/production/whole-unit
gates remain open; further source/corpus/language remains deferred.


**Current continuation — P13-W03 / OG07 live native workspace:** four
Chromium/Firefox root/subpath journeys render actual tiny Martin/assets,
Nominatim/PostGIS search/detail and profile-certified Valhalla directions under
one immutable pin. Scoped native/browser and required CI/lifecycle/packaging pass;
98 reviewed source continuations preserve 150 original proofs and all original
scenario states. Canonical/final status is linked by `release_workspace_live` /
`release_workspace_live_final_evidence` in execution state. Application runtime
and default activation are unchanged. Next inspect oldest history-page restart
recovery and broader native catalogue/correction work. Source/India, postal/
private/identity/distributed/operator/device/production/whole-unit gates remain
open; source/corpus/language stays deferred.


## Current continuation — graph proof source reconciliation (25 October 2026)

The current graph-adapter correction and live native graph/tile/search composition
retain their bounded verification. Historical source reconciliation now records
534 stale references across 98 proofs, preserving 150 original manifests and
exact prior bytes/commands/scope. Independent final integrity status is linked
from execution `release_graph_integrity`; see PROGRESS.md and OG07's existing
implementation record. No historical runtime/browser/scenario result is promoted.
The next product seam is live three-adapter rendering through the opt-in workspace.
The earlier planning-guard timeout, default activation, source/India/identity/
distributed/operator/device/production and whole-unit gates remain open.

## Current checkpoint — opt-in release-pinned public workspace verified (25 October 2026)

The main public map, search/detail and directions now share one immutable release
client. Style changes and map retries retain its pin; expiry requires explicit
reload and recreates the workspace. Native bootstrap returns exact pinned asset
and TileJSON URLs; existing hashes/MIME, domain validation, budgets and credential
omission remain enforced. Safe failure logging retains correlation and duration.

Eight Chromium/Firefox root/subpath workspace journeys, 676 credential-free
public requests, four existing standalone Chromium journeys, 22 models, native
tile/bootstrap inventories, the existing style/retry check and current 183-method
Go race CI/eight lifecycle/five packaging gates pass. Failed fixture, recorder,
sandbox and action attempts remain separate. Canonical/final status is linked by
`release_workspace` / `release_workspace_final_evidence` in execution state.

Browser resources are synthetic with retained native search/directions replay;
the native tile/bootstrap proof is separate. Next: combined live native graph/
tile/search composition through the opt-in workspace using exact admitted
descriptors. Default activation, postal/private composition, identity/session,
distributed recovery, original/source/India/operator/device/production and
whole-unit acceptance remain open. Further source/corpus/language stays deferred.

## P13-W03 live release-context readiness — 25 October 2026

New contexts re-probe the exact graph/tile/search set within one chain deadline,
then recheck admission/review generation and active publication. Backend outages,
revocation/re-admission, publication changes and cancellation cannot issue partial
or fallback pins. Probes remain counted during drain; safe correlated diagnostics
distinguish outages from observed changes. Ten fault cases, separate deadline/drain
barriers, actual G1/G2 chains with controlled transport outage/recovery, four
existing Chromium root/subpath checks, 183 Go race methods, eight lifecycle and
five packaging gates pass. See the owning implementation record and execution
`release_readiness` / `release_readiness_final_evidence` for canonical/final status.
Point-in-time readiness does not complete main-product composition/mounting or
full original/source/India/distributed/operator/device/production acceptance.


## Current continuation — public release tile transport (25 October 2026)

P13-W03 native tile/archive/asset transport now survives release composition:
identity/gzip, release validators, HEAD/304, public CORS/preflight and bounded
single-range/If-Range. Three native adapter inventories/17 affected race methods,
four selected Chromium root/subpath client checks and current 180-method Go race
CI/eight lifecycle/five packaging gates pass. The first launch failure and
unchanged host retries remain separate. Canonical recording preserves 96 prior
proof versions; execution `release_transport` / `release_transport_final_evidence`
links current scoped/final status. See OG07's implementation record. Main product
composition/readiness, source/India/distributed/device/operator/full-original/
production and whole-unit gates remain open. Identity/session and further
source/corpus/language remain deferred; the supplement remains inactive.


**Current continuation — continuous curved road-binding review verified (25 October):**
complete clipped-polyline compatibility rejects shortcuts/interior changes and
gaps while retaining point/partial/reverse/closed and equivalent subdivision.
All 27 native road inventories/actual restart, safe telemetry, current CI,
lifecycle and packaging pass with exact-current domain/workflow reuse. Canonical
recording preserves 98 predecessor versions; final status is linked from execution
state. [Progress](../PROGRESS.md) and [OG22](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain first failures, separate retries, concurrency isolation and scope. Synthetic
graph aliases do not establish a built engine upgrade or full original/source/
India/device/operator/production acceptance. Identity/session remains deferred.


**Current continuation — template-aware road transfer/correction verified (25 October):**
exact immutable template/value pins and current subject/road/template admission
before replay pass the extended owning native inventory, four retirement/write
lock orders, real restart and current shared-area/schema/telemetry/workflow/CI/
lifecycle/packaging gates. Canonical recording passes with 101 preserved predecessor
continuations; the first browser launch failure remains separate. Final integrity
status is linked from execution state. [Progress](../PROGRESS.md) and
[OG22](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain evidence, coverage/reuse and limitations. Oldest-page recovery, native
correction/catalogue breadth, product wiring and full original/source/India/device/
operator/production remain open; identity/session stays deferred.

**Current continuation — routing-template HTTP/rendered verification passes:**
18 selected browser checks, owning native/restart, safe telemetry and current
scoped CI/lifecycle/packaging pass after about 18 GB of verified cleanup. The
corrected wrapper reuses eight command slots with no child runtime execution.
[Progress](../PROGRESS.md) and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain current scope, hashes, first failures, extra resume executions and
canonical/final status. Product/full original/authenticated/source/India/device/
operator/production and whole-unit acceptance remain open; identity/session stays deferred.


**Current continuation — routing-template HTTP/rendered integration, capacity gate open:**
routing-owned HTTP/shared schema controls, 18 selected browser checks, owning
native/restart, exact response capture and safe telemetry/workflow gates pass.
Lifecycle refuses the unchanged 5 GB free-space requirement before CI. About
4.83 GB remains after narrow cleanup; CI/packaging/canonical/final recording stay
pending. [Progress](../PROGRESS.md) and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain the exact resume command, failures and current read-only storage review.
Earlier accepted checkpoints below retain historical scope; product/original/
identity/source/India/device/operator/production and whole-unit acceptance remain open.


**Current continuation — routing-template domain foundation verified:** routing-owned
immutable private definitions, exact record/history/publication/enrichment pins,
current-grant/retirement admission before receipt replay and four real PostgreSQL
create/replace serialization cases pass. Owning 25 native inventories/restart,
current scoped database/domain/workflow/telemetry/CI/lifecycle/packaging gates pass.
[Progress](../PROGRESS.md) and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain hashes, failures, reuse, runtime and narrow cache cleanup. Canonical/final
status is linked from execution state. Next is routing-template HTTP/rendered
schema-builder integration; those controls remain disabled. Full original/product/
authenticated/source/India/device/operator/production and whole-unit gates stay open.


**Current continuation — road response capture verified:** 12 selected Chromium/
Firefox root/subpath road executions capture 580/580 responses with exact raw
text/byte-count/SHA-256, independent no-store headers and zero missing/extra/
failed copies or page errors. Recorder fault contracts and owning native/restart
gates pass; runtime sources and existing deadlines stay unchanged. Nested resume
candidates are independently validated; current wrappers reuse verified child
proofs. Historical gaps/failures remain retained and timeout follow-up is deferred
unless it recurs. Canonical/final status is linked from execution state. Next main
work: routing-template ownership/admission; full original/product/source/device/
operator/production gates remain open.

**Previous continuation — user-requested unchanged Chromium pagination rerun passes:**
six selected road browser executions and owning native/restart pass at root/subpath
in 210.831 seconds. Current Firefox/scoped prerequisites are reused only with exact
hashes. Both selected desktop engine gates now pass: 12 road plus four existing
workflow executions. Test/runtime bytes, assertions and deadlines stay unchanged;
prior failures and unconfirmed cause remain recorded. [Progress](../PROGRESS.md) and
[OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain receipt/final integrity links and limits. Next: routing-template ownership/
admission. Other browser/device/full original/product/source/production gates stay open.

**Current continuation — P10-W03 / OG19 rendered pagination (selected Firefox):**
six root/subpath road executions and four fresh workflow checks pass, with owning
native/restart, safe telemetry and exact-current scoped regression reuse. Real UI
creates 21 records/21 revisions and verifies exact pages/cursors/history while
preserving drafts. Runtime sources are unchanged. Chromium remains open after
retained failures in existing readiness/capture/journey bounds; no original gate
is reduced. [Progress](../PROGRESS.md) and
[OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain all failed attempts, timing/budget decisions, hashes and canonical/final
references. Next: retained Chromium scope, then routing templates. Full original/
product/authenticated/source/India/device/operator/production gates remain open.

**Current continuation — P10-W03 / OG19 bounded native pagination:** exact
19/20/21 record/history boundaries, cursors, hidden-row filtering and current
grants/catalogue/section guards pass. Three prepared negative cursors are applied.
Owning native/existing restart, current CI/lifecycle/packaging pass; unchanged
prerequisites/workflow evidence reused by exact hashes. Application sources remain
unchanged. [Progress](../PROGRESS.md) and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain commands, runtime, evidence and limits. Rendered next/older-page checks,
routing templates and full original/product/authenticated/source/India/device/
operator/production acceptance remain open.

**Current continuation — P10-W03 / OG19, selected Chromium/Firefox stale-editor comparison:**
eight root/subpath browser executions and native/restart pass, with fresh safe
telemetry and strict exact-current regression reuse. Compare preserves the local
draft/original ETag; only explicit reload/reapply commits the next revision.
Runtime sources are unchanged. The requested Chromium rerun passes; earlier
failures are retained. Unexecuted projects/full matrix and original gates remain open. [Progress](../PROGRESS.md) and the
[OG19 record](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain failures, commands, timing and canonical/final integrity references.

**Current continuation — P10-W03 / OG19 mutation/revoke serialization:** 30 native
cases observe both real PostgreSQL lock orders for editor actions versus current
section revision and section/road/record grants. Zero-effect denials, one exact
write and post-change receipt/fresh-command refusal pass. Application runtime
sources are unchanged. Owning native/restart, current CI/lifecycle/packaging gates
pass; exact-current prerequisites and workflow browser reports are reused.
[Progress](../PROGRESS.md) and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain scope, coverage/reuse, hashes, timing and canonical/final status links.
Next is bounded pagination, explicit stale comparison and routing templates. Full
original/authenticated/source/India/device/operator/production acceptance stays open.

**Current continuation — P10-W03 / OG19, road listing runtime verified:** parent
and child authority now share one database transaction/connection. One/two-connection
concurrent/cancel-recovery native tests, four selected road and four existing
workflow browser executions, owning native/restart, telemetry and current
CI/lifecycle/packaging gates pass. [Progress](../PROGRESS.md) and the
[OG19 record](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain failures, hashes, timing and final evidence links. Next is section mutation/
revoke barriers, bounded pagination, stale comparison and routing-template ownership.
Full original/authenticated/source/India/device/operator/production gates stay open.
Earlier full browser matrices below retain their original scope.

**Local architecture correction — 24 October:** new local PostGIS fixtures now
use the immutable native ARM64 image. Selected native/Chromium/lifecycle/current
CI/packaging compatibility and canonical recording pass. The final integrity
report is linked by `native_postgis_final_evidence` in execution state and
[OG03](01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md).
The earlier browser matrices below retain their original configuration and scope.

**Active continuation — P10-W03 / OG19, bounded runtime verified:** road metadata
authoring and safe correlated failure logs pass 80 road, 90 area and four workflow
browser checks, owning native/restart and current scoped regressions. Canonical recording passes; the final integrity report is linked from execution state. Product routes stay unmounted; full original,
source/India, authenticated/device and production acceptance remain open.
Next breadth is single-transaction listing/concurrency, authority barriers,
pagination, stale comparison and routing-template ownership. See [progress](../PROGRESS.md)
and [OG19](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).
The verified counts below retain their earlier historical evidence and scope.

**Current execution priority — 24 October 2026:** [Core maps first; login and sessions last](../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
Use the tracker `maps_first_execution` policy for maps implementation slices.
The exact dependencies below remain full completion/acceptance gates; identity
integration is deferred until core maps implementation finishes. Preserve existing
OG05 evidence. P11-W04 English fixture and P11-W05 maps UI slices are verified.
P08-W03 editor/resource, W04 canonical revision, W05 saved-editor and W06
maps-only acceptance slices are verified. W06 has 650 current browser cells and
required native/CI/regression evidence. P10-W01 / OG19 metadata/template maps contracts and spatial-owned private
snapshots are verified, with nine native inventories/restart and current required
regressions. P10-W02 / OG20 road identity/binding domain engineering is verified with seven contract methods, nine native inventories/restart and current required regressions. P10-W03 / OG19 metadata editor/history/publication maps engineering is verified with 70 metadata and 650 affected browser cells, fourteen native inventories/restart and current required regressions. P10-W04 / OG21 saved-route domain engineering is verified with twelve native inventories/restart and current required regressions. P10-W05 / OG22 permitted metadata enrichment and generic inspection maps engineering is verified with 740 current browser cells and required native regressions. P10-W06 / OG22 reviewed graph changes and metadata transfer maps engineering is verified. P10-W07 / OG23 typed routing-control maps engineering is verified with ten native inventories/restart, thirteen pinned-engine cases and current required regressions. P12-W01 / OG24 integrated maps workflows and safe view links are verified with 810 current browser cells and current required CI/native gates. P12-W03 / OG17 bounded analysis maps/API engineering is now verified. P12-W04 / OG18 catalogue/preview/release/job domain engineering is verified with 15 native inventories, 15 TLS observations/restart and current required regressions. P12-W05 / OG25 client compatibility maps engineering is verified with 920 current browser checks and required native/CI/lifecycle/packaging gates. P13-W01 / OG07 compatible release-set domain engineering is verified with 16 native inventories/restart and current required regressions. P13-W03 pool/client engineering and P13-W04 graph-upgrade queue engineering are verified in scope. P13-W05 bounded upgrade tests are verified; the bounded native catalogue/fraction bridge and rendered explicit selector are verified, with 60 selector plus 920 shared browser executions; bounded native one-way/missing-selected-opposite/closed-loop breadth now passes 25 road inventories/restart, 175 shared Go race methods and independent legacy/bounds checks; P10-W04 live native creation/path-replacement/annotation/history now has 104 current browser executions and actual restart recovery; P10-W05 calculated-route native-road/current saved-note inspection now has 20 affected plus four workflow browser executions, current native/restart and CI/lifecycle/packaging proof; its persisted saved-path public-road composition now has 20 affected plus four workflow browser checks, current authority/native/restart and CI/lifecycle/packaging proof with separate public-road/private-note panels; explicit current map-section point/interval/ordered/whole-road inspection now has 60 selector plus 20 affected route and four workflow executions, current native/restart and CI/lifecycle/packaging proof; P10-W03 / OG19 live road-section metadata authoring now has 80 road, 90 area and four workflow browser checks with current scoped native/CI proof; next is the remaining road-authoring breadth listed above; P13-W02 remains source-admission-gated; P12-W02 and actual elevation remain source/DEM-gated. General graph enumeration, single-closed-edge browser support, downstream product composition and full original assertions remain open. P08-W01/W02 remain verified in scope;
physical-device, authenticated/session and full original acceptance remain open. Source/corpus and further language work stay parked.
P09-W01 is locally verified on tiny inactive candidates: eight native inventories,
five ordinary graph race methods, current CI (76 Go methods), eight lifecycle and
five packaging cases pass. Readiness verifies native graph/canary endpoints;
full source/profile/route-chain/production acceptance remains open.
P07-W06 has a verified unmounted maps/domain slice; full authenticated acceptance remains open.
P07-W04 has 80 fresh explorer, 120 map and 70 foundation browser cells; W05
actual-source review waits on P04-W06. Full OG11/source/scenario gates stay open.
P06-W06 has a verified independent public slice with 80 fresh root/subpath browser
cells; its full private/device/source/release acceptance remains open. P06-W01/W02/W03
have locally verified synthetic archive/public-hosting/local-asset evidence.


**State:** main-plan implementation in progress. P00 / OG01 is locally verified with 16 passing contract-review cases; P01 / OG02 source-intake W01 is verified; actual-source gates remain open. P04-W01–W05 / OG06 pass nine acquired-object, ten postal-domain/coverage, eleven quality/quarantine/review, eight OSM preparation and ten acquired-GeoJSON job native cases on tiny synthetic inputs. W06 stays blocked by source admission/P01-W05; P05-W01–W04 / OG05 are locally verified: W01 has seven native provider cases and twenty rendered root/subpath identity cells; W02 has ten actual BFF/PostGIS permission cases; W03 has thirteen shared representation/worker cases and current affected native regressions. W04 has ten native transactional audit/outbox/retry/control inventories and twenty fresh rendered identity cells; P05-W05 is now locally verified with five native recovery inventories, ten synthetic rendered recovery cells, twenty fresh identity cells and seventy fresh foundation cells. Product adapters/full scenarios and whole-unit acceptance stay open; P06-W01 / OG08 now passes eight native archive inventories, including seven layers, exact IDs/geometry/zooms, reproducible builds and dense-limit rejection; P06-W02 now passes ten native public-hosting inventories and 67 HTTPS observations; P06-W03 now passes four native Go methods and 40 fresh root/subpath rendered asset cells, including local Hindi/Kannada labels and resource recovery. P06-W04 now has a verified public maps slice with 120 fresh map cells; full W04/OG09 acceptance stays open. P06-W06 now has a verified independent public-client slice with 80 fresh browser cells; full W06/OG27 acceptance remains open. P07-W01 postal domain APIs now pass nine native inventories and 36 HTTPS responses on tiny synthetic inputs; P07-W02 now passes eight native graph inventories and 28 topology fixtures / 56 directions, with exact edges/corners and separate quality/proximity findings. P07-W03 now passes seven native cache/page inventories and 76 HTTPS observations. P07-W04 now has 80 fresh explorer cells and current affected regressions; source/full scenario gates remain open. The earlier foundation checkpoint passed eight Python tests, 119 top-level Go race methods and 54 actual HTTP observations (including one injected panic fixture); the retained six native database cases verified the earlier eleven-migration inventory; migration 0012 public discovery has separate P11-W02/W03 evidence. P03 W01–W06 remain locally verified in scoped engineering acceptance; eight current native lifecycle cases and five native hygiene/build cases pass. P03-T016 hygiene, P03-T018 local telemetry/privacy, P03-T019 isolated resource failures and the current fresh 70-cell foundation browser inventory pass in their stated scope. T008/T010 keep OG04 open; whole-product acceptance remains open. See [live progress](../PROGRESS.md). The original plan and [research supplement](../research-report-supplemental-plan/README.md) remain separate. There is no separate review folder.

The original plan now has **35 implementation folders**, grouped by feature or work type. Each owns its `plan.md`, `checklist.md` and `validation.md`. The **18 stable P00–P17 phases remain delivery milestones**; their complete previous design and acceptance guidance is retained as linked context. All **104 work-package IDs**, **37 requirements**, **52 requested-feature items** and **543 existing scenario bodies** are preserved. Two final-performance evidence cases bring this plan to **545 scenarios: 509 core and 36 future**.

## Mandatory testing rule for all phases and future sessions

Before adding tests, review existing coverage and extend or consolidate the
appropriate test where it covers the new assertions clearly. Record why any
separate test is necessary. Reuse exact-current shared prerequisites, select
affected regressions and explain material runtime/scope expansion. Follow the
[required preflight](../docs/testing/AUTOMATION.md#mandatory-coverage-and-runtime-preflight)
and root `AGENTS.md` for every work item. Preserve unique assertions, isolation,
required full gates and evidence; no current acceptance changes through this rule.

## Previous execution checkpoint — P10-W05 explicit map-section inspection (23–24 October 2026)

Current section metadata inspection preserves point/interval/ordered/repeated/
whole-road scopes, exact catalogue/revision and current section/road authority.
All 84 required browser executions, 25 owning native road inventories per prefix,
15 saved-route inventories/restart, 90 legality cases, current CI (178 race
methods), eight lifecycle and five packaging cases pass. Each prefix reprojects
35 browser-created sections after actual database/process restart. Prior 920
shared cells retain historical scope. The reuse verifier follows browser children;
CI process-group cleanup preserves every original command/CI deadline. Workflow
cap and scanner batching experiments were reverted with retained measurements.

See [current progress](../PROGRESS.md) and [OG22 record](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md).
Next is P10-W03 / OG19 live road-section metadata authoring and separate publisher
actions using existing generic editor/value contracts. Default product mounts,
full original/authenticated/source/India/operator/device/production acceptance
remain open; identity/session and source/corpus/language follow-up stay deferred.

## Previous execution checkpoint — P10-W04 live path replacement and annotations (23 October 2026)

The bounded native path-replacement/recalculation and whole/point/segment note
editing/removal/history slice is verified with 100 directions and four existing
workflow browser executions, 15 owning native inventories/restart, 90 legality
cases, 176 current Go race methods and lifecycle/packaging gates. Actual restart
preserves 42 created routes, 84 immutable paths, 56 annotation rows and 151 exact
historical snapshots after same-command replay with an empty staging store.
New path revisions inherit no notes. [Progress](../PROGRESS.md) and
[OG21](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-path-replacement-and-annotations--23-october-2026-in-progress)
retain scope, first failures, exact reuse, canonical recording and final guards.
Next is P10-W05 / OG22 live native road/route metadata enrichment and inspection
composition under exact P10-W02/P10-W03/P10-W04 maps prerequisites. Product
identity/private integration and full original/source/India/device/operator/
production gates remain open; identity stays deferred. Independent P13 tile/
search slices retain separate records and scope.

## Previous execution checkpoint — P10-W04 live selected-path save/reload (23 October 2026)

The bounded native create/name/save/reload slice is verified with 100 affected
browser executions plus four existing read/style/denial/link checks, 15 saved-
route native inventories/restart, 90 legality cases, 176 current shared Go race
methods and current lifecycle/packaging gates. [Progress](../PROGRESS.md) and
[OG21](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-selected-path-runtime-closeout--23-october-2026)
retain scope, first failures, exact reuse, the current canonical proof and final guards.
Next is P10-W04 explicit live path replacement/recalculation and path-specific
annotation editing. Product identity/private integration, full original/source/
India/device/operator/production acceptance remain open; identity stays deferred.
Independent P13 tile/search slices retain their separate records and scope.

## Previous execution checkpoint — P10-W02 rendered road selection (23 October 2026)

The [bounded selector](../docs/development/ROAD-SELECTION.md) is verified using
the retained tiny native curved catalogue and actual private fixture storage.
All 60 road and 920 shared browser executions pass, together with 25 road-native/
HTTP/rendered inventories per wrapper, actual browser-created byte recovery after
database/process restart and all eight native regression groups. The
[current proof](../evidence/P10/P10-W02/manifest.json) retains first failures,
separate focused/full passes and 106 predecessor continuations. Product road
handlers remain unmounted; real identity/private integration and full original/
source/India/device/operator/production acceptance remain open.

Next is P10-W02 general native catalogue one-way/missing-opposite/closed-loop
breadth under exact P10-W01/P02-W05/P09-W04 maps prerequisites. Follow the
mandatory test coverage/reuse/runtime rule above before adding tests. Maps is
in progress; identity/session and further source/language/corpus work stay
deferred. Historical checkpoints and their counts keep their original scope.

## Previous execution checkpoint — P10-W02 native road bridge (23 October 2026)

The [native curved-road bridge](../docs/development/NATIVE-ROAD-BRIDGE.md) is
verified with actual tiny owned engine catalogue/fraction observations, 23 durable
road/metadata/correction inventories and restart, independent catalogue bounds/
legacy bytes, 174 CI race methods and all eight required regression groups.
[The proof](../evidence/P10/P10-W02/manifest.json) retains first failures and
102 exact predecessor continuations. Native enumeration/one-way/loop breadth,
rendered explicit selection and full original/product/source/device/production
acceptance remain open. Next is P10-W02 rendered explicit road selection; maps
remains in progress and identity/session stays deferred. The on-demand
[cleanup command](../docs/development/CLEANUP.md) is available at idle boundaries.
Earlier next-action paragraphs are historical and superseded by this checkpoint.

## Previous execution checkpoint — maps review (23 October 2026)

The [maps completion review](../docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md)
covers all 46 packages: 15 unfinished implementation slices, 26 retained bounded
slices and five source/dependency gates. Maps implementation stays in progress;
identity/session remains deferred. Next safe slice is **P10-W02 / OG20 trusted
native catalogue/curved-edge/fraction integration** under P10-W01/P02-W05/P09-W04.
No application/native/browser result or original scenario is newly accepted.
Historical checkpoints below retain their evidence and scope. Their older next
instructions are superseded by this current checkpoint.

## Previous execution checkpoint — P13-W05 (22 October 2026)

P13-W05 bounded database upgrade validation is verified. Six integration-only
SQL-consumer/schema inventories, actual release rollback preserving all 55
spatial/routing table hashes, and real database/process restart pass. The
unchanged 24-migration database and release-native regressions, 170 Go race
methods in current CI, eight lifecycle and five packaging cases pass. Existing
920 browser checks retain exact historical P12-W05 scope. Actual product-version,
startup/distributed/source/operator/device/full original/production gates remain
open. See [proof](../evidence/P13/P13-W05/manifest.json) and
[owner record](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md).

Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.

## Previous execution checkpoint — P13-W04 (22 October 2026)

P13-W04 unmounted graph-upgrade queue engineering is verified. Jobs pin both
release review generations and trusted catalogue/profile bridges. Explicit road
split/merge/quarantine decisions commit with the queue, audit, receipts and
outbox. Current authority, source revisions, generation/delegation limits and
revoked-input cancellation are enforced. Stored saved paths stay immutable;
control approvals never migrate to G2.

All **16 native inventories**, independent schema checks and actual database/
process restart pass. The 24-migration database and required release/road/saved/
typed-control/jobs/metadata/catalogue/permission/control gates, 170 top-level
Go race methods in current CI, 70 fresh foundation-browser checks, eight lifecycle
and five packaging cases pass. The 850 unchanged feature-browser checks retain
P12-W05 historical scope; no rendered queue/product review journey is claimed.

[Canonical proof](../evidence/P13/P13-W04/manifest.json) and
[OG07 record](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain commands/hashes, first failures, selective attempts and
98 versioned predecessor proofs with exact shared-file diffs.
[Reusable commands](../docs/development/GRAPH-UPGRADE-REVIEWS.md) retain the contract.

Release payloads, straight-edge catalogues and route observations are synthetic.
Actual native source/catalogue adapters and retirement/replay, rendered product
identity/review, distributed workers/catalogue verifier/retention, all original
scenarios, source/India/operator/device and production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human upload or whole-unit lessons is due.

Continue P13-W05 / OG07 expand/migrate/contract database upgrade and application rollback tests using exact P13-W01/P03-W04 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains source-admission-gated and P13-W06 waits on its full dependencies. Keep identity/session and further language/source/corpus follow-up deferred. Full original/native source/operator/device/production gates remain open. No next package is started.

## Previous execution checkpoint — P13-W03 (22 October 2026)

The P13-W03 unmounted engineering coordinator and standalone public client are
verified: complete warmed graph/tile/search adapter sets; immutable bounded
request chains; explicit old-client windows and safe drain/retirement; current
admission/review-generation checks; bounded public projection; release-aware
conditionals and explicit reload/upgrade errors.

All **20 current browser checks** pass at root and `/maps-service/` in five pinned
projects, with mobile settings explicitly emulated. Actual pinned native G1/G2
engines preserve graph/profile identity across a switch. Seventeen durable
registry inventories, schema checks, real database/process restart, eight pool
race methods and all required database/jobs/metadata/catalogue/permission/control,
CI, 70 fresh foundation-browser, eight lifecycle and five packaging gates pass.
Three current desktop/emulated-mobile rasters were reviewed. The 850 unchanged
product feature-browser checks retain their P12-W05 historical scope.

[Canonical proof](../evidence/P13/P13-W03/manifest.json) and the
[OG07 record](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact sources, commands/hashes, first failures, selective attempts and the
92 versioned predecessor proofs with exact shared-tooling continuation diffs. No original scenario is marked passed.

Native G1/G2 fixtures use tiny self-authored OSM; coordinator registry/tile/search
and browser style/GeoJSON/route/search adapters are synthetic. Complete native
cross-service/artifact admission, product mounting/identity, distributed retention
and restart reconstruction, full original/source/India/operator/physical-device
and production acceptance remain open. Sources, uploads, user/release state and
active resources remain preserved. No immediate human upload or whole-unit
lessons is due.

Continue P13-W04 / OG07 section/path rebinding and graph-upgrade review queues using exact P13-W01/P10-W06/P10-W07 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further language/source/corpus follow-up deferred. Actual native cross-service integration, source/operator/device/full original/production gates remain open. No next package is started.

## Previous execution checkpoint — P13-W01 (22 October 2026)

The P13-W01 unmounted release-domain engineering slice is verified: 21 required
component descriptors and checksummed bounded payloads; exact dependency and
source-skew gates; distinct current publisher review; atomic whole-set CAS
publish/revert and rejection withdrawal; durable receipts/audit/outbox.

All 16 native inventories, independent schema checks and actual database/process
restart pass, including publisher backend termination before commit, concurrent
publishers, current authority, quotas and service-role isolation. The 23-migration
database, ingestion-job/metadata prerequisites, catalogue, permissions/controls,
161 Go race methods, 70 fresh foundation browser checks, eight lifecycle and
five packaging cases pass. The 850 unchanged feature-browser checks retain their
P12-W05 historical scope; no rendered release publisher journey was added.

[Canonical proof](../evidence/P13/P13-W01/manifest.json) and
[OG07 record](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact inputs/artifacts, first failures, selective attempts and
96 versioned predecessor proofs.

Native source/component decoders and registry admission adapters, product identity/
mounting, actual serving pools/client pinning, full original scenarios, source/
India/operator, physical-device and production acceptance remain open. Synthetic
payloads establish checksum/dependency contracts only. Original sources/scenario
outcomes, uploads and active resources/releases remain preserved. No immediate
human upload or whole-unit lessons is due.

Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.

## Previous execution checkpoint — P12-W05 (22 October 2026)

The English client maps slice is verified with 920 current browser checks and
all 16 required native/browser/foundation/lifecycle/packaging gates. Keyboard
navigation, location uncertainty/receipt age and revocation, resize/DPR, visible
geometry and graphics recovery retain exact forms/results/drafts. Pinned mobile
emulation remains separate from physical-device and assistive acceptance.

[Canonical proof](../evidence/P12/P12-W05/manifest.json),
[receipt](../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json) and
[OG25 record](06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md)
retain first failures, exact hashes and 87 versioned predecessor proofs. The
package remains in progress; all six full original scenarios, authenticated
product/source/India/operator/device/production acceptance remain open. No
whole-unit lessons or immediate human upload is due.

Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.

## Previous execution checkpoint — P12-W04 (22 October 2026)

The P12-W04 unmounted catalogue/domain slice is verified: immutable safe source,
layer and style bundles; private inventory/preview; separate current publisher
admission; atomic whole-bundle publish/revert and rejection withdrawal; durable
audit/receipts/outbox; and bounded generation-fenced jobs with rebinding review state.

All 15 native inventories and 15 retained/schema-checked TLS observations pass,
including real database/process restart, concurrent publishers, cancellation,
eight-attempt/128-review/32-job limits, current actor revocation/expiry and SQL
isolation. The 22-migration database, permissions/controls, prerequisite road/restart,
158 current Go race methods, nine Python foundation tests, all 70 fresh foundation
browser cells, eight lifecycle and five packaging cases pass. The 740 unchanged
feature browser cells retain historical scope; no new rendered catalogue UI is claimed.

Real source/India admission, authenticated publisher/product mounting, actual asset
serving/deployment, build/rebinding workers and current road-review verifier integration,
full original scenarios, physical devices and production remain open. Original
sources/scenario outcomes, uploads and active resources/releases are preserved.
No immediate new human action or whole-unit lessons is due.

[Canonical proof](../evidence/P12/P12-W04/manifest.json) and
[OG18 record](04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md)
retain exact commands/hashes, source diffs and 94 versioned predecessor proofs.

Next safe maps work is P12-W05 / OG25 client accessibility and compatibility under P12-W01. Preserve the English-only stopping point; further languages/source/corpus follow-up stay parked. Source/DEM, privileged publisher/session, operator deployment, physical devices and production remain open. No next package is started.

## Previous execution checkpoint — P12-W03 (22 October 2026)

The P12-W03 unmounted maps/API slice is verified: ordered SI matrices with
whole-path proof and explicit null states, exact bounded static stop ordering,
source-guarded Dijkstra expansion coverage before isochrone polygons, approximate
trace matching without durable road authority, and immutable synthetic/data-gated
elevation profiles. Five separate capped native workers isolate the analyses
from ordinary routing. A missing DEM remains unavailable.

All 18 native inventories and 120 TLS observations pass, including 5000 trace
points, repeated stops, unreachable and outside-coverage paths, worker stop/restart,
cancellation recovery and separate quotas. The 90-case profile prerequisite,
independent authored reachability/order oracles, 156 current Go race methods,
eight Python foundation tests, fresh native directions, all 70 foundation browser
cells, eight lifecycle and five packaging cases pass. The 740 unchanged feature
browser cells retain their historical scope. No new rendered analysis UI is claimed.

The distinct 25×25 matrix measured 16.4 seconds within the 20-second engineering
deadline; the separate three-second pilot target remains unmet. Real DEM/source/
India admission, product mounting and identity, full original scenarios, physical
devices, distributed/native CPU-preemption capacity and production remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No whole-unit lessons or immediate new human upload action is due.

[Canonical proof](../evidence/P12/P12-W03/manifest.json) and
[OG17 record](04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/implementation.md)
retain the exact scope and failures.

Next safe maps work is P12-W05 / OG25 client accessibility and compatibility under P12-W01. Preserve the English-only stopping point; further languages/source/corpus follow-up stay parked. Source/DEM, privileged publisher/session, operator deployment, physical devices and production remain open. No next package is started.

## Previous execution checkpoint — P12-W01 (22 October 2026)

The P12-W01 maps integration slice is verified: release-bound public search,
PIN and tile selections, view/filter restoration, PIN-to-boundary navigation,
private area references and read-only immutable saved paths with permitted
path-specific metadata. Public links exclude private payloads and routing/search
input. Restored area overlays do not select a write target; movement clears
one-time tile replay.

All **810 current browser cells** pass: 70 new root/subpath workflow cells and
740 shared regressions, across five pinned desktop/emulated-mobile projects.
Current CI passes 150 top-level Go race methods and eight Python foundation
tests. Actual private-store read/authority/archive checks, fresh native public
search/postal/directions regressions, lifecycle and packaging pass. Native
saved-route/revision restart proof is reused only with exact-current hashes.
[Canonical proof](../evidence/P12/P12-W01/manifest.json) and
[OG24 record](06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/implementation.md)
retain first failures, actual commands/hashes, three reviewed viewports and
89 versioned predecessor proofs. All new workflow public responses
replay hash-attributed native captures; current fixed-principal private fixture
reads remain separate from authenticated product acceptance.

Full P12-W01 and the original five scenarios remain open. Live saved-path
creation/recalculation, actual-engine road-catalog selection, product identity,
independent-origin full scenarios, source/India, physical devices and production
acceptance remain open. Default saved-route product routes remain unmounted.
Original source/scenario states, uploads and active releases/resources are
preserved. No new human action or whole-unit lessons is due.

Next safe maps work is P12-W03 / OG17 bounded routing analyses under P09-W04. P12-W02 remains blocked by P04-W06/source admission and G-DEM-SOURCE. Identity/session and source/corpus/language follow-up stay deferred; no next package is started.

## Previous execution checkpoint — P10-W07 (22 October 2026)

The P10-W07 unmounted maps/domain slice is verified: separate typed controls,
immutable proposals/revisions, distinct current publisher approval, withdrawal,
and graph/profile/direction/fraction-scoped pre-pathfinding compilation. New
requests reread current policy across instances; accepted work retains one
labelled departure-time context. Conflicts, unknown support/restrictions, stale
approval and incompatible graphs fail closed. Extreme numeric exponents are
bounded before exact decimal parsing.

Ten native inventories and actual database/process restart pass. Thirteen actual
application-compiled payloads pass independent corridor/no-route checks against
the pinned native engine. Current CI has 149 top-level Go race passes; the
21-migration database and required permission/control/metadata/road/saved/area,
eight lifecycle and five packaging cases pass. All 70 current foundation browser
cells pass; 670 unchanged non-foundation cells retain their historical scope.
[Canonical proof](../evidence/P10/P10-W07/manifest.json) and
[OG23 record](05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/implementation.md)
retain exact hashes, initial failures, current-source retries, explicit reuse and
105 predecessor proof versions. The initial browser launch failure and the
source-drift lifecycle rejection remain separate from passing evidence.

Product control/route/cache adapters and privileged rendered approval remain
unmounted/deferred. General engine-catalog import, distributed deployment/recovery,
full original/authenticated/source/India/device/production acceptance remain open.
Original sources/scenario outcomes, releases/resources and uploads are preserved.
No new human action or whole-unit lessons is due. Next: P12-W01 / OG24 integrated
maps workflows and safe view links using the exact maps prerequisites. Identity
and source/corpus/language follow-up stay deferred; no next package is started.

## Previous execution checkpoint — 21 October 2026

The P10-W06 maps/domain slice is verified: immutable reviewed split/merge graph
changes, quarantine for deleted/realigned/reused-ID associations, exact metadata
binding corrections and strict road/area/saved-note import/export. Graph edits
cannot bypass review; record rebinding produces a private draft with separate
publication. Current section-head locking prevents stale projection, and exact
numeric context checks refuse forged coordinates that round to the same float.

All 52 native inventories and domain restart checks pass. Current CI has 145
top-level Go race passes; twenty-migration database, permission/control, area,
eight lifecycle and five packaging cases pass. All 70 fresh foundation browser
cells pass; 670 unchanged non-foundation cells retain their historical scope.
[Canonical proof](../evidence/P10/P10-W06/manifest.json) and
[OG22 record](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain exact hashes, first failures, selective reuse and 90 predecessor versions.

Product transfer/review routes remain unmounted. Actual-engine catalog/path
bridging, operator jobs/releases, authenticated product/distributed caches, full
original scenarios, source/India, physical devices and production remain open.
Original sources/scenarios, releases/resources and uploads are preserved. No new
human action or whole-unit lessons is due. Next: P10-W07 / OG23 typed authorised
routing controls under the maps-first P02-W08/P09-W04/P10-W02 prerequisites.
W07 has not started; identity and source/corpus/language follow-up stay deferred.

The following entries retain their historical scope.

P10-W05 / OG22 has verified bounded permitted area/road/saved-path metadata
projection and inert generic inspection. All 740 current browser cells, fourteen
road and fourteen saved-route native inventories, required CI/database/permission/
control/area/lifecycle/packaging regressions pass. Exact interval/provenance,
current authority through saved-note projection, publication withdrawal and a
pinned-path HTTP barrier are verified. [Canonical proof](../evidence/P10/P10-W05/manifest.json)
and [OG22 record](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain first failures, selective exact-input reuse, three reviewed viewports and
89 predecessor proof versions. Product inspection stays unmounted; actual-engine
path/catalog bridging, private/session/source/device/production and full original
acceptance remain open. Next is P10-W06 correction/rebinding/import/export under
P10-W05 engineering prerequisites. Identity remains deferred and source/corpus/
language follow-up stays parked. No next package or whole-unit lessons is started.
The following checkpoints retain historical scope.

P10-W04 / OG21 has verified unmounted saved-route identities, immutable exact
selected paths and bounded path-specific JSON annotations. Changed/reversed/
identical/graph-switch path revisions inherit no notes; metadata edits preserve
path bytes and old history. Five race methods, twelve native inventories/restart,
six retained native response replays, CI (136 active plus four retained-baseline
methods), eighteen-migration database and required native/permission/control/
area/lifecycle/packaging regressions pass. [Canonical proof](../evidence/P10/P10-W04/manifest.json)
and [OG21 record](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md)
retain both failures, exact hashes, 70 unchanged browser inputs and 88 predecessor
proof versions. Rendered saving, actual authenticated/private integration,
original/source/device/production acceptance remain open. Next is P10-W05 / OG22
permitted route/map metadata enrichment and generic inspection under P10-W02/W03/
W04 engineering prerequisites. Identity remains deferred; source/corpus/language
follow-up stays parked. No next package or whole-unit lessons file is started.
The following checkpoints retain historical scope.

P10-W03 / OG19 has verified maps-only metadata forms, optional schema building,
immutable history, UTC effective dates and separate publication/withdrawal.
Exact JSON values and pinned template semantics survive edits; failed/lost/stale
responses preserve drafts and mutation targets. Seventy metadata plus all 650
affected browser cells, fourteen native inventories/restart, current CI (131
active plus four retained-baseline methods), seventeen-migration database and
required permission/control/road/area/lifecycle/packaging regressions pass.
[Canonical proof](../evidence/P10/P10-W03/manifest.json) and
[OG19 record](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain exact hashes, first failures, selective reuse/retries, visual scope and 87
predecessor versions. HTTP/publication uses an owned fixed-principal fixture;
product metadata routes remain unmounted. Full original/private/source/device/
production acceptance stays open. Next: P10-W04 / OG21 saved-route identity and
immutable path annotations under P10-W01/P09-W05 engineering prerequisites.
Identity stays deferred; source/corpus/language follow-up stays parked. No new
human action, next package or whole-unit lessons file is started. Earlier entries
retain their historical scope.

P10-W02 / OG20 has verified unmounted routing-domain engineering: explicit durable
road/section grouping, exact directional/point/interval scopes, string edge IDs,
integer fractions and graph/profile/catalog pins. Review-required guesses cannot
match. Seven contract methods, nine native inventories/restart, current CI (130
active plus four retained-baseline race methods), sixteen-migration database and
required metadata/area/permission/control/lifecycle/packaging regressions pass.
[Canonical proof](../evidence/P10/P10-W02/manifest.json) and
[OG20 record](05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md)
retain all runs, exact hashes, reviewed shared-authority diffs and 86 predecessor
versions. All 67 retained browser inputs match; no new rendered road journey is
claimed. Actual-engine catalog import/curved-edge/fraction compatibility, full
original scenarios, source/private/device/production acceptance stay open. Next:
P10-W03 / OG19 metadata editor/history/publication using P10-W01/P06-W04 engineering
prerequisites. Identity remains deferred; source/corpus/language follow-up stays
parked. No next package, new human action or whole-unit lessons file is started.
Earlier entries retain their historical scope.

P10-W01 / OG19 has a verified unmounted metadata/template maps slice: bounded
arbitrary JSON, optional immutable typed definitions, spatial-owned private area
records, exact value preservation, current-authority retries and atomic audit/
outbox. Seven contract methods, ten schema observations, nine native inventories
and actual database/process restart pass. Current CI passes 123 active Go race
methods plus four retained-baseline methods; fifteen-migration database, permission/
control, canonical areas, lifecycle and packaging pass. [Canonical proof](../evidence/P10/P10-W01/manifest.json)
and [OG19 record](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain the first CI baseline-copy failure, exact hashes and selective retry/reuse.
No metadata HTTP or rendered journey is claimed. Full original/authenticated/
source/device/production acceptance stays open. Next safe maps work is P10-W02 /
OG20 using its exact prerequisites; source/language follow-up stays parked and
identity remains deferred. Earlier entries retain their historical scope.


P08-W05 / OG13 has a verified saved-editor maps slice: canonical save/reload/
export, immediate selected revision overlays, style/retry reconstruction, stale
comparison/reload, exact-key recovery and newer/unfinished/lifecycle draft
preservation. All 620 current rendered cells pass. Current CI passes 116 active
Go race methods and four retained-baseline methods; native revision/restart and
editor, eight lifecycle and five packaging cases pass. Exact-current database/
permission/control proof is reused. [Canonical proof](../evidence/P08/P08-W05/manifest.json)
retains source/build/artifact hashes, original failures and predecessor versions.
Product private routes stay unmounted; identity/private/original/source/device/
production gates remain open. Next is P08-W06 maps-only E2E/keyboard/mobile-
emulation and complexity/abuse work. Earlier entries retain their historical scope.

P08-W03 editor/resource maps slice is verified: 530 current rendered cells, CI
119 Go race methods, native editor/geometry/search/routing and lifecycle/packaging
pass. Bounded histories/streaming, 80 browser teardown cycles, returned database
leases and real SIGTERM cleanup pass. [Canonical proof](../evidence/P08/P08-W03/manifest.json)
and [OG13 record](04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain exact sources/builds/artifacts and first failures. Next is P08-W04 canonical
saves/history/concurrency/archive/restore/point queries. HTTP stays read-only and
unmounted; original/source/private/device/production gates remain open. Identity
remains deferred and source/language follow-up stays parked. Earlier entries below
retain their historical scope.

P11-W05 has a verified public English search maps UI slice. All 430 browser cells
pass (80 search, 80 directions, 120 map, 80 postal, 70 foundation), alongside fifteen
native search inventories, 90 routing legality cases, current CI (112 active Go
race methods), database, lifecycle and packaging checks. [Canonical proof](../evidence/P11/P11-W05/manifest.json)
and [OG15 record](04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md)
retain exact hashes, raw failures, selective retries and reviewed metadata copies.
Original scenarios, source/product/private, actual devices and production gates
remain open, including the Android full-page capture gap. Next is P08-W03 under
the already verified P08-W01/W02 maps slices; source/language follow-up stays parked
and identity remains deferred. The following entries retain earlier scoped context.

P09-W05 has a verified inactive directions maps slice: 80 fresh root/subpath
browser cells cover native alternative selection, matching path/metrics/instructions,
ordered/repeated waypoint editing, map picking, explicit truck/static/dismount
states, cancellation/stale responses and style/retry reconstruction. Three native
inventories, all 90 prerequisite legality cases and 12 first-party HTTP/schema
observations pass. Current affected regressions pass: 120 map, 80 postal explorer
and 70 foundation browser cells, 107 ordinary Go race methods, eight lifecycle
and five packaging cases. The retained root map pass was hash-verified with only the exact final screenshot timeout change; the subpath map inventory reran. [Canonical W05 proof](../evidence/P09/P09-W05/manifest.json)
and [OG14 implementation](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands/hashes, first failures, source snapshots and the mobile capture
limitation. Full original/P06/save-reload/source/physical-device/production gates
stay open; unverifiable short reverse paths are explicitly refused. P09-W06 waits
on P04-W06/source admission. Independent P11-W03 maps/API work is already verified. Next is P11-W04 reviewed multilingual/typo/address relevance corpus;
source follow-up stays parked and identity remains deferred.

P09-W04 has a verified inactive four-profile maps slice: all 90 authored
legality cases and 121 HTTPS observations pass for car, truck, bicycle and
pedestrian. Directed one-way/turn/flyover/carriageway paths, conservative source
access, dismount modes, hard ferry exclusion, exact SI truck bounds/precision,
profile/coverage gates and cancellation/recovery are verified. Current CI has
98 ordinary Go race methods; eight lifecycle and five packaging cases pass.
[W04 implementation and canonical proof](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain exact hashes, first failures, the isolated schema runtime and the additive
discovery migration's prerequisite refresh. Full actual-source/India corpus,
product/matching/original scenario and production acceptance remain open.
The W04 run remains native/API evidence; W05 rendered work is recorded above. Source follow-up stays parked.


P09-W03 has a verified inactive synthetic coverage slice: nine native/API
inventories and 30 HTTPS observations cover graph/source-bound immutable product
coverage, every input and per-leg snapped endpoint, entire polyline6 segments,
holes/gaps/inclusive edges/shared-region unions and genuine disconnected NO_ROUTE.
Actual database stop/restart, read-only denials, strict snapshot/context budgets,
cancellation and recovery pass. Current CI has 86 ordinary Go race methods;
eight lifecycle and five packaging cases pass. [W03 implementation and proof](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands, hashes and first failures. Full actual-source/admitted coverage,
mounted product, ferry/profile/original scenario and production acceptance remain
open; no new rendered journey or human source follow-up is claimed.


P09-W01 is locally verified: immutable versioned native graph candidates, two
identical 12,906-byte frozen builds, distinct profile/source releases, supervised
graph-aware readiness and corruption/outage/last-good isolation pass eight native
inventories. Current affected regressions/CI pass. Next is P11-W04 / OG15 under
the maps-first policy; full routing/source/profile/scenario acceptance stays open.
P06-W04 has a verified public maps slice (120 fresh map cells, 70 foundation
regressions and current CI). Full W04/OG09 acceptance remains in progress.
P06-W06 now has a verified independent public-client slice: 80 fresh root/subpath
browser cells, six Go regression methods and 48 HTTPS observations per run pass.
P07-W01 is locally verified (nine native inventories, 36 HTTPS observations);
current affected native regressions/CI pass, with exact reuse of four rebuilt
browser asset sets. No new rendered journey is claimed.
P07-W02 is locally verified: eight native inventories, 28 topology fixtures /
56 directions and actual CLI; current affected regressions pass.
P07-W03 is locally verified: seven native inventories, 76 HTTPS schema observations,
current regressions and four exact browser-build comparisons pass.
P07-W04 public maps implementation is verified; full work-package acceptance awaits the original P06-W04 dependency. Verified scope: 80 fresh root/subpath explorer cells, 120 map and
70 foundation regressions, current CI and scoped native proof.
P07-W06 now has six passing native domain inventories (28 fixtures / 56
directions), strict bounds, signed finite source pages and actual cancellation/cache
isolation. Authenticated POST/private/full acceptance remains deferred. Next:
P11-W04 / OG15 reviewed relevance corpus work under
the maps-first schedule; W05 waits on source admission. Full W06/private/device/source/release acceptance remains
open. Private overlays/login stay deferred; original full scenario obligations
remain unchanged. See
[OG09 implementation](04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/implementation.md).

## Read and execute

1. Find the owning feature/work folder below; read its three files and actual available completed-predecessor lessons.
2. Follow the exact work-package dependencies in the [tracker](../docs/implementation-plan/PLAN-TRACKER.json), including cross-folder handoffs. Apply `maps_first_execution` to scoped maps implementation; keep the complete graph for final acceptance. Category order, folder number and milestone number are not a schedule.
3. Run each scenario from its primary owner; linked participating owners supply fixtures and review evidence. Do not duplicate the implementation or count the same run twice.
4. Record real progress and pass/fail/blocked evidence. Only after actual completion of the entire owning unit and its required validation, create `mistakes_and_improvements.md` there. OG01 now has its observed lessons after actual completion; no speculative lessons files exist.

## Feature/work index

### 01 PlanningAndFeasibility

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG01 — RequirementsAndScope | core / work_type | P00-W01, P00-W02, P00-W03, P00-W04, P00-W05 | [Plan](01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md) · [Checklist](01_PlanningAndFeasibility/OG01_RequirementsAndScope/checklist.md) · [Validation](01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md) |
| OG02 — SourceFeasibilityAndRights | core / work_type | P01-W01, P01-W02, P01-W03, P01-W04, P01-W05 | [Plan](01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md) · [Checklist](01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/checklist.md) · [Validation](01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md) |
| OG03 — TechnologyProofAndVersionLock | core / work_type | P02-W01, P02-W02, P02-W03, P02-W04, P02-W05, P02-W06, P02-W07, P02-W08 | [Plan](01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) · [Checklist](01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/checklist.md) · [Validation](01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md) |

### 02 PlatformAndSecurity

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG04 — EngineeringFoundation | core / work_type | P03-W01, P03-W02, P03-W03, P03-W04, P03-W05, P03-W06 | [Plan](02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) · [Checklist](02_PlatformAndSecurity/OG04_EngineeringFoundation/checklist.md) · [Validation](02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md) |
| OG05 — IdentityAndResourcePermissions | core / work_type | P05-W01, P05-W02, P05-W03, P05-W04, P05-W05 | [Plan](02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md) · [Checklist](02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/checklist.md) · [Validation](02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md) |

### 03 DataAndReleaseEngineering

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG06 — DataIngestionAndQuality | core / work_type | P04-W01, P04-W02, P04-W03, P04-W04, P04-W05, P04-W06 | [Plan](03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md) · [Checklist](03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/checklist.md) · [Validation](03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md) |
| OG07 — UpdatesAndCompatibleRollback | core / work_type | P13-W01, P13-W02, P13-W03, P13-W04, P13-W05, P13-W06 | [Plan](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) · [Checklist](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/checklist.md) · [Validation](03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md) |

### 04 MapAndSpatialFeatures

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG08 — PublicMapHosting | core / feature | P06-W01, P06-W02, P06-W03 | [Plan](04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG08_PublicMapHosting/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md) |
| OG09 — MapExperienceAndFeatureInspection | core / feature | P06-W04 | [Plan](04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md) |
| OG10 — PrivateOverlays | core / feature | P06-W05 | [Plan](04_MapAndSpatialFeatures/OG10_PrivateOverlays/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG10_PrivateOverlays/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md) |
| OG11 — PostalBoundaryExplorer | core / feature | P07-W01, P07-W02, P07-W03, P07-W04, P07-W05 | [Plan](04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md) |
| OG12 — BoundedSpatialRelations | core / feature | P07-W06 | [Plan](04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md) |
| OG13 — CustomAreas | core / feature | P08-W01, P08-W02, P08-W03, P08-W04, P08-W05, P08-W06 | [Plan](04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG13_CustomAreas/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md) |
| OG14 — RoutingAndDirections | core / feature | P09-W01, P09-W02, P09-W03, P09-W04, P09-W05, P09-W06 | [Plan](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md) |
| OG15 — LocationSearchAndPOIs | core / feature | P11-W01, P11-W02, P11-W03, P11-W04, P11-W05 | [Plan](04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md) |
| OG16 — TerrainAndHillshade | core / feature | P12-W02 | [Plan](04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md) |
| OG17 — BoundedRoutingAnalyses | core / work_type | P12-W03 | [Plan](04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md) |
| OG18 — SourceLayerStyleAdministration | core / feature | P12-W04 | [Plan](04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/plan.md) · [Checklist](04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/checklist.md) · [Validation](04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md) |

### 05 MetadataAndSavedRoutes

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG19 — GenericMetadataAndTemplates | core / feature | P10-W01, P10-W03 | [Plan](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/plan.md) · [Checklist](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/checklist.md) · [Validation](05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md) |
| OG20 — RoadSectionIdentityAndBinding | core / feature | P10-W02 | [Plan](05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/plan.md) · [Checklist](05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/checklist.md) · [Validation](05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md) |
| OG21 — SavedRoutesAndAnnotations | core / feature | P10-W04 | [Plan](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/plan.md) · [Checklist](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/checklist.md) · [Validation](05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md) |
| OG22 — MetadataEnrichmentAndCorrections | core / feature | P10-W05, P10-W06 | [Plan](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/plan.md) · [Checklist](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/checklist.md) · [Validation](05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/validation.md) |
| OG23 — TypedRoutingControls | core / feature | P10-W07 | [Plan](05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md) · [Checklist](05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/checklist.md) · [Validation](05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md) |

### 06 IntegrationAndAcceptance

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG24 — IntegratedUserJourneys | core / work_type | P12-W01 | [Plan](06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md) |
| OG25 — ClientAccessibilityAndCompatibility | core / work_type | P12-W05 | [Plan](06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md) |
| OG26 — VerticalEndToEndAcceptance | core / work_type | P12-W06 | [Plan](06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/validation.md) |
| OG27 — IndependentHostingIntegration | core / work_type | P06-W06 | [Plan](06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md) |
| OG28 — PerformanceAndCapacity | core / work_type | P14-W01, P14-W02, P14-W03, P14-W04, P14-W05, P14-W06 | [Plan](06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md) |
| OG29 — SecurityAcceptance | core / work_type | P15-W01 | [Plan](06_IntegrationAndAcceptance/OG29_SecurityAcceptance/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG29_SecurityAcceptance/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md) |
| OG30 — RecoveryAndResilienceAcceptance | core / work_type | P15-W02, P15-W03 | [Plan](06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md) |
| OG31 — SourcePrivacyAndGeographicAcceptance | core / work_type | P15-W04 | [Plan](06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md) |
| OG32 — EvidenceDossierAndRunbookReview | core / work_type | P15-W05, P15-W07 | [Plan](06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md) |
| OG33 — ProductionReleaseDecision | core / work_type | P15-W06 | [Plan](06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md) · [Checklist](06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/checklist.md) · [Validation](06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/validation.md) |

### 07 FutureExtensions

| Owner | Scope / type | Owned work | Plan files |
|---|---|---|---|
| OG34 — CountryExpansion | future_extension / feature | P16-W01, P16-W02, P16-W03, P16-W04 | [Plan](07_FutureExtensions/OG34_CountryExpansion/plan.md) · [Checklist](07_FutureExtensions/OG34_CountryExpansion/checklist.md) · [Validation](07_FutureExtensions/OG34_CountryExpansion/validation.md) |
| OG35 — SatelliteAndHybrid | future_extension / feature | P17-W01, P17-W02, P17-W03, P17-W04 | [Plan](07_FutureExtensions/OG35_SatelliteAndHybrid/plan.md) · [Checklist](07_FutureExtensions/OG35_SatelliteAndHybrid/checklist.md) · [Validation](07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md) |

## Delivery milestones and retained context

Milestone pages retain the earlier cross-feature design, broad acceptance checks and detailed validation context. They are reference pages, not additional execution owners or progress checklists. The original 62–108 engineer-week estimate remains a milestone estimate; do not sum it once per new folder.

| Milestone | Outcome | Implementation owners |
|---|---|---|
| [P00](milestones/P00.md) | Freeze the product and acceptance contract | OG01 |
| [P01](milestones/P01.md) | Establish source feasibility and permissions | OG02 |
| [P02](milestones/P02.md) | Retire high-risk technology assumptions | OG03 |
| [P03](milestones/P03.md) | Build the reproducible engineering foundation | OG04 |
| [P04](milestones/P04.md) | Implement source ingestion and accepted data releases | OG06 |
| [P05](milestones/P05.md) | Identity, resource permissions and audit | OG05 |
| [P06](milestones/P06.md) | Deliver the first complete self-hosted map slice | OG08, OG09, OG10, OG27 |
| [P07](milestones/P07.md) | Postal topology API and explorer | OG11, OG12 |
| [P08](milestones/P08.md) | Custom-area studio and secure spatial queries | OG13 |
| [P09](milestones/P09.md) | Routing, profiles and directions | OG14 |
| [P10](milestones/P10.md) | Extensible metadata, road subjects and saved routes | OG19, OG20, OG21, OG22, OG23 |
| [P11](milestones/P11.md) | Core location search, geocoding and POI discovery | OG15 |
| [P12](milestones/P12.md) | Complete workflows, terrain and bounded advanced features | OG16, OG17, OG18, OG24, OG25, OG26 |
| [P13](milestones/P13.md) | Data publication, upgrades and rollback | OG07 |
| [P14](milestones/P14.md) | Capacity and performance hardening | OG28 |
| [P15](milestones/P15.md) | Security, resilience and India launch acceptance | OG29, OG30, OG31, OG32, OG33 |
| [P16](milestones/P16.md) | Future-country onboarding proof | OG34 |
| [P17](milestones/P17.md) | Satellite/hybrid imagery extension | OG35 |

## Ownership boundaries and handoffs

- Public map hosting owns archives/assets/server delivery. Private overlays own their grant-aware path. Independent hosting integration owns their combined acceptance, avoiding a dependency cycle.
- Postal exploration owns canonical PIN identity and neighbour UX; bounded spatial relations owns the ad-hoc relation endpoint, with shared canonical-geometry obligations.
- Generic metadata, road-section binding, saved routes, enrichment/correction and typed routing controls have separate implementation owners. Arbitrary descriptive fields remain generic data.
- Domain correction tests cover binding invariants; update/release engineering owns the graph-rebinding job and compatible release orchestration.
- Bounded routing analyses is one API work type covering matrix, isochrone, matching, stop ordering and elevation contracts. Its individual scenario assertions remain distinct.
- Security, recovery, source/privacy acceptance, evidence review and the production decision are separate work types. A final audit does not replace feature tests.

[OWNERSHIP.json](OWNERSHIP.json) maps every work package and all 545 scenarios to exactly one primary owner and participating owners. [REORGANISATION.json](REORGANISATION.json) records path and additional-case mappings. Stable IDs and evidence targets survive moves.

## Shared specifications and traceability

Start with the [implementation overview](../IMPLEMENTATION-PLAN.md), [full milestone work table](../docs/implementation-plan/04-DELIVERY-PHASES.md), [test strategy](../docs/implementation-plan/11-TEST-STRATEGY-AND-FIXTURES.md), [scenario coverage](../docs/implementation-plan/TEST-SCENARIO-COVERAGE.md) and [flow diagrams](../docs/implementation-plan/10-FLOW-DIAGRAMS.md). The [latest planning validation](../docs/implementation-plan/PLAN-VALIDATION.json) reports structure and traceability, not application results.

## Reproducible planning checks

```sh
python3 phased-plan/tools/build_scenario_coverage.py
python3 tools/validate_execution.py --write-report
python3 phased-plan/tools/validate_plan.py --write-report
python3 phased-plan/tools/check_reorganisation_guards.py
```

`build_unit_documents.py` is a pre-implementation renderer and refuses current checked progress and lessons; do not use it to overwrite implemented phase files. The scenario-index builder updates traceability only. Execution validation checks actual recorded evidence; the plan validator and guard fixtures check structure. Mermaid syntax parsing is available separately when charts change and requires caller-supplied tooling. Future country and imagery owners stay outside core acceptance.

The [guard verification report](../docs/implementation-plan/REORGANISATION-GUARD-VALIDATION.json) exercises positive controls, deliberate invalid ownership/dependency/preservation fixtures and safe builder refusal in disposable copies. It contains planning-tool results only.

## Human responsibilities during implementation

A phase needing human input has a `HumanResponsibility/` folder containing:

```text
HumanResponsibility/
  human-responsibility.md   # exact requests and steps
  checklist.md              # agent-maintained provided/missing receipt status
  resources/                # human-supplied files and notes
```

The agent inspects submissions, marks what was actually provided, and records
validation separately. It may copy a supplied resource to the implementation,
immutable intake or evidence location needed for the work. Retain the uploaded
original and record source/destination paths, hashes and review results in the
checklist. Existing source stores and historical proof are preserved.

Current folders: [OG02 source responsibilities](01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/)
and [OG03 environment/device responsibilities](01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/HumanResponsibility/).
Only phases with actual requests need this folder. Actual implementation
records may use `implementation.md`; this layout does not permit premature
lessons files. The research supplement stays separate and unactivated.


## Automate repeatable validation

The user requires automation of repeatable work. Follow the [shared execution rule](../docs/testing/AUTOMATION.md): reuse existing suites, add meaningful regression/E2E coverage, preserve original failures, and use manual browser interaction for exploration and coverage gaps. This execution policy does not merge the two plans or activate optional scope.


P13-W05 bounded database upgrade validation is verified: six test-only SQL
consumer/schema inventories, actual release rollback retaining 55 user tables,
and real database/process restart. Current database/release/CI/lifecycle/packaging
pass; 920 browser checks retain historical P12-W05 scope. Actual product-version,
startup/distributed/source/operator/device/full original/production gates remain
open. Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.


**Current continuation — 26 October 2026:** configured public postal/canonical-feature composition now passes normal-process root/subpath Chromium/Firefox and selected required regressions. A separately inactive actual Bengaluru tile/routing/search pilot and all-tile/source/dump-restore QA pass. Source research resumes with exact-version/quality/admission and official download 403 blockers retained. See PROGRESS.md, OG07/OG06/OG02 and execution public_postal_composition / public_postal_composition_final_evidence. Original scope/dependencies/scenarios stay unchanged; national/coastline/India/private/identity/operator/device/production/whole-unit gates stay open.
