# OG03 — TechnologyProofAndVersionLock

**Type:** work_type. **Scope:** core. **Status:** in progress; compatibility probes implemented, complete acceptance open. **Milestones:** P02.

Actual commands, results, candidate gaps and remaining work are recorded in
[implementation.md](implementation.md). The source requirements and acceptance
procedures below remain unchanged; a supporting experiment is not full acceptance.

## Current local architecture correction — 24 October 2026

The local fixture default now selects the preserved immutable native ARM64 PostGIS
image. Existing selected database/authority/restart, SQL/Martin, four Chromium
editor checks and lifecycle/current CI/packaging pass; canonical/final recording
is tracked in [implementation](implementation.md). This does not change the
original production architecture candidates, migrate existing volumes, promote
original scenario statuses or close W07/whole-P02/device/source/India acceptance.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Experiments and final ADR lock are one work type; W08 still precedes W07 through dependencies.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P02 — Retire high-risk technology assumptions](../../milestones/P02.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P02-W01 | Resolve dependency versions/digests and local/production architecture matrix | Images start; extension/client/format compatibility passes |
| P02-W02 | Build and render a tiny Planetiler archive through Martin with matching styles | Tiles decode; roads/labels render; asset network stays operator-controlled |
| P02-W03 | Exercise Terra Draw adapter against the pinned MapLibre pair | Polygon, holes, parts, vertex edits, undo, touch and style switching preserve geometry |
| P02-W04 | Test Valhalla routes, matching, matrix and route-edge extraction on fixtures | Endpoint names, coordinate precision, profiles and ordered graph bindings verified |
| P02-W05 | Prove extensible metadata and road-section association on parallel-road/flyover/partial-edge fixtures | Diverse arbitrary records attach only to intended subjects/sections and matched route intervals |
| P02-W06 | Measure postal exact-topology candidates and small representative spatial queries | GEO fixture outcomes exact; no tolerance-created adjacency |
| P02-W07 | Record ADRs, limitations, reproducible commands and version lock | No dependency/engine/editor choice depends solely on the input report's assertions |
| P02-W08 | Prove explicit original routing controls on known alternate-corridor fixtures using the pinned engine | Vehicle/profile rules, polygon exclusions and advertised segment-cost controls act before pathfinding; unsupported required controls stay open, not silently removed |

## Exact dependencies

- `P02-W01` depends on `P00-W05`.
- `P02-W02` depends on `P02-W01`.
- `P02-W03` depends on `P02-W01`.
- `P02-W04` depends on `P02-W01`.
- `P02-W05` depends on `P02-W04`.
- `P02-W06` depends on `P02-W01`.
- `P02-W07` depends on `P02-W02`, `P02-W03`, `P02-W04`, `P02-W05`, `P02-W06`, `P02-W08`.
- `P02-W08` depends on `P02-W04`, `P02-W05`.

### Cross-folder prerequisites

- `P00-W05` — [OG01 / Produce initial ADRs, blocker ledger, task/evidence schema and completion states](../OG01_RequirementsAndScope/plan.md)

### Downstream consumers

- `P03-W01` — [OG04](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P03-W03` — [OG04](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P04-W04` — [OG06](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P06-W01` — [OG08](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md)
- `P07-W02` — [OG11](../../04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md)
- `P08-W03` — [OG13](../../04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md)
- `P09-W01` — [OG14](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P10-W02` — [OG20](../../05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/plan.md)
- `P10-W07` — [OG23](../../05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md)
- `P15-W05` — [OG32](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P02_W01["P02-W01: Resolve dependency versions/digests and local/production architecture matrix"]
    READY -->|Yes| P02_W01
    P02_W02["P02-W02: Build and render a tiny Planetiler archive through Martin with matching styles"]
    P02_W01 --> P02_W02
    P02_W03["P02-W03: Exercise Terra Draw adapter against the pinned MapLibre pair"]
    P02_W01 --> P02_W03
    P02_W04["P02-W04: Test Valhalla routes, matching, matrix and route-edge extraction on fixtures"]
    P02_W01 --> P02_W04
    P02_W05["P02-W05: Prove extensible metadata and road-section association on parallel-road/flyover/partial-edge fixtures"]
    P02_W04 --> P02_W05
    P02_W06["P02-W06: Measure postal exact-topology candidates and small representative spatial queries"]
    P02_W01 --> P02_W06
    P02_W07["P02-W07: Record ADRs, limitations, reproducible commands and version lock"]
    P02_W02 --> P02_W07
    P02_W03 --> P02_W07
    P02_W04 --> P02_W07
    P02_W05 --> P02_W07
    P02_W06 --> P02_W07
    P02_W08 --> P02_W07
    P02_W08["P02-W08: Prove explicit original routing controls on known alternate-corridor fixtures using the pinned engine"]
    P02_W04 --> P02_W08
    P02_W05 --> P02_W08
    P02_W07 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **22** scenario procedures in [validation.md](validation.md); **1** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
