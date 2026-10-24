# Supplemental Phase 9 — BoundedStopOptimisation

**ID:** `RS09`. **Priority:** `P2_Extension`. **Classification:** `partial_scope_extension`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report specifies an exact small-instance method and a labelled bounded heuristic for larger routes, which the baseline deliberately limits.

## 2. Scope and activation boundary

Only when adopting the report's exact/extended optimisation contract; do not silently enlarge baseline request limits.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 225, 248–249. [Report](../../../maps-deep-research-report.md).

Bounded stop ordering through 10 stops and matrix/coverage/unreachable semantics are covered; no exact optimality promise or 11–50-stop mode exists.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS09:design` → `RS09:implementation` (always); `RS09:implementation` → `RS09:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P09-W02` — **routing_adapter_input**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W03` — **matrix_contract**; [original owner OG17](../../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W06` — **end_to_end_regression_consumer**; [original owner OG26](../../../phased-plan/06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Freeze stop-count convention: whether fixed origin/end count, fixed versus round-trip endpoints, repeated stops and visit-order constraints. Optimise one declared objective on a directed asymmetric matrix and explicit profile/time context.
2. For the adopted small range through 10 stops, use Held–Karp dynamic programming or another proven exact method with an independent brute-force oracle on smaller cases. Equal-cost alternative orders may differ but objective/admissibility must agree.
3. For 11–50 stops, use explicitly labelled insertion plus a directed-cost-correct local improvement or another measured heuristic under a strict time budget. Standard symmetric 2-opt shortcuts cannot be assumed valid on asymmetric roads.
4. Unreachable legs are forbidden, not zero; report infeasible where appropriate. Full-path coverage and legal constraints must be proved for accepted legs. Keep matrix/path release/time context compatible; never optimise straight-line distance while labelling it drive time.
5. Return method, objective, cost units, feasibility, iteration/time limit and optimality status. A heuristic is not globally optimal. Time windows, capacity and multi-vehicle fleet planning remain excluded.
6. Cancellation, resource quotas and current ACL apply to all stages. Saved original path/annotations remain immutable; accepting a reordered route creates a new path revision and any necessary annotation review.
7. An exact solver interrupted at its deadline may return a separately labelled feasible incumbent only when the API contract permits it; it must not claim optimality without a completed proof. The static directed-matrix objective and matrix-time/release/profile assumptions must be stated; it does not establish traversal-time-dependent optimal arrival ETA.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS09-W01 | Freeze objective, directed costs and stop-count contract | Counts/endpoints/constraints and units are unambiguous |
| RS09-W02 | Implement and prove small exact solver | Brute-force reference agrees on objective and feasibility |
| RS09-W03 | Implement bounded labelled larger-instance heuristic | Asymmetric costs and time/cancel budgets are respected |
| RS09-W04 | Integrate real matrix/path coverage and revisions | Accepted order corresponds to legal covered same-context legs |
| RS09-W05 | Run size, infeasibility and load acceptance | Claims distinguish exact, heuristic, failed and cancelled states |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS09.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Bounded stops and frozen objective"] --> B["Build directed compatible legal matrix"]
    B --> C{"Small exact range?"}
    C -->|Yes| D["Exact dynamic programming"]
    C -->|No, at most 50| E["Time-bounded labelled heuristic"]
    D --> F["Validate resulting covered path legs"]
    E --> F
    F --> G["Return method, objective, feasibility and new path revision"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 14 stable `RS09-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Method/size class, feasibility, objective, solver/matrix duration, cancellation and budget exhaustion.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Cancel bounded solving, retain original saved path and report explicit infeasibility/unavailability; never return an uncontrolled partial route as success.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS09/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

## 17. Risks and unresolved inputs

The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.

## 18. Effort and parallelism

Rough work envelope: 2–5 engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.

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

