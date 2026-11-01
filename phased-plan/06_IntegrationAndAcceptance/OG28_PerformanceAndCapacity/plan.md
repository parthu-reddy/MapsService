# OG28 — PerformanceAndCapacity

**Type:** work_type. **Scope:** core. **Status:** in progress for scoped acceptance review. Benchmark-contract, tile/range accounting, open-arrival generator validation and reproducible evidence/failure-veto procedures pass in their declared diagnostic scopes. Representative rated load, tuning, soak and capacity/operator work remain open. **Milestones:** P14.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep one rated-capacity work type, but require final benchmark evidence to match post-tuning code/config/data.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P14 — Capacity and performance hardening](../../milestones/P14.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P14-W01 | Freeze benchmark environment, request corpus, mixture and data/version metadata | Results reproducible; server and network-inclusive latencies separate |
| P14-W02 | Run warm/cold/hotspot tests and query-plan/memory profiling | Serving database/engine pool limits visible; no unbounded connection growth |
| P14-W03 | Run rated-load, step-stress, recovery and eight-hour soak | Error/latency budgets pass; backpressure/429 recover cleanly; memory/disk do not drift; final accepted runs match the post-tuning code/config/data/workload context |
| P14-W04 | Tune indexes, tile generalisation, caches and bounded batch metadata fetch | Same GEO/AUTHZ/META/ROUTE results before and after optimisation |
| P14-W05 | Measure real browser viewport/panning/editing across agreed devices/networks | Frame time, long tasks, memory and usable-view targets recorded; revalidate affected client measurements after final renderer/style/data/config changes |
| P14-W06 | Establish capacity envelope, autoscale/rate limits and measured regional cost model | Published load rating justified; no fixed all-India RAM/cost assertion without build sizes; server and client proof names the final release and rejects stale affected evidence |

## Exact dependencies

- `P14-W01` depends on `P12-W06`, `P13-W06`.
- `P14-W02` depends on `P14-W01`.
- `P14-W03` depends on `P14-W02`, `P14-W04`.
- `P14-W04` depends on `P14-W02`.
- `P14-W05` depends on `P14-W01`.
- `P14-W06` depends on `P14-W03`, `P14-W04`, `P14-W05`.

### Cross-folder prerequisites

- `P12-W06` — [OG26 / Run full vertical E2E with real service dependencies and reviewed fixtures](../OG26_VerticalEndToEndAcceptance/plan.md)
- `P13-W06` — [OG07 / Execute update, bad-release rejection and rollback drill](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)

### Downstream consumers

- `P15-W03` — [OG30](../OG30_RecoveryAndResilienceAcceptance/plan.md)
- `P15-W05` — [OG32](../OG32_EvidenceDossierAndRunbookReview/plan.md)
- `P17-W04` — [OG35](../../07_FutureExtensions/OG35_SatelliteAndHybrid/plan.md)

## External gates

- `G-PRODUCTION-WORKLOAD-BUDGET`: Operator workload/budget agreed before production capacity commitment.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P14_W01["P14-W01: Freeze benchmark environment, request corpus, mixture and data/version metadata"]
    READY -->|Yes| P14_W01
    P14_W02["P14-W02: Run warm/cold/hotspot tests and query-plan/memory profiling"]
    P14_W01 --> P14_W02
    P14_W03["P14-W03: Run rated-load, step-stress, recovery and eight-hour soak"]
    P14_W02 --> P14_W03
    P14_W04 --> P14_W03
    P14_W04["P14-W04: Tune indexes, tile generalisation, caches and bounded batch metadata fetch"]
    P14_W02 --> P14_W04
    P14_W05["P14-W05: Measure real browser viewport/panning/editing across agreed devices/networks"]
    P14_W01 --> P14_W05
    P14_W06["P14-W06: Establish capacity envelope, autoscale/rate limits and measured regional cost model"]
    P14_W03 --> P14_W06
    P14_W04 --> P14_W06
    P14_W05 --> P14_W06
    P14_W06 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **24** scenario procedures in [validation.md](validation.md); **3** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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
