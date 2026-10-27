# OG12 — BoundedSpatialRelations

**27 October2026 scoped continuation:** Seven original bounded candidate TLS procedures now pass; T034 Java/private resource admission, product mounting, actor quotas and whole-unit acceptance remain open. The older unmounted-domain status below describes20October history; the product still remains unmounted.

**Type:** feature. **Scope:** core. **Status:** maps/domain implementation verified; full authenticated acceptance in progress. **Milestones:** P07.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Parent W06 contains two deliverables: relation analysis is primary here, while inline neighbour geometry is a postal API obligation. Extract child checklist responsibilities before physically splitting files; preserve the parent ID.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P07 — Postal topology API and explorer](../../milestones/P07.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P07-W06 | Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON | Exact edge/corner/overlap/gap; source/ACL/complexity/release checks; no silent geometry downgrade or canonical adjacency mutation |

## Current scoped implementation

The maps-first override permits the verified bounded domain slice before final
identity integration. The domain remains unmounted; full authenticated/private
endpoint and all original scenario assertions stay open. Inline canonical postal
neighbour GeoJSON remains the existing OG11/W03 responsibility and is regression
tested here rather than reimplemented. See [actual evidence](implementation.md).

## Exact dependencies

- `P07-W06` depends on `P07-W01`, `P07-W02`, `P05-W05`.

### Cross-folder prerequisites

- `P05-W05` — [OG05 / Verify revocation, inactive accounts, cache isolation and session failure UX](../../02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md)
- `P07-W01` — [OG11 / Implement code/directory/geometry states and country-qualified APIs](../OG11_PostalBoundaryExplorer/plan.md)
- `P07-W02` — [OG11 / Build exact relationship graph, corner relations and separate quality diagnostics](../OG11_PostalBoundaryExplorer/plan.md)

### Downstream consumers

- `P12-W06` — [OG26](../../06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/plan.md)
- `P15-W05` — [OG32](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P07_W06["P07-W06: Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON"]
    READY -->|Yes| P07_W06
    P07_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **8** scenario procedures in [validation.md](validation.md); **2** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
