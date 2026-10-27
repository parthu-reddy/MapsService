# OG31 — SourcePrivacyAndGeographicAcceptance

**27 October2026 scoped continuation:** XC-T016 and XC-T027 isolated native coverage/diagnostic assertions pass. Source/legal/privacy/operator P15-W04 remains planned with its exact dependencies; no whole-package acceptance.

**Type:** work_type. **Scope:** core. **Status:** in progress for isolated supporting engineering assertions; full original work packages remain planned. **Milestones:** P15.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P15 — Security, resilience and India launch acceptance](../../milestones/P15.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P15-W04 | Complete source/licence, privacy, metadata-publication and geographic acceptance | Operator-specific review complete; unsupported source/geography visibly excluded |

## Exact dependencies

- `P15-W04` depends on `P01-W05`, `P07-W05`, `P09-W06`, `P10-W06`, `P11-W04`.

### Cross-folder prerequisites

- `P01-W05` — [OG02 / Produce feasibility dossier: counts, sample geography, costs and source blockers](../../01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md)
- `P07-W05` — [OG11 / Review actual India sample pairs and establish production acceptance set](../../04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md)
- `P09-W06` — [OG14 / Run reviewed India route corpus and short/long/dense/unreachable measurements](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P10-W06` — [OG22 / Add correction/revocation, graph rebinding and metadata import/export tests](../../05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/plan.md)
- `P11-W04` — [OG15 / Build reviewed multilingual/typo/address corpus and tune relevance](../../04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md)

### Downstream consumers

- `P15-W05` — [OG32](../OG32_EvidenceDossierAndRunbookReview/plan.md)

## External gates

- `G-DATA-RIGHTS`: Exact production use/publication terms and applicable operator obligations established.
- `G-PUBLICATION-RETENTION`: Public user-content/metadata publication, moderation and retention policy adopted.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W04["P15-W04: Complete source/licence, privacy, metadata-publication and geographic acceptance"]
    READY -->|Yes| P15_W04
    P15_W04 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **10** scenario procedures in [validation.md](validation.md); **2** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
