# OG19 — GenericMetadataAndTemplates

**Type:** feature. **Scope:** core. **Status:** in progress; P10-W01 and P10-W03 maps slices verified; full original acceptance remains open. **Milestones:** P10.

## Current checkpoint — 21 October 2026

P10-W01 metadata/template contracts and P10-W03 editor/lifecycle maps engineering
are verified. Arbitrary raw JSON, optional typed forms/schema builder, pinned
history, effective dates and separate publisher approval are implemented for
canonical area subjects. Corrections become private drafts. Strong preconditions,
current grants and exact retry targets protect concurrency and draft recovery.
The bounded HTTP adapter remains unmounted in default product binaries.

[Implementation](implementation.md), [canonical W03 proof](../../../evidence/P10/P10-W03/manifest.json)
and [API/runner guide](../../../docs/development/METADATA-EDITOR.md) retain actual
commands/hashes and failures. Fourteen native inventories/restart, 70 metadata
browser cells and all 650 affected browser cells pass. Current CI passes 131 active
plus four retained-baseline Go race methods; seventeen-migration database and
required road/area/permission/control/lifecycle/packaging regressions pass.
Eighty-seven predecessor proof versions and exact previous sources are retained.

Full original scenarios, road/saved-route metadata adapters, enrichment/rebinding,
product identity/private/session, source/India, physical devices and production
acceptance remain open. Fixed principals and injected denial are narrower fixtures.
No new human resource or whole-unit lessons file is due. Next safe maps work is
P10-W04 / OG21 under P10-W01/P09-W05 engineering prerequisites; identity stays
last and source/corpus/language follow-up stays parked. Historical W01 observations
remain in the implementation record.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Own common value/template/revision/publication contract. Area-owned data stays in spatial service; shared types do not grant cross-service writes.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P10 — Extensible metadata, road subjects and saved routes](../../milestones/P10.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P10-W01 | Implement subject/metadata-record/revision and optional template contracts | Untemplated arbitrary JSON and typed template fields both work; no contractor-only mandatory fields |
| P10-W03 | Implement editor forms, optional schema builder, history, effective dates and publication | New custom fields need no DB migration; invalid types/oversize rejected; prior values retained |

## Exact dependencies

- `P10-W01` depends on `P03-W04`, `P05-W05`.
- `P10-W03` depends on `P10-W01`, `P06-W04`.

### Cross-folder prerequisites

- `P03-W04` — [OG04 / Add forward SQL migrations, service DB roles and deterministic fixture seed](../../02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md)
- `P05-W05` — [OG05 / Verify revocation, inactive accounts, cache isolation and session failure UX](../../02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md)
- `P06-W04` — [OG09 / Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities](../../04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/plan.md)

### Downstream consumers

- `P10-W02` — [OG20](../OG20_RoadSectionIdentityAndBinding/plan.md)
- `P10-W04` — [OG21](../OG21_SavedRoutesAndAnnotations/plan.md)
- `P10-W05` — [OG22](../OG22_MetadataEnrichmentAndCorrections/plan.md)
- `P13-W01` — [OG07](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W01["P10-W01: Implement subject/metadata-record/revision and optional template contracts"]
    READY -->|Yes| P10_W01
    P10_W03["P10-W03: Implement editor forms, optional schema builder, history, effective dates and publication"]
    P10_W01 --> P10_W03
    P10_W03 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **22** scenario procedures in [validation.md](validation.md); **2** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
