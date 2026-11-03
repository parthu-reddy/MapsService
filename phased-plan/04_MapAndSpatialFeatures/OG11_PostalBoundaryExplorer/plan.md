# OG11 — PostalBoundaryExplorer

**Type:** feature. **Scope:** core. **Status:** in progress; P07-W01/W02/W03 locally verified; W04 public maps implementation verified. Full W04 acceptance waits on the original P06-W04 dependency and all original gates. **Milestones:** P07.

See [actual W01 implementation and evidence](implementation.md). P07-W04 now has 80 fresh root/subpath explorer cells, 120 map and 70 foundation regressions, current CI and scoped native proof. P07-T030 five-stratum actual-source sample acceptance now passes under the recorded baseline. Full W05 rollout/cross-phase dependencies and production remain open. Continue independent P07-W06 / OG12 maps engineering under the maps-first schedule.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P07 — Postal topology API and explorer](../../milestones/P07.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P07-W01 | Implement code/directory/geometry states and country-qualified APIs | Unknown, geometry unavailable, incomplete and complete-empty states differ |
| P07-W02 | Build exact relationship graph, corner relations and separate quality diagnostics | GEO all fixtures pass; no duplicate/self relation; lengths and symmetry correct |
| P07-W03 | Implement versioned cache/fallback, query bounds and response schemas | Cache loss returns same data; source/release mismatch is rejected |
| P07-W04 | Build select/search/highlight/sidebar neighbour explorer | Edges/corners visually distinguished; accessible list and shared lengths match API |
| P07-W05 | Review actual India sample pairs and establish production acceptance set | No hard-coded Bengaluru list without source evidence; coverage gaps displayed honestly |

## Exact dependencies

- `P07-W01` depends on `P04-W02`.
- `P07-W02` depends on `P07-W01`, `P02-W06`.
- `P07-W03` depends on `P07-W02`.
- `P07-W04` depends on `P07-W03`, `P06-W04`.
- `P07-W05` depends on `P07-W04`, `P04-W06`.

### Cross-folder prerequisites

- `P02-W06` — [OG03 / Measure postal exact-topology candidates and small representative spatial queries](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P04-W02` — [OG06 / Import postal directory, boundaries and coverage with provenance](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P04-W06` — [OG06 / Produce admitted source release manifests and compatible dataset pointers](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P06-W04` — [OG09 / Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities](../OG09_MapExperienceAndFeatureInspection/plan.md)

### Downstream consumers

- `P07-W06` — [OG12](../OG12_BoundedSpatialRelations/plan.md)
- `P11-W02` — [OG15](../OG15_LocationSearchAndPOIs/plan.md)
- `P12-W01` — [OG24](../../06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md)
- `P15-W04` — [OG31](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md)

## External gates

- `G-POSTAL-SOURCE`: Official postal original and metadata acquired; provenance, permission and quality admitted.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P07_W01["P07-W01: Implement code/directory/geometry states and country-qualified APIs"]
    READY -->|Yes| P07_W01
    P07_W02["P07-W02: Build exact relationship graph, corner relations and separate quality diagnostics"]
    P07_W01 --> P07_W02
    P07_W03["P07-W03: Implement versioned cache/fallback, query bounds and response schemas"]
    P07_W02 --> P07_W03
    P07_W04["P07-W04: Build select/search/highlight/sidebar neighbour explorer"]
    P07_W03 --> P07_W04
    P07_W05["P07-W05: Review actual India sample pairs and establish production acceptance set"]
    P07_W04 --> P07_W05
    P07_W05 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **31** scenario procedures in [validation.md](validation.md); **3** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
