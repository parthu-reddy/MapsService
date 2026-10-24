# Supplemental Phase 12 — AlgorithmReferenceBenchmarks

**ID:** `RS12`. **Priority:** `P3_Research`. **Classification:** `missing_research`. **Status:** planned; implementation not started.

## 1. Objective and outcome

Dijkstra, bidirectional, A*/landmark and CH/CCH/multilevel concept baselines described in the report have no separate research harness.

## 2. Scope and activation boundary

Only for algorithm research or a demonstrated need to reconsider the routing strategy; never a requirement to write a new production engine.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 67, 223. [Report](../../../maps-deep-research-report.md).

The baseline uses independent routing fixtures and objective checks, but does not implement a comparative shortest-path algorithm laboratory.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS12:design` → `RS12:implementation` (always); `RS12:implementation` → `RS12:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P02-W04` — **engine_interface_reference**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P02-W08` — **objective_semantics_reference**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P09-W06` — **later_dataset_comparison**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Use small explicit directed weighted graph fixtures with non-negative objective costs, known turn restrictions represented in graph state and independent tiny-instance path enumeration. Record representation limits and licences for any external implementation.
2. Benchmark a correct baseline and supported algorithm variants under equivalent objective/legality semantics. Label CH/CCH/multilevel implementations versus conceptual experiments; do not claim an entire engine family is implemented from a toy simulation.
3. A* heuristics must be admissible under the active metric; changed preference factors can invalidate old lower bounds. Test unreachable, equal-cost, zero-weight and restricted transitions; no negative-cost rule is silently admitted.
4. For customisable methods separate topology/preprocessing, metric customisation and query time. Metric updates invalidate relevant preprocessed structures, and algorithm proofs/compatibility cannot be inferred from one fast fixture.
5. Research results stay outside production request paths. Any production adoption requires new engine feasibility, geographic/security/data quality, capacity, update and road-binding evidence.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS12-W01 | Define equivalent graph/objective fixtures and oracles | Expected legality/cost is independent of the algorithm under test |
| RS12-W02 | Implement selected reference baselines behind one harness | Supported variants identify exact implementation and limitations |
| RS12-W03 | Validate preprocessing and metric-update semantics | No stale inadmissible heuristic or customised metric is reused |
| RS12-W04 | Measure preprocessing, query and memory separately | Results are reproducible with seeds and raw distributions |
| RS12-W05 | Publish bounded research conclusion | No toy benchmark becomes an India production claim |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS12.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Known directed weighted fixtures"] --> B["Independent exact tiny-graph oracle"]
    B --> C["Run equivalent supported algorithm variants"]
    C --> D{"Legality and objective agree?"}
    D -->|No| E["Reject result and preserve failing seed"]
    D -->|Yes| F["Measure preprocessing, customisation and query costs"]
    F --> G["Research conclusion; no automatic production adoption"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS12-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Oracle disagreement, seed, preprocessing/customisation/query timings and research resource bounds.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Preserve failing seed/oracle evidence and terminate isolated research workers; no production algorithm switch.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS12/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

## 17. Risks and unresolved inputs

The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.

## 18. Effort and parallelism

Rough work envelope: 1–3 engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.

Parallel work may prepare isolated fixtures, contracts and UI/config modules after their interfaces are fixed. Activation still waits for all required dependencies and evidence.

## 19. Downstream entry and resume state

Before starting or resuming, read these three phase files, the supplement tracker/audit, owning baseline files and actual lessons from completed prerequisite phases. Record current work, failed checks, versions/releases, external blockers and next safe action. Preserve existing user data and active releases; never reset because of an action counter.

## 20. Actual completion and lessons lifecycle

Create `mistakes_and_improvements.md` only after this entire phase is actually implemented and its required validation completes. Record observed mistakes/near misses, causes, impact, fixes, verification, prevention and evidence. If none were observed, say so honestly at completion. Do not pre-create speculative mistakes files. Later phases read the actual completed-phase lessons.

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

