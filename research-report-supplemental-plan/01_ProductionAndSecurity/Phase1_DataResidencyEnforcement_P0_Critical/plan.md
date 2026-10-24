# Supplemental Phase 1 — DataResidencyEnforcement

**ID:** `RS01`. **Priority:** `P0_Critical`. **Classification:** `partial_implementation`. **Status:** planned; implementation not started.

## 1. Objective and outcome

No executable placement policy inventories and constrains tile origins, CDN caches, geocoder/graph builders, backups, telemetry, CI artefacts and secret authority as one data plane.

## 2. Scope and activation boundary

Before production detailed-data deployment under the report's conservative India placement profile; legal/source-owner approval still determines the applicable rule.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 13, 49, 73–105, 270, 294. [Report](../../../maps-deep-research-report.md).

The baseline proposes India hosting and operator-specific review, but only the future imagery suite has a specific residency case.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS01:design` → `RS01:implementation` (always); `RS01:implementation` → `RS01:acceptance` (always); `RS02:implementation` → `RS01:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P00-W05` — **design_input**; [original owner OG01](../../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P01-W03` — **production_source_gate**; [original owner OG02](../../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P03-W03` — **infrastructure_integration**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W04` — **acceptance_consumer**; [original owner OG31](../../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Adopt a versioned placement matrix by data class: public application shell; public detailed tiles; canonical postal/coverage data; graphs/search/DEM; private user data; build scratch; backups; telemetry; keys. Every class lists allowed regions, processors and export/edge-cache policy.
2. Start conservatively: worldwide access to the public app is separate from origin, processing, backup and cache locations. Global application-shell caching must exclude detailed tiles, graph/source downloads, private responses and location-bearing logs. Do not call worldwide browser access unlawful without operator-specific review.
3. Inventory all managed-service replication, failover, logging, support/export and signing-service paths. An India origin alone does not establish the location of every copy. Cloud-provider selection remains an implementation ADR, not an AWS/EKS purchase.
4. Validate desired configuration before deployment and discovered resources afterward. Unknown placement is a blocked gate. Record narrowly approved exceptions by data class, owner, reason and expiry; failover cannot silently pick a disallowed region.
5. Keep global DNS and control-plane metadata distinct from detailed geospatial payload. Permit only reviewed minimum metadata outside the data plane; prevent raw coordinates or source objects entering global CI logs, telemetry or public transparency records.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS01-W01 | Define data-class placement matrix and approval record | Every storage/processing/cache/backup class has an explicit owner and allowed locations |
| RS01-W02 | Implement configuration validation and IaC placement guards | A disallowed region or detailed-data CDN policy fails before apply |
| RS01-W03 | Inventory effective service settings and copy destinations | Observed origins, replicas, logging and recovery targets match the approved matrix |
| RS01-W04 | Enforce failover/export and exception-expiry rules | Recovery and temporary exceptions cannot silently expand approved placement |
| RS01-W05 | Run placement and global-access acceptance with evidence | Positive worldwide access and negative disallowed-copy cases both pass |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS01.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Classify each data path and copy"] --> B["Apply approved placement matrix"]
    B --> C{"Desired and observed locations allowed?"}
    C -->|No or unknown| D["Block detailed-data activation"]
    C -->|Yes| E["Allow reviewed global app access"]
    E --> F["Monitor drift, failover and exception expiry"]
    F --> B
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS01-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Placement drift, unverified destinations, exception expiry and fenced activations.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Fence unverified/disallowed detailed-data paths, reconcile observed placement and existing security epoch, then reopen only admitted scopes.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS01/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

