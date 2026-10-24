# OG08 — PublicMapHosting

**Priority — 20 October 2026:** this is the active maps-first work. P06-W01/W02/W03 are locally verified on tiny owned fixtures. Continue with
OG09 P06-W04. Public maps work does not
wait for new login/session development. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md);
private overlay/identity integration stays at the end. No new application result
is claimed by this scheduling amendment.


**Type:** feature. **Scope:** core. **Status:** in progress; P06-W01/W02/W03 locally verified in synthetic engineering scope. **Milestones:** P06.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Own the public schema/archive/assets/server chain. P06-W06 is a separate integration-acceptance owner so public hosting does not depend on its own downstream private-overlay consumers.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P06 — Deliver the first complete self-hosted map slice](../../milestones/P06.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P06-W01 | Implement tile schema/profile and reproducible regional archive build | Representative tiles contain expected layers, IDs and geometry |
| P06-W02 | Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers | Read-only role; public schema/style agreement; correct 200/206/304 and no private catalogue leakage |
| P06-W03 | Bundle streets/dark styles, fonts, glyphs, sprites and attribution | No runtime third-party map/font fetch; required Indian glyph fixtures render |

## Exact dependencies

- `P06-W01` depends on `P02-W02`, `P04-W04`.
- `P06-W02` depends on `P06-W01`, `P03-W03`.
- `P06-W03` depends on `P06-W01`.

### Cross-folder prerequisites

- `P02-W02` — [OG03 / Build and render a tiny Planetiler archive through Martin with matching styles](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P03-W03` — [OG04 / Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P04-W04` — [OG06 / Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)

### Downstream consumers

- `P06-W04` — [OG09](../OG09_MapExperienceAndFeatureInspection/plan.md)
- `P17-W02` — [OG35](../../07_FutureExtensions/OG35_SatelliteAndHybrid/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W01["P06-W01: Implement tile schema/profile and reproducible regional archive build"]
    READY -->|Yes| P06_W01
    P06_W02["P06-W02: Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers"]
    P06_W01 --> P06_W02
    P06_W03["P06-W03: Bundle streets/dark styles, fonts, glyphs, sprites and attribution"]
    P06_W01 --> P06_W03
    P06_W02 --> CHECK["Run owned scenarios and participating regressions"]
    P06_W03 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **19** scenario procedures in [validation.md](validation.md); **1** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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

Current implementation, evidence, failures and next action: [implementation.md](implementation.md). Full owner acceptance remains open.
