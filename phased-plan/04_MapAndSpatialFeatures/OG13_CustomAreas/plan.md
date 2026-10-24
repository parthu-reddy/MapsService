# OG13 — CustomAreas

**Type:** feature. **Scope:** core. **Status:** P08-W01 draft/schema, P08-W02 read-only geometry and P08-W03 editor/resource and P08-W04 canonical revision and P08-W05 saved-editor and P08-W06 maps-only acceptance slices verified; product/identity and full original acceptance remain open. **Milestones:** P08.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P08 — Custom-area studio and secure spatial queries](../../milestones/P08.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P08-W01 | Add area/revision/grant schemas and typed name/address/metadata contracts | Private default; owner required; idempotency and bounds validated |
| P08-W02 | Implement server geometry/coverage validation and geodesic metrics | Holes/parts preserved; self-intersection and outside-coverage errors are useful |
| P08-W03 | Implement drawing, edits, undo, import/export and repair preview | Saved canonical geometry round-trips; repair requires explicit acceptance |
| P08-W04 | Add CRUD/history, optimistic concurrency, archive/restore and point queries | Stale ETag cannot overwrite; boundary points follow covers contract |
| P08-W05 | Integrate authorised overlays, read-your-write and permission-aware UI | Reload retains record; revoked/non-owner users cannot inspect geometry or metadata |
| P08-W06 | Run area E2E, mobile/keyboard and complexity/abuse acceptance | Huge/malformed payloads fail before expensive processing; legitimate drafts survive session expiry |

## Exact dependencies

- `P08-W01` depends on `P03-W04`, `P05-W05`.
- `P08-W02` depends on `P08-W01`, `P04-W02`.
- `P08-W03` depends on `P08-W02`, `P02-W03`, `P06-W04`.
- `P08-W04` depends on `P08-W02`.
- `P08-W05` depends on `P08-W03`, `P08-W04`, `P06-W05`.
- `P08-W06` depends on `P08-W05`.

### Cross-folder prerequisites

- `P02-W03` — [OG03 / Exercise Terra Draw adapter against the pinned MapLibre pair](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)
- `P03-W04` — [OG04 / Add forward SQL migrations, service DB roles and deterministic fixture seed](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P04-W02` — [OG06 / Import postal directory, boundaries and coverage with provenance](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P05-W05` — [OG05 / Verify revocation, inactive accounts, cache isolation and session failure UX](../../02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md)
- `P06-W04` — [OG09 / Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities](../OG09_MapExperienceAndFeatureInspection/plan.md)
- `P06-W05` — [OG10 / Add private overlay adapter, revision refresh and style-switch reconstruction](../OG10_PrivateOverlays/plan.md)

### Downstream consumers

- `P12-W01` — [OG24](../../06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md)
- `P15-W05` — [OG32](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P08_W01["P08-W01: Add area/revision/grant schemas and typed name/address/metadata contracts"]
    READY -->|Yes| P08_W01
    P08_W02["P08-W02: Implement server geometry/coverage validation and geodesic metrics"]
    P08_W01 --> P08_W02
    P08_W03["P08-W03: Implement drawing, edits, undo, import/export and repair preview"]
    P08_W02 --> P08_W03
    P08_W04["P08-W04: Add CRUD/history, optimistic concurrency, archive/restore and point queries"]
    P08_W02 --> P08_W04
    P08_W05["P08-W05: Integrate authorised overlays, read-your-write and permission-aware UI"]
    P08_W03 --> P08_W05
    P08_W04 --> P08_W05
    P08_W06["P08-W06: Run area E2E, mobile/keyboard and complexity/abuse acceptance"]
    P08_W05 --> P08_W06
    P08_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **43** scenario procedures in [validation.md](validation.md); **6** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
