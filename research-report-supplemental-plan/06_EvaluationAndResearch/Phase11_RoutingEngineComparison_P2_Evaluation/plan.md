# Supplemental Phase 11 — RoutingEngineComparison

**ID:** `RS11`. **Priority:** `P2_Evaluation`. **Classification:** `explicitly_deferred`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report asks for a controlled Valhalla/OSRM/GraphHopper comparison; that broader comparative evidence is intentionally not a baseline requirement.

## 2. Scope and activation boundary

Only when report-complete comparative research is commissioned or a measured baseline-engine gap warrants evaluation; never a mandatory blocker for descriptive metadata.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 65–67, 221. [Report](../../../maps-deep-research-report.md).

The baseline validates Valhalla first and compares alternatives only when an essential quality/feature/cost gap justifies it.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS11:design` → `RS11:implementation` (always); `RS11:implementation` → `RS11:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P02-W04` — **routing_adapter_reference**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P02-W05` — **binding_quality_input**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P02-W08` — **control_capability_input**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P09-W06` — **reviewed_corpus_acceptance**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P14-W01` — **workload_measurement_reference**; [original owner OG28](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Freeze one dated reference-complete India sample, hardware/storage class, legal OD corpus and warm/cold/load protocol. Record source preprocessing and all engine-specific graph/profile differences.
2. Evaluate capability and correctness before latency: supported profiles, exclusions/preferences, directed edge association, coverage, turn/access/vehicle restrictions, matching/matrix semantics and update/rebinding requirements.
3. Do not compare unlike cost objectives as identical shortest-path problems. Use independent legal/path metrics and explicit profile assumptions; route identity and duration differences alone do not establish correctness or superiority.
4. Measure graph build time, scratch/RAM/storage, startup, query percentiles, errors, source/update cadence and operating cost. Include cache/degraded cases rather than best cached query time only.
5. Output a reproducible decision dossier with unsupported cells, uncertainty and current baseline recommendation. Any engine replacement needs compatibility/rebinding/security/operations proof and a fresh estimate; benchmark success does not auto-switch production.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS11-W01 | Freeze comparable corpus, hardware and capability matrix | Differences and admissible comparisons are explicit |
| RS11-W02 | Build pinned candidate engine adapters and graphs | All candidates identify exact source/profile/version inputs |
| RS11-W03 | Run independent correctness and feature gates | Unsupported/illegal behaviour cannot win on speed |
| RS11-W04 | Measure build/query/update/cost envelope | Raw comparable results include failures and resource use |
| RS11-W05 | Produce engine ADR and migration consequences | Recommendation is evidence-based and cannot automatically replace production |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS11.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Same source sample, corpus and machine class"] --> B["Build pinned candidate engines"]
    B --> C{"Required legality and capabilities pass?"}
    C -->|No| D["Record unsupported or failing candidate"]
    C -->|Yes| E["Measure latency, resources and update cost"]
    E --> F["Compare with explicit objective differences"]
    F --> G["ADR only; production switch requires separate proof"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS11-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Correctness/capability failures, graph build resources, query distributions and operating assumptions.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Preserve raw failed measurements, reset only disposable experiment state and retain the production engine unchanged.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS11/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

## 17. Risks and unresolved inputs

The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.

## 18. Effort and parallelism

Rough work envelope: 2–4 engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.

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

