# Supplemental Phase 7 — GuidedNavigationAndRerouting

**ID:** `RS07`. **Priority:** `P2_Extension`. **Classification:** `explicitly_deferred`. **Status:** planned; implementation not started.

## 1. Objective and outcome

No navigation-session state machine matches live fixes to progress or performs controlled off-route rerouting.

## 2. Scope and activation boundary

Only for an explicitly activated foreground browser navigation feature; native/background/voice navigation remains a separate product.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 207, 247. [Report](../../../maps-deep-research-report.md).

Route calculation, maneuvers, current-location consent, matching and cancellation are covered. Active/native navigation is outside the baseline.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS07:design` → `RS07:implementation` (always); `RS07:implementation` → `RS07:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P09-W02` — **routing_adapter_input**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P09-W05` — **route_ui_integration**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P09-W06` — **india_corpus_acceptance**; [original owner OG14](../../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P10-W04` — **saved_path_contract**; [original owner OG21](../../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W03` — **matching_interface**; [original owner OG17](../../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P12-W05` — **browser_acceptance**; [original owner OG25](../../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Use explicit start, pause, resume and stop with one navigation-session generation. Request foreground location only on user action; no default background tracking, durable trace or automatic publication.
2. Validate fix timestamp, accuracy and speed; reject stale/impossible jumps and expose poor-signal state. Determine progress on a pinned path revision using tested map matching and hysteresis, not nearest screen vertex.
3. Specify off-route thresholds in metres with consecutive-fix/time confidence, cooldown and reroute rate limits. Use the current vehicle/profile/waypoint intent; never silently drop remaining stops or use a stale response from an earlier session generation.
4. Rerouting creates a proposed/new path revision; original saved path and segment annotations remain immutable and review-required where appropriate. New calculations obey current supported coverage, control compatibility and current resource authorisation.
5. Hold graph/path context within a navigation generation. On release change, either retain an admitted pinned pool within deadline or pause and explicitly recalculate; never mix edge IDs. No live-traffic ETA claim without an activated feed.
6. Report reroute latency separately; the report's p95 400 ms is a proposed workload-specific target, not an achieved result. Poor GPS, engine outage, lost network and permission revocation have distinct safe UI states.
7. Treat initial permission denial, dismissal and geolocation timeout as explicit user-visible states. Pause/background freeze/resume must not duplicate position watches or reuse stale generations. On logout or identity switch, cancel old sessions and scrub the old identity's private route/overlay context before serving the next identity; geographic coverage never substitutes for a grant.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS07-W01 | Define foreground navigation state and privacy contract | Start/pause/stop/generation and trace retention are explicit |
| RS07-W02 | Implement fix-quality and path-progress matcher | Noise, direction and ambiguous roads do not create false progress |
| RS07-W03 | Implement hysteresis and bounded reroute controller | No reroute storm, stale response or lost waypoint intent |
| RS07-W04 | Integrate immutable paths, controls and coverage | Recalculation cannot transfer annotations or weaken authorisation |
| RS07-W05 | Execute replay, browser and latency acceptance | Independent recorded traces and actual dependencies prove the feature |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS07.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["User starts foreground navigation"] --> B["Validate consent and GPS fix quality"]
    B --> C{"Usable fix?"}
    C -->|No| D["Show poor-signal or permission state"]
    C -->|Yes| E["Match progress on pinned path"]
    E --> F{"Confident off-route and cooldown passed?"}
    F -->|No| B
    F -->|Yes| G["Calculate covered current-policy route"]
    G --> H["Accept only current session generation; new path revision"]
    H --> B
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 15 stable `RS07-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Fix-quality rejection, match confidence, reroute frequency, cancellation and end-to-end reroute latency.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Pause guidance, stop tracking when requested, reject stale session generations and resume only with consent/current permitted context.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS07/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

## 17. Risks and unresolved inputs

The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.

## 18. Effort and parallelism

Rough work envelope: 3–6 engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.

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

