# Supplemental Phase 13 — DIGIPINLookup

**ID:** `RS13`. **Priority:** `P3_Optional`. **Classification:** `missing_optional_feature`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report's optional digital-address encoder/decoder has no implementation plan.

## 2. Scope and activation boundary

Only on explicit activation of optional DIGIPIN support; it never replaces postal geometry acquisition or six-digit PIN semantics.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 41. [Report](../../../maps-deep-research-report.md).

Six-digit PIN search and coordinate parsing are covered; DIGIPIN is not mentioned in the baseline implementation/scenario set.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS13:design` → `RS13:implementation` (always); `RS13:implementation` → `RS13:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P07-W01` — **postal_identifier_dispatch_contract**; [original owner OG11](../../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P11-W01` — **search_source_integration**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P11-W03` — **coverage_contract**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W01` — **workflow_acceptance**; [original owner OG24](../../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Pin the official India Post algorithm/specification revision and licence, and obtain authoritative test vectors. Treat DIGIPIN as a separate typed identifier from country-qualified postal PINs and ordinary coordinate text.
2. Implement a bounded pure local encode/decode adapter; no government-hosted runtime lookup is necessary when the verified algorithm supports local computation. Validate alphabet, length, case/format and supported extent from the pinned specification.
3. Decoded cell/representative coordinate has finite resolution. Do not describe it as a surveyed house address, property boundary, authoritative postal polygon or precise device location. Check platform coverage separately.
4. Expose explicit digital-address input/coordinate conversion UI and source/precision labels. Do not auto-capture location, log codes by default or place a private location code into a public share link without deliberate user action.
5. Check antimeridian/extent and cell-boundary behaviour using official vectors and independent reference outputs; recognise that a code linked to a user can reveal a precise location even though the encoding itself does not contain a name.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS13-W01 | Admit official algorithm/specification and rights | Revision, permitted use and independent official vectors are captured |
| RS13-W02 | Implement typed local encoder/decoder | Invalid identifiers and unsupported extent fail explicitly |
| RS13-W03 | Integrate search/UI without postal confusion | Six-digit PIN and digital-address dispatch remain distinct |
| RS13-W04 | Enforce coverage, precision and location privacy | Cell interpretation is honest and protected location semantics apply |
| RS13-W05 | Run official vectors and negative/edge acceptance | Activation has actual codec evidence and rollback path |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS13.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Explicit DIGIPIN or coordinate input"] --> B["Validate pinned official format and extent"]
    B --> C["Local encode or decode"]
    C --> D["Apply independent platform coverage policy"]
    D --> E{"Supported and permitted?"}
    E -->|No| F["Typed invalid or out-of-coverage state"]
    E -->|Yes| G["Show labelled digital cell reference; postal PIN stays separate"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS13-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Codec revision, invalid-format/coverage class, vector pass rate and explicit activation state.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Disable only DIGIPIN capability and keep ordinary coordinates, six-digit PINs and map/search functions independent.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS13/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

## 17. Risks and unresolved inputs

The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.

## 18. Effort and parallelism

Rough work envelope: 1–2 engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.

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

