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

# OG14 — RoutingAndDirections

**Type:** feature. **Scope:** core. **Status:** in progress; P09-W01 locally verified, P09-W02 inactive maps candidate slice verified; P09-W03 inactive synthetic coverage slice and P09-W04 four-profile and P09-W05 directions maps slices verified; full acceptance remains open. **Milestones:** P09.

The [implementation record](implementation.md) owns current commands, inputs,
first failures and limits. Tiny inactive candidates do not close original full
scenario/source/profile/production gates. Identity stays deferred under the
maps-first implementation schedule; original full dependencies below are retained.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P09 — Routing, profiles and directions](../../milestones/P09.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P09-W01 | Build versioned graph artefacts and candidate serving pool | Source/config/engine hashes recorded; status tied to actual graph availability |
| P09-W02 | Implement bounded first-party routing adapter and capability discovery | Only validated modes/options accepted; coordinate conversion and units exact |
| P09-W03 | Implement input/snapped/path coverage and no-route states | A route leaving admitted coverage cannot be returned as supported |
| P09-W04 | Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately | One-way, restrictions, flyovers, carriageways, access and truck dimensions pass corpus |
| P09-W05 | Build route panel, alternatives, instructions, waypoint editing and cancellation | Selected path/instructions correspond; stale requests cannot replace a newer result |
| P09-W06 | Run reviewed India route corpus and short/long/dense/unreachable measurements | Mandatory legality failures zero; engine errors distinguished from genuine no-route |

## Exact dependencies

- `P09-W01` depends on `P04-W04`, `P02-W04`.
- `P09-W02` depends on `P09-W01`, `P05-W05`.
- `P09-W03` depends on `P09-W02`, `P04-W02`.
- `P09-W04` depends on `P09-W03`.
- `P09-W05` depends on `P09-W04`, `P06-W04`.
- `P09-W06` depends on `P09-W05`, `P04-W06`.

### Cross-folder prerequisites

- `P02-W04` — [OG03 / Test Valhalla routes, matching, matrix and route-edge extraction on fixtures](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P04-W02` — [OG06 / Import postal directory, boundaries and coverage with provenance](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P04-W04` — [OG06 / Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P04-W06` — [OG06 / Produce admitted source release manifests and compatible dataset pointers](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P05-W05` — [OG05 / Verify revocation, inactive accounts, cache isolation and session failure UX](../../02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md)
- `P06-W04` — [OG09 / Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities](../OG09_MapExperienceAndFeatureInspection/plan.md)

### Downstream consumers

- `P10-W02` — [OG20](../../05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/plan.md)
- `P10-W04` — [OG21](../../05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/plan.md)
- `P10-W07` — [OG23](../../05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md)
- `P12-W01` — [OG24](../../06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md)
- `P12-W03` — [OG17](../OG17_BoundedRoutingAnalyses/plan.md)
- `P13-W03` — [OG07](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)
- `P15-W04` — [OG31](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md)

## External gates

- `G-COVERAGE-SOURCE`: Approved official coverage/political product and terms admitted.
- `G-DATA-RIGHTS`: Exact production use/publication terms and applicable operator obligations established.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P09_W01["P09-W01: Build versioned graph artefacts and candidate serving pool"]
    READY -->|Yes| P09_W01
    P09_W02["P09-W02: Implement bounded first-party routing adapter and capability discovery"]
    P09_W01 --> P09_W02
    P09_W03["P09-W03: Implement input/snapped/path coverage and no-route states"]
    P09_W02 --> P09_W03
    P09_W04["P09-W04: Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately"]
    P09_W03 --> P09_W04
    P09_W05["P09-W05: Build route panel, alternatives, instructions, waypoint editing and cancellation"]
    P09_W04 --> P09_W05
    P09_W06["P09-W06: Run reviewed India route corpus and short/long/dense/unreachable measurements"]
    P09_W05 --> P09_W06
    P09_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **30** scenario procedures in [validation.md](validation.md); **1** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
