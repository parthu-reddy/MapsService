# OG06 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** P04-W06 source admission, complete actual-source QA and compatible admitted releases remain blocked; full regional/national capacity, coverage/coastline/cartography and operator/publication acceptance are unfinished. Bounded streaming/projection/staging and Valhalla/Planetiler/Nominatim jobs are verified.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; P04-W01–W05 locally verified. Native synthetic staging/import only; no actual source admitted or active product release.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons. OG01 lessons read; unfinished OG02/OG04 have no whole-unit lessons.
- [x] Resolve prerequisites and independent fixtures for P04-W01: P01-W01 and P03-W04 accepted; Docker and local Go verified. Actual-source/rights gates remain open and follow-up stays parked.

## Work packages

- [x] **P04-W01 — Implement acquired-object validation, checksums and release-scoped staging**
  - [x] Acceptance: Wrong hash/format/CRS/oversized input rejected before activation. Tiny GeoJSON/gzip candidates only; no activation operation.
  - [x] Retain actual invocation, versions, observed results and evidence: [current proof](../../../evidence/P04/P04-W01/manifest.json), [implementation](implementation.md).
- [x] **P04-W02 — Import postal directory, boundaries and coverage with provenance**
  - [x] Acceptance: Offices/PINs/parts remain distinct; invalid and missing data reported. Ten native cases pass on tiny synthetic sources; no actual-source admission.
  - [x] Retain actual invocation, versions, observed results and evidence: [current proof](../../../evidence/P04/P04-W02/manifest.json), [implementation](implementation.md#p04-w02-postal-domain-import-and-coverage-accepted).
- [x] **P04-W03 — Add quality/repair-review workflow, geometry metrics and stratified review report**
  - [x] Acceptance: No invalid official feature silently repaired/published. Eleven native synthetic cases verify unchanged quarantine, hash-bound explicit reviews, canonical/display precision, WGS84 metrics and stratified drift.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W03/manifest.json), [implementation](implementation.md#p04-w03-quality-quarantine-and-explicit-review-accepted).
- [x] **P04-W04 — Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset**
  - [x] Acceptance: Source/config hashes reproducible; stable type-qualified IDs/categories; grade-separated roads never snapped. Eight native synthetic XML preparation/index cases pass; actual PBF/large-source admission remains open.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W04/manifest.json), [implementation](implementation.md#p04-w04-osm-build-inputs-and-owned-public-subset-accepted).
- [x] **P04-W05 — Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup**
  - [x] Acceptance: Restart after interruption does not duplicate features or damage active data. Ten native cases pass on tiny synthetic acquired GeoJSON jobs, including real SIGKILL/ENOSPC and parser/SQL cancellation; other adapters and product release stay separate.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W05/manifest.json), [implementation](implementation.md#p04-w05-checkpointed-inactive-jobs-accepted).
- [ ] **P04-W06 — Produce admitted source release manifests and compatible dataset pointers**
  Remaining for P04-W06: P04-W06 source admission, complete actual-source QA and compatible admitted releases remain blocked; full regional/national capacity, coverage/coastline/cartography and operator/publication acceptance are unfinished. Bounded streaming/projection/staging and Valhalla/Planetiler/Nominatim jobs are verified.
  - [ ] Acceptance: Full QA/rights gates pass; missing originals keep affected production gate open.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P04-T001` — Checksum mismatch stops before parser or serving mutation; hash-before-parser/zero-row oracle passes.
- [x] `P04-T002` — Declared format and malformed payload are rejected safely; HTML, truncation and second-feature native failure/rollback pass.
- [x] `P04-T003` — Compressed input cannot evade expanded byte budget; acquired plain/gzip and expanded gzip L−1/L/L+1 pass, actual cgroup peak retained.
- [x] `P04-T004` — Archive paths and remote references cannot escape worker; traversal/absolute-entry ZIP disabled, internal HTTP hit count zero.
- [x] `P04-T005` — CRS conversion preserves canonical geometry; declared 4326/3857 point/polygon independent oracles pass at staging. P04-W02 domain CRS import also verified.
- [x] `P04-T006` — Undeclared mixed CRS is not silently assigned; missing/unknown/per-record CRS rejected at staging. Source-quality interpretation remains separate.
- [x] `P04-T007` — Nonfinite and out-of-range coordinate inputs fail; NaN/±Infinity/overflow/range/no-swap cases pass at staging. The W03 QA command also rejects nonfinite/range coordinates without clamping.
- [x] `P04-T008` — Office/code/part counts retain postal identities; Native ledger verifies offices/PINs/features/parts, retired/directory-only/boundary-only states and source provenance.
- [x] `P04-T009` — Duplicate source identifiers are reported deterministically; Conflicting office/boundary/coverage source IDs reject deterministically; legitimate same-code features/parts remain separate.
- [x] `P04-T010` — Invalid official boundary is quarantined unchanged; Invalid bow-tie source/lexical bytes and original hash retained; repaired preview remains separate and unpublished.
- [x] `P04-T011` — Repair structure changes require explicit review; Split/collapse/collection, decline/approval, stale-report and no-clobber receipt cases pass; review never admits data.
- [x] `P04-T012` — Legitimate holes and disconnected islands are preserved; Native import and W03 QA preserve holes/islands and original EWKB.
- [x] `P04-T013` — Canonical precision is independent of display simplification; Tiny positive common canonical edge survives an empty reduced-precision display derivative; canonical EWKB lineage remains explicit.
- [x] `P04-T014` — Geodesic area and length meet independent metric oracle; Two-latitude WGS84 area/perimeter agree with separately invoked GeographicLib polygon oracles.
- [x] `P04-T015` — Entire custom geometry coverage differs from centroid test; Whole canonical crossing/hole/multipart shapes and multi-region union checked under W02; W03 read-only QA leaves those canonical inputs unchanged. No centroid-only decision or clipping.
- [x] `P04-T016` — Coverage boundary points are admitted but holes are not; Outer/island/hole-ring boundaries are covered, hole interiors/gaps/political-only locations are not; missing coverage is unavailable.
- [x] `P04-T017` — OSM reference completeness protects graph and basemap; Full way/node/nested-relation references verified; missing node/via/way/relation reject before export/staging.
- [x] `P04-T018` — Nearby grade-separated roads never acquire invented topology; Under-2-metre flyover/service nodes remain distinct; exact original access/layer/oneway/restriction and ordered references retained.
- [x] `P04-T019` — Owned POI subset retains stable type-qualified IDs; String node/way/relation IDs do not collide; nullable unknown fields, large IDs, stable revisions and indexed owned subset verified.
- [x] `P04-T020` — Repeated and concurrent staging jobs are idempotent; Local/cross-workspace locks and completed/lost-response retry preserve exact features and stable output hashes.
- [x] `P04-T021` — Interrupted checkpoint resumes without replaying accepted steps; Actual SIGKILL after parsed checkpoint retains interruption; parser file hash/mtime is unchanged and output matches clean build. Lost DB commit acknowledgement is reconciled.
- [x] `P04-T022` — Disk full cannot partially activate an input release; Actual 2 MiB tmpfs ENOSPC produces explicit failure; owned-fill reclamation and retry succeed with live synthetic serving A unchanged.
- [x] `P04-T023` — Cancellation and parser timeout release bounded resources; SIGTERM, SQL deadline and separate decoded-input parser deadline terminate with explicit states; no orphaned SQL remains and locks/slots are reusable.
- [x] `P04-T024` — Candidate incompatible pointers cannot activate; execute all variants.
- [x] `P04-T025` — Missing actual source cannot satisfy production dataset admission; execute all variants.
- [x] `P04-T026` — Cleanup targets only failed inactive candidate artefacts; Exact owner/status/exclusive lock and allowlisted cleanup retain histories and original/prior/active/unrelated sentinels; symlink/foreign-owner/succeeded cleanup reject.
- [x] `P04-T027` — Source drift beyond expected changes requires stratified review; Synthetic lost-island/state/PIN-count drift produces record/geography-specific review findings and explicit decline; admitted actual-source comparison stays open under W06.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P04/P04-W01/manifest.json). [Recorded proof](../../../evidence/P04/P04-W02/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P04/P04-W01/manifest.json). [Recorded proof](../../../evidence/P04/P04-W02/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Actual PBF format continuation — 25 October 2026

- [x] Mandatory existing-coverage/reuse and runtime preflight, dependencies,
  common pitfalls and completed-prerequisite lessons inspected in implementation.md.
- [x] Optional `osm-pbf` command path reuses bounded reference/projection/store
  contracts; original PBF and decoded derivative hashes/roles remain separate.
- [x] Native nine-inventory/20-command verification, independent XML/PBF oracle,
  actual Bengaluru 21-element/20-reference subset, derived-parent lineage, safe
  diagnostics and atomic invalid-input/geometry refusal pass.
- [x] Current 196 ordinary Go race methods, eight lifecycle and five packaging
  cases pass; first failures and intermediate passes retained.
- [x] Regional disk-backed PBF streaming and bounded resumable Valhalla jobs are implemented and verified. [Recorded proof](../../../evidence/P04/pbf-projection-final-checks/20261025T122024.014830Z/report.json). [Recorded proof](../../../evidence/P04/engine-job-final-checks/20261025T145451.178039Z/report.json).
- [ ] Remaining: National-size streaming/build measurement, admitted sources and operator national resource gates remain unexecuted.
- Historical scope limit: Actual-source admission, national/India coverage and applicable operator/ production/full original/whole-unit acceptance. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

Bounded format completion is separate from national ingestion. Canonical/final
status is linked by execution `osm_pbf_preparation` and its final-evidence key.
No upload or new human action is currently requested.


## Regional streaming continuation — 25 October 2026

P04-W04/W05 disk-backed PBF preparation adds sorted type/ID indices, complete
forward/cyclic reference checks, exact source/manifest/budget pins, fsynced block
checkpoints, exclusive process ownership and inactive native build inputs.
`make osm-stream-test` owns process-kill/fresh/retry/actual-source/ENOSPC/resource
verification; the original XML/PBF native suite retains projection/SQL coverage.
See implementation.md and execution `osm_pbf_stream_preparation` for current
verification. Original scenarios and whole-unit acceptance remain unchanged.

- [x] Regional reference-checking stream and disk index implementation.
- [x] Durable block resume, prefix integrity and exclusive worker ownership.
- [x] Independently encoded 120,002-element / 80,004-reference regional fixture.
- [x] Actual killed process and exact fresh/resumed artifact comparison.
- [x] Actual Bengaluru derivative/parent and real tmpfs ENOSPC refusal.
- [x] Measured one-CPU / 256 MiB capped native worker.
- [x] Implement and verify bounded regional owned-feature projection, inactive database staging and native build-job integration; this is not country-scale/source admission. [Recorded proof](../../../evidence/P04/pbf-projection-final-checks/20261025T122024.014830Z/report.json). [Recorded proof](../../../evidence/P04/osm-staging-final-checks/20261025T141028.514315Z/report.json). [Recorded proof](../../../evidence/P04/engine-job-final-checks/20261025T145451.178039Z/report.json).
- [x] Build and serve the actual bounded Bengaluru development tile/routing/search pilot. [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
- [ ] Remaining: Complete regional/national capacity, approved coastline/cartography and admitted publication.
- Historical scope limit: Source rights/quality/admission, national operator and production gates. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

## Regional owned feature projection — 25 October 2026

- [x] Shared existing config/feature mapper; original small adapter/store limits.
- [x] Disk coordinate index and bounded second-pass NDJSON projection.
- [x] Exact prepared/config/policy and committed-prefix verification before resume.
- [x] Actual killed feature pass after 8,000 committed features; exact fresh/resume.
- [x] Completed retries preserve bytes/timestamps; combined disk quota and ENOSPC.
- [x] 120,002 independently checked geometries/IDs and actual Bengaluru coordinates.
- [x] Measured 88,104,960-byte maximum worker peak under 256 MiB/one CPU.
- [x] Existing nine-group/20-command small native XML/PBF SQL regression.
- [x] Current 204-method Go race CI, eight lifecycle and five packaging cases.
- [x] Verify disk-backed regional projection/database staging plus bounded native engine jobs/builds. [Recorded proof](../../../evidence/P04/osm-staging-final-checks/20261025T141028.514315Z/report.json). [Recorded proof](../../../evidence/P04/engine-job-final-checks/20261025T145451.178039Z/report.json).
- [ ] Remaining: Full actual-source/India admission and larger/national operator acceptance.

`make osm-stream-test` extends the existing native fixture with seven projection
inventories plus its seven original preparation inventories. Four distinct
projection race methods reuse existing fixture helpers and the extracted mapper;
the existing command privacy test adds projection refusal. Original scenarios,
production admission and whole-unit acceptance retain their existing statuses.
See implementation.md and execution `osm_owned_projection` /
`osm_owned_projection_final_evidence` for current scoped/shared/canonical status.

## Regional inactive PostGIS staging — 25 October 2026

- [x] Separate Go worker and additive migration 0027; original small limits.
- [x] Full read-only source/projection/config/policy hash verification.
- [x] Atomic SQL chunks and durable row/offset/prefix checkpoints.
- [x] Actual process-kill resume, fresh equivalence and completed retry.
- [x] 120,002 exact features, independent SQL geometry/Unicode/grade oracles.
- [x] Actual Bengaluru geometry and exact database-restart payload/geometry.
- [x] Quotas/invalid geometry/lock timeout/cancellation/incomplete isolation.
- [x] Ingest-only privilege refusals and correlated safe failure diagnostics.
- [x] Measured 121,151,488-byte peak under 256 MiB/one CPU.
- [x] Six database, nine small OSM, 207 race/eight lifecycle/five packaging gates.
- [x] Verify resumable native Valhalla jobs and the measured larger regional synthetic build/recovery batch at original quotas. [Recorded proof](../../../evidence/P04/engine-job-final-checks/20261025T145451.178039Z/report.json). [Recorded proof](../../../evidence/P04/engine-regional-final-checks/20261025T153421.824411Z/report.json).
- Historical scope limit: National/source/operator admission and original/whole-unit acceptance. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

`make osm-staging-test` reuses immutable prepared/projection fixtures after exact
hash verification; `make osm-input-test` preserves the original small SQL suite.
Current scoped evidence and retained first failures are in implementation.md and
execution `osm_regional_staging`. No original scenario status is promoted. Storage
is an engineering accounting bound, not a filesystem reservation; no new actual
PostGIS disk-exhaustion or browser/production acceptance is claimed.

## Bounded native engine jobs — 25 October 2026

- [x] Read-only regional build-input closure and exact policy/binary pins.
- [x] Separate inactive attempts, immutable events/output seals and child-held lock.
- [x] Actual native-child/cgroup kill, retained partial attempt and new rebuild.
- [x] Durable completed-build/retry reuse, exact fresh/resumed native graph bytes.
- [x] Independent 1,735 m native route and identity/corruption/no-clobber refusal.
- [x] Actual 8 KiB filesystem exhaustion; no completed output on refusal.
- [x] Safe run-correlated stages, cancellation/descendant wait and bounded quotas.
- [x] Tiny measured 55,750,656-byte peak under 768 MiB/one CPU.
- [x] 214-method Go race CI, eight lifecycle and five packaging cases.
- [x] All 18 uploads/acquired sources independently rehashed without admission.
- [x] Measure the declared larger regional synthetic Valhalla fixture and verify the separate actual bounded Bengaluru pilot. [Recorded proof](../../../evidence/P04/engine-regional-final-checks/20261025T153421.824411Z/report.json). [Recorded proof](../../../evidence/P13/regional-final/20261026T091816.573472Z/report.json).
- [ ] Remaining: Rated full-regional/national capacity on admitted sources and operator resources; tiny/pilot results do not establish it.
- [x] Implement and verify inactive native Planetiler tile and Nominatim search job adapters. [Recorded proof](../../../evidence/P04/tile-job-runs/20261025T155448.987345Z/report.json). [Recorded proof](../../../evidence/P04/search-scale-final-checks/20261025T181959.897422Z/report.json).
- [ ] Remaining: Full original/whole-unit source/admission and operator acceptance.

Run `make engine-jobs-test`; see implementation.md and execution state for exact
current/canonical/final evidence. Existing unchecked full resumable-engine scope
above remains broader than this tiny Valhalla job continuation. No scenario
status, source admission or national build permission changes.


## Four-item regional engine batch — 25 October 2026

- [x] Connected 224-by-224 synthetic grid: 150,080 elements / 99,904 road segments.
- [x] Measured native build: fresh/recovered 10.999/11.558 s; 267,878,400-byte peak.
- [x] Actual native-child/cgroup kill; failed-attempt retention and exact graph recovery.
- [x] Native deadline/quota refusal, inactive history and strict immutable-policy retries.
- [x] Independent east/north/diagonal routes: 24,306/24,753/49,059 m.
- [x] Eleven native inventories together in 53.452 s; one preparation/compiler closure.
- [x] Exact-current reuse of 214-method CI, eight lifecycle/five packaging cases.
- [x] All 18 uploads/acquired files match prior hashes; original work/scenario scope retained.
- [x] Complete the bounded tile/search job adapters after the regional synthetic engine batch. [Recorded proof](../../../evidence/P04/tile-job-runs/20261025T155448.987345Z/report.json). [Recorded proof](../../../evidence/P04/search-scale-final-checks/20261025T181959.897422Z/report.json).
- [ ] Remaining: Actual full regional/national capacity, operator resources and whole-unit acceptance.

Run `make engine-regional-jobs-test`; inspect implementation.md and execution
`native_engine_regional_batch` / `native_engine_regional_batch_final_evidence`
for canonical/final status. This is four related engineering items verified as
one batch, not four newly accepted original work packages. The native accounting
guard has measured overshoot and is not a filesystem reservation. No source,
India/device/production acceptance or post-restart rendered journey is inferred.

## Four-item native tile job batch — 25 October 2026

- [x] Fixed Planetiler recipe from verified regional inputs with strict image/
  Java/profile/schema/classpath/policy pins; synthetic sources only.
- [x] Actual Java/cgroup kill, retained attempt and fresh-attempt recovery.
- [x] Durable output/retry, identity/corruption/deadline/quota/ENOSPC refusals.
- [x] Every 29-tile output decoded against existing identity/Unicode/zoom/geometry
  oracles; fresh/recovered semantics match in 36,864-byte archives.
- [x] Eleven tile inventories, nine original Valhalla inventories, 215 current
  race methods, eight lifecycle/five packaging cases; first failures retained.
- [x] User-requested storage cleanup: 1,103 exact duplicate files, npm cache and
  eight old unused images; independent source/proof/preview preservation checks.
- [x] Complete durable search-index jobs and larger bounded routing/tile/search measurements. [Recorded proof](../../../evidence/P04/search-scale-final-checks/20261025T181959.897422Z/report.json).
- [ ] Remaining: Full source/national/operator/cartographic/publication/production and whole-unit gates.

Canonical/final status: execution `native_tile_jobs` and
`native_tile_jobs_final_evidence`. Four engineering items do not accept four new
original packages/scenarios. Whole-unit lessons remain due only at completion.

## Combined search jobs and larger builds — 25 October 2026

- [x] Read current owners/dependencies, completed OG01 lessons, shared pitfalls and mandatory coverage/runtime preflight; retain the immutable baseline and first failures.
- [x] Add typed durable Nominatim jobs with pinned recipe/canaries, separately locked PostgreSQL scratch, aggregate storage and separate bounded native/output file counts.
- [x] Verify actual native import/cgroup kill, retained failed attempt, new-attempt recovery, immutable retry/corruption/policy/resource refusal, exact native source canaries and new-cluster dump restore.
- [x] Verify larger synthetic routing (269,400 elements), tile (672 elements / 257 tiles) and search (12,100 places), preserving the rejected 36-copy density case and unchanged existing caps.
- [x] Compose all 60 current native inventories with exact-current compiled/report reuse and isolated mutable fixtures; verify all 18 retained uploads/acquired sources.
- [x] Combined batch: current 216-method Go race CI, eight lifecycle and five packaging gates pass; first shared failure and unchanged focused/full reruns remain separate.

Required canonical/final outcomes are tracked separately by execution
`native_search_scale_batch` / `native_search_scale_batch_final_evidence`.
Every plan/contracts/execution/repository/doctor and proof-integrity gate remains mandatory.

- Historical scope limit: Original source/national/operator/cartographic/publication/India/device/production and whole-unit acceptance remain open; no new source upload is requested. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.


## Actual Bengaluru development pilot — 26 October 2026

The retained actual 12 MB / 1,676,914-element region passes native tile/routing/search builds, independent source route/POI checks, complete 60-tile decoding and fresh native search-dump restore under measured bounded resources. First failed wrapper and separately verified completed-stage reuse stay distinct. See implementation.md and evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json / evidence/P04/actual-region-verification/20261025T185650.189613Z/report.json. Original durable-worker synthetic-only gates, source manifests, uploads and whole-unit/original scenario states remain intact. No national/coastline/cartographic/India/source/production acceptance follows.

- [x] Reuse the exact actual reference-complete pilot and pinned native recipes; independently derive source canaries and route bounds.
- [x] Measure inactive actual tiles/routing/search serially; retain failed wrapper, completed-stage reuse proof, exact artifacts and source hashes.
- [x] Decode every actual tile and restore sealed search dump into a fresh owned database; current public/shared gates pass separately.
- [ ] National/full regional/India/cartographic/coastline/source publication and whole-unit acceptance remain open.


## Selected-source/catalogue continuation — 26 October 2026

- [x] Mandatory existing-coverage/runtime/reuse preflight and relevant pitfalls read.
- [x] Explicit actual source mapping, unchanged parent/derivative identities and native inactive staging.
- [x] Actual catalogue consumer of complete graph reviews; current fences before effects/replay and held locks.
- [x] Eleven postal/eighteen graph native inventories, exact catalogue restart recovery and shared regressions pass.
- [x] Eighteen original uploads preserved; failed runs and unchanged original acceptance retained.
- Historical scope limit: Source admission, approved coverage, national/India/cartographic and production gates. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.
- [ ] Authenticated publisher UI, external workers and full original/whole-unit acceptance.

See implementation.md and execution `postal_source_catalogue_review` for exact scope and final evidence.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- Historical scope limit: Whole-unit/full-original/source/India/device/operator/production acceptance remains separate. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

## Verified functional regional continuation — 26 October 2026

Nine-item local application batch verified in scope; the existing original
acceptance checkboxes and dependencies remain unchanged. Reuse/selection, exact
commands, source/artifact hashes and first failures are in OG07 implementation.md
and `evidence/P13/regional-functional/20261026T081129.396771Z/report.json`.
Source/private/India/device/operator/production and whole-unit acceptance remain open.

## 28 October 2026 — national disk preparation

- [x] Implement hash-bound read-only Go disk planner with nullable estimates, explicit serial scratch/output/source-copy/prior/reserve accounting and no launch authority.
- [x] Six new arithmetic/CLI methods, existing review contracts, effective13CI gates and an actual tiny preflight pass; first source-size failure and focused retry retained at `evidence/P04/national-disk-preflight/20261028T113214.314571Z`.
- [ ] Complete all national resource measurements, source/coverage/terrain admission, separate worker policy/recovery and final operator review before any country-size job.
- [ ] Full India build/load and original acceptance remain unfinished; this planner changes no source/engine budgets or scenario result.

## 28 October 2026 — bounded local basemap scope

- [x] Separate hash-bound national basemap worker and tiny native success/cancellation/quota/geometry/cache controls verified; no regional cap changes.
- [x] Original local basemap and recorded-omission retry decisions provided; exact single15minute encode-only confirmation retained. Final archive built within its approved caps.
- [x] Complete decoded archive/omission lineage and15independent source position/name canaries verified; full proof `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-country-archive-qa.json`.
- [x] Local India viewer and three-city/theme/home browser journey pass; originals, failures and Bengaluru preview remain.
- [ ] Complete geographic/cartographic/coastline/source review, all matching national engines/data and applicable original/full-unit acceptance. The earlier mixed full-India/planner boxes remain open for this larger scope.


## National worker engineering checkpoint — 29 October 2026

- [x] Separate local country routing policy, native resource supervisor, fresh graph manifest and tiny four-profile/quota/cancel/no-clobber engineering implemented.
- [x] Execute the single human-approved first country attempt; preserve actual nativeenhancement139failure and all failed data. This is not a successful country graph.
- [x] Reusable read-only graph/corpus verifier and exact failedgraph/node/reference diagnostics implemented and tiny/model checked.
- [x] Experimental fresh process-separated oneCPUrouting recipe matches ordinary tiny graph bytes and native route oracles; concrete retry proposal prepared.
- [ ] Separate human decision for country retry and actual successful national routing build/QA/serving remain missing.
- [ ] Complete original-source country corpus remains unprovided: node-limit and wall-time attempts retained; bounded progress/earlystop tooling is tiny verified only.
- [x] Separate search worker import/snapshot/quota/cancel/no-clobber and readonly fresh-cluster restore/source-query/query-role checks verified on tiny independent data.
- [x] Actual parentSIGTERM cleanup preserves everypreexistingcontainer and leavesnonewfixtures.
- [ ] Country search resource/source approval/build/restore/relevance/serving and national postal/admin/terrain composition remain unfinished. Original93procedures and production remain open.


### Approved country routing trial — 29 October 2026

- [x] One fresh split-process country graph build completes within its approved limits; exact artifact and failure history retained.
- [x] All 5,595 graph-file identities and 16 short original-source four-city/four-profile route samples pass read-only QA.
- [x] Existing workspace pin/269 m regional route and both map roots remain available; owned trial containers retired.
- [ ] Compatible national serving integration, complete reviewed India legality/coverage/profile corpus and original/full/production acceptance remain open.


### 29 October2026: country search readiness

- [x] Read-only exact-source/resource preflight and separate source-point native QA tooling implemented;19models/affected Go race/13sharedCI pass. Evidence: `evidence/P04/national-search/20261029T050741.556393Z/result.json`.
- [x] Original source and current-disk19GiB/8GiBreserve candidate measured, with exact policy/source/worker hashes and concrete pending import command. This is preparation only.
- [x] The prior19GiB/32GiBnative-search decisions were provided and used; both quota failures remain documented. This grants no further Nominatim retry.
- [ ] Actual India import, independent country restore, reviewed source/relevance/PIN coverage and8810search/feature/postal integration; Bengaluru remains the active search dataset.


29 October 2026 bounded continuation: inactive source-pinned country serving adapter/configuration/OSM-postcode-observation models and web build pass (`evidence/P04/national-search/20261029T050741.556393Z/serving-models-contract-retry.json`). Actual32GiBcountry import failed at quota before an index; no native country search/restore/activation or whole-unit acceptance is checked complete. Required rendered route-feedback/shared CI/final closure follows the recorded preflight.

- [x]29October2026 bounded implementation verification:8current rendered root/subpath cases and13sharedCIgates pass (`evidence/P13/regional-functional/20261029T070724.067619Z/report.json`, `evidence/P03/ci-runs/20261029T071011.437916Z/report.json`). This is engineering proof; complete-country search/whole-unit/original93acceptance remains unchecked.


### Approved compact place/PIN engineering — 29 October 2026

- [x] Exact approved named-settlement derivative retains311,001original nodes/38,113,875bytes and matches the read-only inventory. `evidence/acceptance/maps93/20261029T102726.387626Z/compact-preparation/report.json`.
- [x] Reuse the selected acquired office layout/parser for165,627rows/19,586PINs, retaining230invalid coordinate pairs as unavailable and all service statuses unknown.
- [x] Source identity/name/point QA20cases,22national models, focused Go/startup tests,30existing browser models and14sharedCI gates pass.
- [x] Isolated full12Chromium/Firefox root/subpath cases pass with no skips/retries; first launch and scope-banner failures retained.
- [x] Final readable PIN-card four-cell retry, source-identical local activation and20city/independent directory/negative/live-pin HTTP checks pass.
- [ ] Original full search/source/relevance/lifecycle acceptance and all93Maps procedure obligations remain separate and unfinished.

- [x] Approved selected original PIN range index and optional local lookup verified/active: all19,312prior hashes,9runtime source canaries,8rendered cells and live source/office/release checks pass. `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`.
- [ ] Actual national topological quality/adjacency/stable administrative data, source admission and complete P07-T030/whole-unit acceptance remain unfinished.


## 2 November 2026 — independent Java map builder repair

- [x] Reproduce whole-feature rejection of a valid boundary representation in the actual pinned native build; retain failing profile4 run.
- [x] Implement representation-specific validation and versioned per-layer omissions with legacy whole-feature exclusion intact.
- [x] Verify14nativevariants,9decodedarchives, independent ordered geometry and2actual-archive metadata refusals; retain strict/quota/cancel/split assertions.
- [x] Verify Go/JS ledger guards and explicit composite sharedCI with74terminalrace-testpackages/20no-default-testpackages; preserve timeout/recorder failures.

Current evidence: `evidence/P04/india-display-repair/20261102T082046.173078Z/native-report.json`, `shared-checks.json`, `archive-negative-checks.json`. The current India archive is not rebuilt. Source admission, national restored-content QA, full original procedures and whole-unit acceptance remain unfinished. Identity/gateway alone retains the other Java owner's boundary under amendment18.
