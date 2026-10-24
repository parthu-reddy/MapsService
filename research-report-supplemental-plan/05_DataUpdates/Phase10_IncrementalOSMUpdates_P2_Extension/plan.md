# Supplemental Phase 10 — IncrementalOSMUpdates

**ID:** `RS10`. **Priority:** `P2_Extension`. **Classification:** `partial_scope_extension`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report mentions snapshot plus replication state, but there is no owned sequence/checkpoint/diff-continuity workflow.

## 2. Scope and activation boundary

Only if incremental OSM replication is chosen; validated full snapshots remain a valid baseline update strategy.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 37, 47, 200, 209. [Report](../../../maps-deep-research-report.md).

Dated reference-complete OSM snapshots, scheduled candidate builds and compatible atomic release switches are covered.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS10:design` → `RS10:implementation` (always); `RS10:implementation` → `RS10:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P01-W04` — **admitted_source_input**; [original owner OG02](../../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P04-W04` — **reference_completeness_contract**; [original owner OG06](../../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P04-W05` — **checkpoint_integration**; [original owner OG06](../../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P13-W01` — **release_manifest_contract**; [original owner OG07](../../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P13-W02` — **build_scheduler_integration**; [original owner OG07](../../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P13-W04` — **rebinding_integration**; [original owner OG07](../../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Record the exact upstream feed, base snapshot timestamp, sequence/state and extraction policy. Do not guess a replication sequence merely from file modification time or combine a regional snapshot with an incompatible planet/regional feed.
2. Acquire ordered verified diffs into inactive storage; detect gaps, duplicate/out-of-order files and feed rollback. Apply changes transactionally/checkpointed to inactive owned source state with idempotent restart.
3. Maintain reference completeness and outside-boundary dependencies before re-extraction. Deleted/moved ways, nodes and relations must propagate to all applicable basemap, graph, search/POI and binding candidates.
4. Diff application changes source state, not active serving artefacts. Existing admitted build/QA/compatibility/atomic-publish and graph rebinding remain mandatory. A fresh sequence alone is not a usable release.
5. When chain integrity or retained diff availability is lost, stop and rebuild from a verified snapshot with a compatible new checkpoint. Preserve active data and evidence; no automatic empty extract or catch-up skip.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS10-W01 | Define feed/snapshot/checkpoint contract | Base snapshot and upstream sequence identity are compatible and auditable |
| RS10-W02 | Implement verified ordered diff acquisition | Gaps/reordering/corruption are detected before apply |
| RS10-W03 | Implement inactive idempotent change application | Crash recovery and reference/deletion semantics preserve correctness |
| RS10-W04 | Integrate complete dependent candidate rebuilds | Graph/map/search/bindings use compatible input state before activation |
| RS10-W05 | Prove catch-up, full-resnapshot fallback and capacity | Chain loss cannot damage active serving data |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS10.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Verified snapshot and compatible replication state"] --> B["Acquire next ordered diff"]
    B --> C{"Continuous and verified chain?"}
    C -->|No| D["Stop catch-up; resnapshot safely"]
    C -->|Yes| E["Apply in inactive state with checkpoint"]
    E --> F["Rebuild and QA graph, tiles, search and bindings"]
    F --> G["Activate compatible manifest only"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS10-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Feed age, sequence lag/gaps, checkpoint retries, source/build compatibility and scratch usage.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Stop broken replication, preserve active release and adopt a verified full snapshot/checkpoint when continuity cannot be established.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS10/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

