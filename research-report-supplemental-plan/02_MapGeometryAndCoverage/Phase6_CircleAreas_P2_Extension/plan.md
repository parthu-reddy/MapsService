# Supplemental Phase 6 — CircleAreas

**ID:** `RS06`. **Priority:** `P2_Extension`. **Classification:** `missing_feature`. **Status:** planned; implementation not started.

## 1. Objective and outcome

No circle subject preserves centre plus radius as the editable semantic shape; an approximate polygon alone cannot recover that intent.

## 2. Scope and activation boundary

Only when the report's circle-area feature is activated; it is not a missing prerequisite for ordinary polygon maps.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 177–179. [Report](../../../maps-deep-research-report.md).

Polygon/MultiPolygon drawing, holes, geodesic metrics and GeoJSON round trips are covered.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS06:design` → `RS06:implementation` (always); `RS06:implementation` → `RS06:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P02-W03` — **editor_interface**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P08-W01` — **area_model_input**; [original owner OG13](../../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P08-W02` — **geometry_validation_integration**; [original owner OG13](../../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P08-W03` — **editor_integration**; [original owner OG13](../../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P08-W04` — **persistence_integration**; [original owner OG13](../../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Add a shape-kind envelope with a versioned circle definition: canonical centre [longitude,latitude], radius_m, geodesic/ellipsoid definition and derivation version. Store the semantic definition separately from its display/validation polygon.
2. Validate finite centre/radius, positive radius, configured radius bounds and complete supported coverage. Whole-circle admission must be conservative: either a proved analytic/geodesic containment method or a bounded error construction that cannot accept an outside arc between samples.
3. Choose angular sampling/error budget by zoom/latitude/radius and declare the metric error. An inscribed display polygon alone cannot prove entire-circle coverage. Do not confuse projected screen radius with ground metres.
4. Provide centre drag and radius handle/forms, keyboard entry, metric preview, conditional revisions, undo and server canonical result. Polygon edits either explicitly convert shape kind or are rejected; they cannot silently keep a stale circle definition.
5. GeoJSON export remains a standard Polygon/MultiPolygon derivative with explicit optional application properties for circle semantics. The importer trusts only a validated versioned application envelope; arbitrary circle claims in third-party properties do not override geometry/permissions.
6. Import/export must check that the advertised centre, radius, CRS, derivation revision and tolerance match the polygon. Reject mismatches/unknown revisions or require explicit reviewed conversion; do not silently label an arbitrary polygon a circle. Coverage claims need a justified conservative error bound: an inscribed polygon cannot prove the full mathematical circle is covered.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS06-W01 | Define circle model, units and derivation contract | Centre/radius identity is distinct from approximating polygon vertices |
| RS06-W02 | Implement geodesic validation and whole-circle coverage | Boundaries and configured radius/error limits cannot be bypassed between samples |
| RS06-W03 | Implement editor forms/handles and revisions | Mouse/touch/keyboard edits round-trip semantic shape under existing ACLs |
| RS06-W04 | Implement labelled GeoJSON interchange | Derivative geometry and optional semantic envelope are explicit and validated |
| RS06-W05 | Run circle correctness, accessibility and lifecycle suite | No false precision, ownership bypass or silent conversion |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS06.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Circle centre and radius in metres"] --> B["Validate semantic envelope and error policy"]
    B --> C{"Entire circle covered and within bounds?"}
    C -->|No or unproved| D["Reject with useful diagnostic"]
    C -->|Yes| E["Save semantic revision and derived display polygon"]
    E --> F["Edit or export without losing circle identity"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 14 stable `RS06-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Circle validation/coverage failures, derivation error, edit conflicts and geometry complexity.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Retain prior semantic revision and unsaved permitted draft; reject incomplete derivation rather than saving a false circle.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS06/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

