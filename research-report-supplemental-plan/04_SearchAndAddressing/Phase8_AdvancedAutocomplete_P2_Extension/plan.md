# Supplemental Phase 8 — AdvancedAutocomplete

**ID:** `RS08`. **Priority:** `P2_Extension`. **Classification:** `explicitly_deferred`. **Status:** planned; implementation not started.

## 1. Objective and outcome

General low-latency prefix/typo suggestions have no selected owned index, implementation work or positive quality acceptance.

## 2. Scope and activation boundary

Only before advertising advanced prefix autocomplete; core submit search remains independently usable.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 63, 207–208, 219, 241. [Report](../../../maps-deep-research-report.md).

Core submit search, PIN/coordinate dispatch, multilingual relevance and a negative autocomplete-activation test already exist.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS08:design` → `RS08:implementation` (always); `RS08:implementation` → `RS08:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P11-W01` — **search_index_input**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P11-W03` — **coverage_language_contract**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P11-W04` — **relevance_regression**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P11-W05` — **selection_integration**; [original owner OG15](../../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W01` — **workflow_acceptance**; [original owner OG24](../../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Specify supported scripts/languages and query classes, source coverage, prefix/typo limits, ranking and safe suggestions. Do not assume a local Nominatim search endpoint is a complete prefix service.
2. Select a measured first-party index/adapter using admitted owned place/address/POI data. Keep authorised private suggestions in a separate permission-aware query/projection; no private data enters a public prefix index.
3. Treat IME composition correctly, debounce after composition, cancel obsolete requests and identify each query generation. Prefix length, token count, edit distance and result caps bound cost; browser keys never grant private access.
4. Retain exact PIN/coordinate parsing before fuzzy ranking. Apply current official coverage, deduplication and source/date/provenance semantics. Index staleness and full-search fallback are explicit.
5. Use a separate reviewed prefix corpus; the report's p95 150 ms/p99 300 ms and other relevance values remain proposed targets pending adoption. Report per-script/geography performance and errors; do not reuse basic full-search passes as prefix proof.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS08-W01 | Define prefix semantics, corpus and index evaluation | Supported classes/languages and quality/cost targets are frozen |
| RS08-W02 | Build owned public prefix index and separate private projection | Source releases and actor grants stay isolated |
| RS08-W03 | Implement bounded API, cancellation and ranking | Exact parsing, coverage, deduplication and limits are explicit |
| RS08-W04 | Implement accessible IME-aware suggestion UI | Keyboard/IME/mobile and stale-query behaviour are correct |
| RS08-W05 | Run independent quality/load/privacy and rebuild acceptance | Activation is backed by actual index evidence |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS08.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Typed or IME-completed query"] --> B["Exact PIN or coordinate dispatch"]
    B --> C["Bounded prefix query against owned index"]
    C --> D["Current coverage and authorised projection"]
    D --> E{"Response still matches query generation?"}
    E -->|No| F["Discard obsolete result"]
    E -->|Yes| G["Accessible ranked suggestions"]
    H["Prefix index unavailable"] --> I["Explicit fallback to core submit search"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS08-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Per-corpus quality, index age, cancelled/stale queries, result latency and quota outcomes.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Disable the prefix capability or revert a compatible index while keeping core submit search usable.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS08/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

