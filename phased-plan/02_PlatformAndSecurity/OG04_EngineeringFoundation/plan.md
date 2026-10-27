# OG04 — EngineeringFoundation

**Java reuse amendment — 27 October 2026:** the [shared identity/gateway integration plan](../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) controls authentication and ingress. Reuse Java-owned account/session/gateway capabilities; this owner retains its Maps-specific hosting, security or recovery assertions. New integration evidence is required; historical scoped passes remain historical.

**Type:** work_type. **Scope:** core. **Status:** in progress; W01–W06 locally verified in scoped engineering acceptance; whole-unit acceptance open. **Milestones:** P03.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P03 — Build the reproducible engineering foundation](../../milestones/P03.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P03-W01 | Initialise repository, navigation/progress records, formatting and dependency locks | No source documents/large data/secrets overwritten or committed accidentally |
| P03-W02 | Scaffold edge/spatial/routing services, web client and typed OpenAPI contract | Minimal requests validate against the contract; domain boundaries compile |
| P03-W03 | Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract | Fresh environment isolates database/cache; external host/base paths, redirects and certificate-renewal procedure specified |
| P03-W04 | Add forward SQL migrations, service DB roles and deterministic fixture seed | Empty database migrates; repeated fixtures are idempotent; serving role grants are minimal |
| P03-W05 | Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output | Deliberately broken contract/secret fixture fails CI |
| P03-W06 | Implement/document doctor, dev-up/down, migrate, fixtures and validate commands | On a clean workspace doctor reports requirements; dev-down preserves data; destructive reset is explicit |

## Exact dependencies

- `P03-W01` depends on `P00-W05`, `P02-W01`.
- `P03-W02` depends on `P03-W01`.
- `P03-W03` depends on `P03-W01`, `P02-W01`.
- `P03-W04` depends on `P03-W03`.
- `P03-W05` depends on `P03-W02`.
- `P03-W06` depends on `P03-W04`, `P03-W05`.

### Cross-folder prerequisites

- `P00-W05` — [OG01 / Produce initial ADRs, blocker ledger, task/evidence schema and completion states](../../01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md)
- `P02-W01` — [OG03 / Resolve dependency versions/digests and local/production architecture matrix](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md)

### Downstream consumers

- `P04-W01` — [OG06](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P05-W01` — [OG05](../OG05_IdentityAndResourcePermissions/plan.md)
- `P06-W02` — [OG08](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md)
- `P08-W01` — [OG13](../../04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md)
- `P10-W01` — [OG19](../../05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/plan.md)
- `P13-W05` — [OG07](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)
- `P15-W05` — [OG32](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md)
- `P16-W01` — [OG34](../../07_FutureExtensions/OG34_CountryExpansion/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P03_W01["P03-W01: Initialise repository, navigation/progress records, formatting and dependency locks"]
    READY -->|Yes| P03_W01
    P03_W02["P03-W02: Scaffold edge/spatial/routing services, web client and typed OpenAPI contract"]
    P03_W01 --> P03_W02
    P03_W03["P03-W03: Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract"]
    P03_W01 --> P03_W03
    P03_W04["P03-W04: Add forward SQL migrations, service DB roles and deterministic fixture seed"]
    P03_W03 --> P03_W04
    P03_W05["P03-W05: Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output"]
    P03_W02 --> P03_W05
    P03_W06["P03-W06: Implement/document doctor, dev-up/down, migrate, fixtures and validate commands"]
    P03_W04 --> P03_W06
    P03_W05 --> P03_W06
    P03_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **20** scenario procedures in [validation.md](validation.md); **3** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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

## Actual progress

See [implementation.md](implementation.md) for commands, exact code/data hashes, failed/passing evidence and remaining dependencies. [Human responsibility](HumanResponsibility/human-responsibility.md) records fulfilled browser access and the resource workflow; independent work continues.
