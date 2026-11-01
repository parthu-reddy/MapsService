# OG32 — EvidenceDossierAndRunbookReview

**Type:** work_type. **Scope:** core. **Status:** in progress; isolated planner guards and the original four-topic source-semantics review pass. Full dossier/runbook, underlying feature and work-package acceptance remain open. **Milestones:** P15.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Preserve the full required-core dependency closure and source-feature audit.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P15 — Security, resilience and India launch acceptance](../../milestones/P15.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P15-W05 | Produce requirement-to-test-to-evidence dossier and rehearse incident runbooks | Every mandatory R has traceable passing result; designated owner can operate recovery |
| P15-W07 | Audit every original requested feature and clarification against contracts, work packages and stored evidence | No source feature silently dropped or declared complete from a plan; proposed semantic/performance changes and future activations explicitly identified |

## Exact dependencies

- `P15-W05` depends on `P15-W01`, `P15-W02`, `P15-W03`, `P15-W04`, `P14-W06`, `P02-W07`, `P03-W05`, `P03-W06`, `P08-W06`, `P07-W06`.
- `P15-W07` depends on `P15-W05`, `P10-W07`, `P11-W05`.

### Cross-folder prerequisites

- `P02-W07` — [OG03 / Record ADRs, limitations, reproducible commands and version lock](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P03-W05` — [OG04 / Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P03-W06` — [OG04 / Implement/document doctor, dev-up/down, migrate, fixtures and validate commands](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P07-W06` — [OG12 / Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON](../../04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/plan.md)
- `P08-W06` — [OG13 / Run area E2E, mobile/keyboard and complexity/abuse acceptance](../../04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md)
- `P10-W07` — [OG23 / Integrate typed authorised routing controls, approval/withdrawal and graph/time/profile-scoped compilation](../../05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md)
- `P11-W05` — [OG15 / Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately](../../04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md)
- `P14-W06` — [OG28 / Establish capacity envelope, autoscale/rate limits and measured regional cost model](../OG28_PerformanceAndCapacity/plan.md)
- `P15-W01` — [OG29 / Complete threat model, dependency review and API/upload/cache penetration scenarios](../OG29_SecurityAcceptance/plan.md)
- `P15-W02` — [OG30 / Exercise encrypted backups, PITR and environment/region restore](../OG30_RecoveryAndResilienceAcceptance/plan.md)
- `P15-W03` — [OG30 / Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills](../OG30_RecoveryAndResilienceAcceptance/plan.md)
- `P15-W04` — [OG31 / Complete source/licence, privacy, metadata-publication and geographic acceptance](../OG31_SourcePrivacyAndGeographicAcceptance/plan.md)

### Downstream consumers

- `P15-W06` — [OG33](../OG33_ProductionReleaseDecision/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W05["P15-W05: Produce requirement-to-test-to-evidence dossier and rehearse incident runbooks"]
    READY -->|Yes| P15_W05
    P15_W07["P15-W07: Audit every original requested feature and clarification against contracts, work packages and stored evidence"]
    P15_W05 --> P15_W07
    P15_W07 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **5** scenario procedures in [validation.md](validation.md); **3** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
