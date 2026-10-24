# OG02 — SourceFeasibilityAndRights

**Type:** work_type. **Scope:** core. **Status:** in progress; source-intake W01 locally verified, actual-source gates open. **Milestones:** P01.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P01 — Establish source feasibility and permissions](../../milestones/P01.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P01-W01 | Create source/resource/licence manifest schema and immutable storage convention | Original and transformed objects cannot be confused; required fields validated |
| P01-W02 | Acquire official postal directory/boundary resource and exact metadata/terms | Original bytes/hash obtained, or acquisition remains explicitly blocked; no fabricated pass |
| P01-W03 | Acquire approved coverage/political and administrative data | Product/version/terms and country coverage documented |
| P01-W04 | Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake | Each source has a clear development/production role; free-form editor records need no construction-specific source |
| P01-W05 | Produce feasibility dossier: counts, sample geography, costs and source blockers | Each production dataset passes all four admission gates or is a named launch blocker |

## Exact dependencies

- `P01-W01` depends on `P00-W01`.
- `P01-W02` depends on `P01-W01`.
- `P01-W03` depends on `P01-W01`.
- `P01-W04` depends on `P01-W01`.
- `P01-W05` depends on `P01-W02`, `P01-W03`, `P01-W04`.

### Cross-folder prerequisites

- `P00-W01` — [OG01 / Freeze requirement manifest with original-feature checklist, hosting additions and core/future classifications](../OG01_RequirementsAndScope/plan.md)

### Downstream consumers

- `P04-W01` — [OG06](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P04-W06` — [OG06](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P15-W04` — [OG31](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md)

## External gates

- `G-COVERAGE-SOURCE`: Approved official coverage/political product and terms admitted.
- `G-POSTAL-SOURCE`: Official postal original and metadata acquired; provenance, permission and quality admitted.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P01_W01["P01-W01: Create source/resource/licence manifest schema and immutable storage convention"]
    READY -->|Yes| P01_W01
    P01_W02["P01-W02: Acquire official postal directory/boundary resource and exact metadata/terms"]
    P01_W01 --> P01_W02
    P01_W03["P01-W03: Acquire approved coverage/political and administrative data"]
    P01_W01 --> P01_W03
    P01_W04["P01-W04: Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake"]
    P01_W01 --> P01_W04
    P01_W05["P01-W05: Produce feasibility dossier: counts, sample geography, costs and source blockers"]
    P01_W02 --> P01_W05
    P01_W03 --> P01_W05
    P01_W04 --> P01_W05
    P01_W05 --> CHECK["Run owned scenarios and participating regressions"]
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

## Actual progress and required input

Read [implementation.md](implementation.md) for actual tooling evidence and source findings, and [human-responsibility.md](HumanResponsibility/human-responsibility.md) for the exact outstanding human steps. The phase is not complete.
