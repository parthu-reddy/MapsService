# Supplemental Phase 15 — DetailedTileCoverage

**ID:** `RS15`. **Priority:** `P1_Required`. **Classification:** `partial_implementation`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report's detailed-tiles-India-only rule has no explicit decoded-payload test: an overlapping tile bbox or buffered extract can still include detailed out-of-coverage features.

## 2. Scope and activation boundary

Before claiming the report's India-only detailed tile/overlay profile; low-zoom world context needs its own explicit class.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 113–130. [Report](../../../maps-deep-research-report.md).

Canonical coverage and full-path/whole-area admission are explicit; extract/reference completeness and tile bounds are covered.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS15:design` → `RS15:implementation` (always); `RS15:implementation` → `RS15:acceptance` (always); `RS05:acceptance` → `RS15:acceptance` (uses_simplified_shared_polygon_derivatives)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P01-W03` — **display_mask_source_gate**; [original owner OG02](../../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P04-W04` — **reference_complete_input**; [original owner OG06](../../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P06-W01` — **tile_build_integration**; [original owner OG08](../../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P06-W02` — **serving_contract**; [original owner OG08](../../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P06-W06` — **independent_client_acceptance**; [original owner OG27](../../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W04` — **source_acceptance_consumer**; [original owner OG31](../../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Define detail classes and native zoom policy by layer: coarse global context may be allowed, detailed India layers must respect approved canonical display coverage. TileJSON bounds and a country filter are discovery hints, not a clipping proof.
2. Build from reference-complete buffered inputs, but clip or otherwise construct permitted detailed derivatives against the approved coverage policy before public exposure. Preserve necessary interpolation/quantisation buffers without leaking forbidden detailed outside fragments.
3. Do not use the political display mask to rewrite canonical postal geometry or route data silently. Distinguish supported operations, permitted political presentation and detailed-display admission; unresolved source conflict remains an explicit gate.
4. Apply enforcement to every public source path, zoom/style/filter, dynamic overlay and archive export, including independent direct XYZ/PMTiles range clients. Hiding a layer in the application is insufficient if its decoded tile payload contains disallowed detail.
5. Decode boundary/hole/island/cross-border fixture tiles and inspect feature geometry/properties, not only screenshots. Record clipping precision and permitted coarse context; visual antialiasing fringe is not automatically a data leak, while full outside feature payload is.
6. RS05 acceptance is conditional on uses_simplified_shared_polygon_derivatives. A measured unsimplified profile can record that edge not applicable with evidence, while RS15 decoded-payload/coverage/latency acceptance remains required. If simplified derivatives are used, RS05 cannot be skipped.
7. Keep the display detail mask separate from canonical postal geometry and authorisation. A canonical polygon crossing the display mask must not be silently clipped in canonical API/export responses; resolve any source/output policy gate explicitly. A private overlay inside the coverage mask still requires its resource grant, including cached/tiled responses.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS15-W01 | Define coarse-context versus detailed-layer coverage contract | Every public layer/zoom has an explicit geographic data policy |
| RS15-W02 | Implement permitted detailed derivatives from buffered inputs | Processing references cannot expand detailed public payload |
| RS15-W03 | Enforce policy across archive and dynamic paths | Direct clients, filters and exports see the same admitted detail |
| RS15-W04 | Build independent decoded-tile boundary oracles | Bbox overlap cannot mask outside detailed features |
| RS15-W05 | Run visual, precision and release acceptance | No canonical mutation or hidden outside-detail bypass |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS15.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Reference-complete buffered source"] --> B["Classify coarse context and detailed layers"]
    B --> C["Build detailed display within approved coverage"]
    C --> D["Serve immutable archive or admitted dynamic source"]
    D --> E{"Decoded border, hole and direct-client checks pass?"}
    E -->|No| F["Reject candidate; keep active release"]
    E -->|Yes| G["Publish declared India-detail profile"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 16 stable `RS15-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Outside-detail findings, policy/coverage version, clipping precision, decode failures and build cost.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Reject incompatible tile candidates and retain a permitted prior detailed release; no canonical-source alteration to hide display defects.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS15/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

