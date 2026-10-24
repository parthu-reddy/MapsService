# OG26 — VerticalEndToEndAcceptance

**Type:** work_type. **Scope:** core. **Status:** planned; implementation not started. **Milestones:** P12.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P12 — Complete workflows, terrain and bounded advanced features](../../milestones/P12.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P12-W06 | Run full vertical E2E with real service dependencies and reviewed fixtures | No mock-only capability counted; public and editor workflows pass after restarts |

## Exact dependencies

- `P12-W06` depends on `P12-W01`, `P12-W02`, `P12-W03`, `P12-W04`, `P12-W05`, `P10-W07`, `P07-W06`.

### Cross-folder prerequisites

- `P07-W06` — [OG12 / Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON](../../04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/plan.md)
- `P10-W07` — [OG23 / Integrate typed authorised routing controls, approval/withdrawal and graph/time/profile-scoped compilation](../../05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md)
- `P12-W01` — [OG24 / Complete search/POI/PIN/area/metadata/saved-route workflows and safe map-view links](../OG24_IntegratedUserJourneys/plan.md)
- `P12-W02` — [OG16 / Add admitted terrain/hillshade assets and honest imagery capability state](../../04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/plan.md)
- `P12-W03` — [OG17 / Expose bounded matrix, isochrone, matching, stop ordering and data-gated route elevation profiles](../../04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md)
- `P12-W04` — [OG18 / Implement source/layer/style catalogue, candidate preview, admission/publish/revert and job/rebinding review](../../04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/plan.md)
- `P12-W05` — [OG25 / Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility](../OG25_ClientAccessibilityAndCompatibility/plan.md)

### Downstream consumers

- `P14-W01` — [OG28](../OG28_PerformanceAndCapacity/plan.md)
- `P15-W01` — [OG29](../OG29_SecurityAcceptance/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W06["P12-W06: Run full vertical E2E with real service dependencies and reviewed fixtures"]
    READY -->|Yes| P12_W06
    P12_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **1** scenario procedures in [validation.md](validation.md); **10** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
