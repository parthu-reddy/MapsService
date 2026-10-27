# OG05 — IdentityAndResourcePermissions

**Scope amendment — 27 October 2026:** [Reuse the existing Java IdentityService and ApiGateway](../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md). P05-W01–W05 now own integration and Maps permissions; duplicate provider/account/token/gateway construction is removed. Historical scoped passes remain retained; the revised Java path is unverified. The maps-first runtime schedule remains in force.

**Scheduling decision — 20 October 2026:** remaining login/session/account work
and product identity/permission integration are **deferred until core maps
implementation finishes**. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
Preserve historical W01–W05 locally verified results and evidence; full feature/scenario and
whole-unit acceptance remain open. Do not resume this work merely because a maps
task is blocked.


**Type:** work_type. **Scope:** core. **Status:** revised integration pending; old W01–W05 shared engineering is historical; Java integration, feature adapters and whole-unit acceptance remain open. **Milestones:** P05.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P05 — Identity, resource permissions and audit](../../milestones/P05.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P05-W01 | Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals | Combined Java/Go login, logout, expiry, key rotation and privileged authentication work; no tokens in URLs or browser persistent storage |
| P05-W02 | Map verified Java identities to existing Maps ownership, grants and separate publisher permissions | Java identity cannot self-grant Maps authority; viewer, editor A, editor B and publisher matrix passes with current resource grants |
| P05-W03 | Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access | Verified gateway identity and current Maps grants protect every representation; spoofed headers, direct access and expired or revoked machine credentials fail closed |
| P05-W04 | Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits | Java/Go trust and control owners are explicit; mutations audit once; CSRF, replay, origin and payload limits retain safe correlated failures |
| P05-W05 | Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery | Java session or account revocation and current Maps grant revocation deny protected access; private UI clears within the defined bound while public maps remain available |

## Exact dependencies

- `P05-W01` depends on `P03-W02`, `P03-W03`.
- `P05-W02` depends on `P05-W01`, `P00-W02`.
- `P05-W03` depends on `P05-W02`.
- `P05-W04` depends on `P05-W02`.
- `P05-W05` depends on `P05-W03`, `P05-W04`.

### Cross-folder prerequisites

- `P00-W02` — [OG01 / Record public map + approved editors; define publisher/editor/owner permissions](../../01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md)
- `P03-W02` — [OG04 / Scaffold edge/spatial/routing services, web client and typed OpenAPI contract](../OG04_EngineeringFoundation/plan.md)
- `P03-W03` — [OG04 / Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract](../OG04_EngineeringFoundation/plan.md)

### Downstream consumers

- `P06-W05` — [OG10](../../04_MapAndSpatialFeatures/OG10_PrivateOverlays/plan.md)
- `P07-W06` — [OG12](../../04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/plan.md)
- `P08-W01` — [OG13](../../04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md)
- `P09-W02` — [OG14](../../04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md)
- `P10-W01` — [OG19](../../05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/plan.md)
- `P10-W07` — [OG23](../../05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/plan.md)
- `P11-W02` — [OG15](../../04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md)
- `P12-W04` — [OG18](../../04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P05_W01["P05-W01: Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals"]
    READY -->|Yes| P05_W01
    P05_W02["P05-W02: Map verified Java identities to existing Maps ownership, grants and separate publisher permissions"]
    P05_W01 --> P05_W02
    P05_W03["P05-W03: Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access"]
    P05_W02 --> P05_W03
    P05_W04["P05-W04: Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits"]
    P05_W02 --> P05_W04
    P05_W05["P05-W05: Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery"]
    P05_W03 --> P05_W05
    P05_W04 --> P05_W05
    P05_W05 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **32** scenario procedures in [validation.md](validation.md); **5** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
