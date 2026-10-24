# Supplemental Phase 5 — SharedBoundaryGeneralisation

**ID:** `RS05`. **Priority:** `P1_Required`. **Classification:** `missing_contract`. **Status:** planned; implementation not started.

## 1. Objective and outcome

Independent simplification of adjacent polygons is not prohibited by a dedicated display-generation contract; tile-edge clipping tests do not prove common-border consistency.

## 2. Scope and activation boundary

Before publishing simplified postal/administrative polygon display derivatives; retaining full canonical boundaries is an explicit measured fallback.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 175. [Report](../../../maps-deep-research-report.md).

Canonical geometry, exact neighbours, tile clipping buffers and seam tests are covered.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS05:design` → `RS05:implementation` (always); `RS05:implementation` → `RS05:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P04-W03` — **geometry_input**; [original owner OG06](../../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P06-W01` — **tile_build_integration**; [original owner OG08](../../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P06-W06` — **independent_client_acceptance**; [original owner OG27](../../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P07-W02` — **canonical_topology_regression**; [original owner OG11](../../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P14-W04` — **optimisation_partner**; [original owner OG28](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Keep canonical unsimplified source geometry and adjacency unchanged. Construct display-only level-of-detail derivatives using shared arcs or a proven coverage-preserving simplifier for a valid polygonal coverage.
2. Validate coverage before using coverage algorithms. Holes, overlaps, gap findings or mixed polygon roles cannot be silently snapped/repaired to force valid coverage. Quarantine or use a documented safe unsimplified/line-rendering fallback for invalid groups.
3. Evaluate pinned PostGIS ST_CoverageSimplify/GEOS support or a shared-arc build tool. Record tolerance units, working CRS, exterior-boundary policy and algorithm version per zoom. Per-feature ST_SimplifyPreserveTopology alone does not establish common-edge consistency across features.
4. Preserve stable feature IDs and multipart/hole meaning in derivatives, with source-release linkage. Build shared geometry consistently before tile clipping and quantisation; independently rounded tile pieces must not reintroduce cracks.
5. Test geometric shared-edge equality and rendered seams at tile edges/corners and multiple zoom/DPR settings. Zoom-specific detail loss is declared; display classifications must never replace canonical neighbour or containment answers.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS05-W01 | Define valid coverage groups and derivative invariants | Canonical/display separation and invalid-group fallback are explicit |
| RS05-W02 | Prove pinned shared-arc simplification on fixtures | Adjacent output features reuse consistent common boundaries |
| RS05-W03 | Build versioned multi-zoom derivatives and MVT integration | IDs, tolerance/CRS and tile quantisation remain compatible |
| RS05-W04 | Add geometric and visual seam oracles | Common borders, holes and tile boundaries have independent expected results |
| RS05-W05 | Benchmark and rehearse fallback/rollback | No silent canonical mutation or quality regression is accepted for speed |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS05.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Canonical polygon release"] --> B{"Valid display coverage group?"}
    B -->|No| C["Quarantine or measured unsimplified fallback"]
    B -->|Yes| D["Simplify shared arcs consistently by zoom"]
    D --> E["Clip and quantise compatible tile derivatives"]
    E --> F{"Common-edge and visual checks pass?"}
    F -->|No| C
    F -->|Yes| G["Publish display derivative; canonical topology unchanged"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS05-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Coverage validity, derivative error, shared-edge mismatches, build cost and seam-review failures.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Retain canonical sources and prior derivative set. Revert only candidate display artefacts or use the measured full-geometry fallback.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS05/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

