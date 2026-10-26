# OG06 — DataIngestionAndQuality

**25 October continuation:** the bounded actual-PBF format adapter reuses the
existing inactive preparation/store contract and retains original/derived
lineage. Nine native inventories/20 commands and current CI/lifecycle/packaging
pass. Source/national ingestion and original/whole-unit gates remain open; see
implementation.md and execution `osm_pbf_preparation` for canonical/final status.

**Type:** work_type. **Scope:** core. **Status:** in progress; P04-W01–W05 locally verified on tiny synthetic inputs. **Milestones:** P04.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P04 — Implement source ingestion and accepted data releases](../../milestones/P04.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P04-W01 | Implement acquired-object validation, checksums and release-scoped staging | Wrong hash/format/CRS/oversized input rejected before activation |
| P04-W02 | Import postal directory, boundaries and coverage with provenance | Offices/PINs/parts remain distinct; invalid and missing data reported |
| P04-W03 | Add quality/repair-review workflow, geometry metrics and stratified review report | No invalid official feature silently repaired/published |
| P04-W04 | Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset | Source/config hashes reproducible; stable feature IDs/categories; grade-separated roads never indiscriminately snapped |
| P04-W05 | Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup | Restart after interruption does not duplicate features or damage active data |
| P04-W06 | Produce admitted source release manifests and compatible dataset pointers | Full QA/rights gates pass; missing originals keep affected production gate open |

## Exact dependencies

- `P04-W01` depends on `P03-W04`, `P01-W01`.
- `P04-W02` depends on `P04-W01`.
- `P04-W03` depends on `P04-W02`.
- `P04-W04` depends on `P04-W01`, `P02-W04`.
- `P04-W05` depends on `P04-W01`.
- `P04-W06` depends on `P04-W03`, `P04-W04`, `P04-W05`, `P01-W05`.

### Cross-folder prerequisites

- `P01-W01` — [OG02 / Create source/resource/licence manifest schema and immutable storage convention](../../01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md)
- `P01-W05` — [OG02 / Produce feasibility dossier: counts, sample geography, costs and source blockers](../../01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md)
- `P02-W04` — [OG03 / Test Valhalla routes, matching, matrix and route-edge extraction on fixtures](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P03-W04` — [OG04 / Add forward SQL migrations, service DB roles and deterministic fixture seed](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)

### Downstream consumers

- `P06-W01` — [OG08](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md)
- `P07-W01` — [OG11](../../04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md)
- `P07-W05` — [OG11](../../04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md)
- `P08-W02` — [OG13](../../04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md)
- `P09-W01` — [OG14](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P09-W03` — [OG14](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P09-W06` — [OG14](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P11-W01` — [OG15](../../04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md)
- `P11-W03` — [OG15](../../04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md)
- `P12-W02` — [OG16](../../04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/plan.md)
- `P13-W01` — [OG07](../OG07_UpdatesAndCompatibleRollback/plan.md)
- `P13-W02` — [OG07](../OG07_UpdatesAndCompatibleRollback/plan.md)

## External gates

- `G-COVERAGE-SOURCE`: Approved official coverage/political product and terms admitted.
- `G-DATA-RIGHTS`: Exact production use/publication terms and applicable operator obligations established.
- `G-POSTAL-SOURCE`: Official postal original and metadata acquired; provenance, permission and quality admitted.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P04_W01["P04-W01: Implement acquired-object validation, checksums and release-scoped staging"]
    READY -->|Yes| P04_W01
    P04_W02["P04-W02: Import postal directory, boundaries and coverage with provenance"]
    P04_W01 --> P04_W02
    P04_W03["P04-W03: Add quality/repair-review workflow, geometry metrics and stratified review report"]
    P04_W02 --> P04_W03
    P04_W04["P04-W04: Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset"]
    P04_W01 --> P04_W04
    P04_W05["P04-W05: Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup"]
    P04_W01 --> P04_W05
    P04_W06["P04-W06: Produce admitted source release manifests and compatible dataset pointers"]
    P04_W03 --> P04_W06
    P04_W04 --> P04_W06
    P04_W05 --> P04_W06
    P04_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

## Automate repeatable validation

Follow the [shared automation rule](../../../docs/testing/AUTOMATION.md) before validation. Inspect and reuse
existing suites; automate repeatable checks and reproducible failures at the
appropriate test layer, with E2E for rendered user journeys. Run the reusable
command and retain failed/passing evidence, input/build/browser hashes and
screenshots/traces. Do not repeat a known manual browser flow on every turn
when automation can cover it. After a fix, rerun affected tests and required
regressions; keep selective reruns distinct from full-suite evidence. Reserve
manual work for exploration, uncovered visual/physical-device checks and actual
human responsibilities. Never infer physical touch, real-source rights/coverage
or production acceptance from fixtures or emulation. Keep this phase's existing
dependencies, scenario assertions, progress and separate-plan scope intact.

## Validation and evidence

This folder primarily owns **27** scenario procedures in [validation.md](validation.md); **1** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

Use unit/property checks for pure logic, real dependency contract/integration tests for service behaviour, and browser, performance, recovery or security tests where the procedure requires them. L−1/L/L+1 and malformed, missing, denied, stale, concurrent, cancelled and failure cases are retained in the detailed procedures. A missing prerequisite produces a blocked result.

Record exact code/tool/data/config/workload/release identifiers, actor/context, command/actions, expected and actual results, UTC timestamps, raw artifact hashes and limitations. Preserve failed runs. Changed inputs invalidate affected proof; a document or planning validator cannot establish application acceptance.

## Shared design and operations references

- [Source and requirements](../../../docs/implementation-plan/01-SOURCE-REVIEW.md)
- [Architecture and API contracts](../../../docs/implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md)
- [Data and exact geographic rules](../../../docs/implementation-plan/03-DATA-AND-GEOSPATIAL.md)
- [Validation, observability, security and recovery](../../../docs/implementation-plan/05-VERIFICATION-AND-OPERATIONS.md)
- [Decisions, milestones and original estimates](../../../docs/implementation-plan/06-DECISIONS-RISKS-ESTIMATES.md)
- [Original requested features](../../../docs/implementation-plan/09-REQUESTED-FEATURE-CHECKLIST.md)
- [Independent test oracles and fixtures](../../../docs/implementation-plan/11-TEST-STRATEGY-AND-FIXTURES.md)

## Recovery and closeout

Follow the applicable milestone recovery and rollback guidance before deployment. Preserve immutable revisions, grants, compatible active releases and failed evidence. Record external limitations instead of inventing successful recovery.

Only after this implementation unit is actually implemented and its required validation is complete, create `mistakes_and_improvements.md` in this folder. Record observed mistakes/near misses, causes, impact, fixes, verification, prevention and evidence. If none occurred, state that honestly after completion. Do not pre-create speculative lessons. Milestone context pages do not get separate lessons files.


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
- [ ] Large owned-feature projection/database staging and build-job integration.
- [ ] Full regional/national engine builds, coastline/cartography and publication.
- [ ] Source rights/quality/admission, national operator and production gates.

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
- [ ] Large database staging, engine jobs/builds and full source/India acceptance.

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
- [ ] Resumable native engine jobs, measured regional engine builds.
- [ ] National/source/operator admission and original/whole-unit acceptance.

`make osm-staging-test` reuses immutable prepared/projection fixtures after exact
hash verification; `make osm-input-test` preserves the original small SQL suite.
Current scoped evidence and retained first failures are in implementation.md and
execution `osm_regional_staging`. No original scenario status is promoted. Storage
is an engineering accounting bound, not a filesystem reservation; no new actual
PostGIS disk-exhaustion or browser/production acceptance is claimed.

## Bounded native engine job continuation — 25 October 2026

`make engine-jobs-test` verifies the separate Go native Valhalla job consumer of
regional PBF preparation. Nine tiny native inventories include real native-child/
cgroup kill, retained attempt and rebuild, completed output reuse, exact fresh/
resumed graphs, independent 1,735 m route, corruption/identity/no-clobber refusal
and actual filesystem exhaustion. Current shared CI/lifecycle/packaging passes.
See implementation.md and execution `native_engine_jobs` for exact evidence,
coverage/reuse, first failures and canonical/final status. Regional-size builds,
native tile/search adapters, source/national/operator/cartography/publication/
India/device/production/full original/whole-unit acceptance remain open. Recovery
is at native job boundaries; partial internal Valhalla stages are rebuilt.


## Regional engine batch continuation — 25 October 2026

The user requested four related items before shared tests. Group synthetic regional
build measurement, native-kill recovery/integrity, native deadline/quota refusal
and strict retries, and independent regional routing in the existing job harness.
Share exact-current compiled inputs and one immutable preparation, preserving
mutable fault isolation and every earlier assertion. Run shared gates once after
the batch and permit exact-current prerequisite reuse under AUTOMATION.md. Current
bounded verification is recorded in implementation.md; native tile/search jobs
and source/national/operator/publication/whole-unit gates remain separate.

### Native tile job continuation — 25 October 2026

Continue P04-W04/W05 by reusing the existing durable engine-job runner with a
separate pinned Planetiler policy and the unchanged OG08 basemap profile. Group
fixed build, actual process recovery, immutable retry/failure controls and full
independent decoded-output verification into one batch. Source/cartographic/
publication admission and larger/national capacity remain separate. Nominatim's
separate database build-job lifecycle follows this bounded tile continuation.
See implementation.md for mandatory coverage/runtime preflight and actual proof.

## User-combined search jobs and larger-build batch — 25 October 2026

The user combined the next durable-search job slice and bounded larger-workload
measurements into one four-item engineering batch. Reuse the existing native-job
runner and Nominatim lifecycle with separate private PostgreSQL scratch; then
measure explicitly declared larger routing, tile and search fixtures. Share only
verified immutable compiler/input prerequisites, isolate mutable jobs/databases,
and run one required shared CI/lifecycle/packaging selection after final code.
Use `make search-scale-jobs-test`; its resume mode requires exact current report,
source and artifact hashes. Regional/national/source/cartographic/publication,
India/operator/device/production/full original and whole-unit gates retain their
existing dependencies and status. This does not unlock identity or the supplement.


## Actual Bengaluru development pilot — 26 October 2026

The retained actual 12 MB / 1,676,914-element region passes native tile/routing/search builds, independent source route/POI checks, complete 60-tile decoding and fresh native search-dump restore under measured bounded resources. First failed wrapper and separately verified completed-stage reuse stay distinct. See implementation.md and evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json / evidence/P04/actual-region-verification/20261025T185650.189613Z/report.json. Original durable-worker synthetic-only gates, source manifests, uploads and whole-unit/original scenario states remain intact. No national/coastline/cartographic/India/source/production acceptance follows.
