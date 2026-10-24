# OG35 — SatelliteAndHybrid

**Type:** feature. **Scope:** future_extension. **Status:** planned; implementation not started. **Milestones:** P17.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P17 — Satellite/hybrid imagery extension](../../milestones/P17.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P17-W01 | Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms | Exact selected product rights established; no guessed provider permissions |
| P17-W02 | Generate/validate raster archive or approved COG-serving path | CRS/resampling/no-data/zoom/bounds correct; storage/egress measured |
| P17-W03 | Integrate satellite/hybrid styles and compatible road/label overlays | No missing attribution; source dates/resolution and unavailable coverage visible |
| P17-W04 | Run visual/performance/cost/residency and rollback acceptance | Explicit activation gate passes; arbitrary mounted file cannot enable production imagery |

## Exact dependencies

- `P17-W01` depends on `P00-W01`.
- `P17-W02` depends on `P17-W01`, `P06-W02`.
- `P17-W03` depends on `P17-W02`.
- `P17-W04` depends on `P17-W03`, `P13-W06`, `P14-W01`.

### Cross-folder prerequisites

- `P00-W01` — [OG01 / Freeze requirement manifest with original-feature checklist, hosting additions and core/future classifications](../../01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md)
- `P06-W02` — [OG08 / Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md)
- `P13-W06` — [OG07 / Execute update, bad-release rejection and rollback drill](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)
- `P14-W01` — [OG28 / Freeze benchmark environment, request corpus, mixture and data/version metadata](../../06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md)

### Downstream consumers

- Milestone/final acceptance receives the completed evidence.

## External gates

- `G-IMAGERY-RIGHTS-BUDGET`: Selected imagery product rights/data/budget established.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P17_W01["P17-W01: Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms"]
    READY -->|Yes| P17_W01
    P17_W02["P17-W02: Generate/validate raster archive or approved COG-serving path"]
    P17_W01 --> P17_W02
    P17_W03["P17-W03: Integrate satellite/hybrid styles and compatible road/label overlays"]
    P17_W02 --> P17_W03
    P17_W04["P17-W04: Run visual/performance/cost/residency and rollback acceptance"]
    P17_W03 --> P17_W04
    P17_W04 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **18** scenario procedures in [validation.md](validation.md); **0** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
