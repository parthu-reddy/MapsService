# OG22 — MetadataEnrichmentAndCorrections

**Type:** feature. **Scope:** core. **Status:** in progress; P10-W05 and P10-W06 maps engineering verified; full original acceptance remains open. **Milestones:** P10.

## Continuous selected-polyline review — 25 October 2026

A bounded correction continuation replaces endpoint-chord compatibility with
continuous coverage of the selected clipped polyline. Independent curved/closed/
partial/reverse/point/split/gap tests and one existing native fixture extension
own verification; current native/restart/scoped gates and canonical recording pass.
Final integrity status is linked from execution state.
Concurrent test-only work completed before repository runtime changes. This
activates no product identity, engine upgrade or operator/source/India acceptance.

## Template-aware transfer/correction continuation — 25 October 2026

Routing-owned template pins now pass through import and explicit binding
correction with current section/road/template admission before receipt replay.
The original immutable source revision and exact template definition retain
history/units/values; new content is a private draft. The 26-group owning native
inventory/restart, 15-group shared-area regression, transfer schema and telemetry
privacy pass. Scoped domain/workflow/CI/lifecycle/packaging and canonical
recording pass; final integrity status is linked from execution state. See [implementation](implementation.md) for the
coverage/reuse decision and retained evidence. No product mount or whole-unit,
full original/authenticated/source/India/device/operator/production gate closes.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

W06 covers correction/import/export and graph-change invariants/tests; P13-W04 owns release/rebinding orchestration. Identify child responsibilities before moving content.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P10 — Extensible metadata, road subjects and saved routes](../../milestones/P10.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P10-W05 | Enrich route/map responses with permitted matching metadata and generic inspection UI | Record IDs/intervals deduplicated; private/unpublished data never leaks; custom fields do not change path/ETA |
| P10-W06 | Add correction/revocation, graph rebinding and metadata import/export tests | Road split/merge/deletion is reviewed; withdrawn records disappear from new responses/cache |

## Exact dependencies

- `P10-W05` depends on `P10-W02`, `P10-W03`, `P10-W04`.
- `P10-W06` depends on `P10-W05`.

### Cross-folder prerequisites

- `P10-W02` — [OG20 / Implement road/section selection, point/interval scopes and graph-release bindings](../OG20_RoadSectionIdentityAndBinding/plan.md)
- `P10-W03` — [OG19 / Implement editor forms, optional schema builder, history, effective dates and publication](../OG19_GenericMetadataAndTemplates/plan.md)
- `P10-W04` — [OG21 / Implement saved-route identity, immutable path revisions and path-specific annotations](../OG21_SavedRoutesAndAnnotations/plan.md)

### Downstream consumers

- `P12-W01` — [OG24](../../06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md)
- `P12-W04` — [OG18](../../04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/plan.md)
- `P13-W04` — [OG07](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)
- `P15-W04` — [OG31](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W05["P10-W05: Enrich route/map responses with permitted matching metadata and generic inspection UI"]
    READY -->|Yes| P10_W05
    P10_W06["P10-W06: Add correction/revocation, graph rebinding and metadata import/export tests"]
    P10_W05 --> P10_W06
    P10_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **7** scenario procedures in [validation.md](validation.md); **24** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
