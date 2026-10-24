# Supplemental Phase 2 — ProductionInfrastructure

**ID:** `RS02`. **Priority:** `P1_Required`. **Classification:** `partial_implementation`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The baseline has no dedicated owner for tested production infrastructure-as-code, protected state, repeatable environment reconstruction and the complete promote/deploy pipeline.

## 2. Scope and activation boundary

Before production provisioning or deployment; local Compose and synthetic engineering can proceed independently.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 199, 270–274, 297, 314. [Report](../../../maps-deep-research-report.md).

Compose, role isolation, CI, DNS/TLS and a final deployment plan are covered; infra/deploy is proposed as a repository location.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS02:design` → `RS02:implementation` (always); `RS02:implementation` → `RS02:acceptance` (always); `RS01:design` → `RS02:design` (always); `RS01:implementation` → `RS02:implementation` (always); `RS03:implementation` → `RS02:implementation` (always); `RS04:implementation` → `RS02:implementation` (always); `RS01:acceptance` → `RS02:acceptance` (always); `RS03:acceptance` → `RS02:acceptance` (always); `RS04:acceptance` → `RS02:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P03-W03` — **platform_contract**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P03-W04` — **database_contract**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P03-W05` — **build_pipeline_input**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P13-W03` — **release_integration**; [original owner OG07](../../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W06` — **activation_consumer**; [original owner OG33](../../../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Select a measured production target through an ADR: VM/container or managed orchestration. AWS/EKS is a report recommendation, not a confirmed requirement. Pin only tested supported provider/tool versions.
2. Define IaC modules for network/ingress, compute, database/roles, private object storage, identity integration, secret references, telemetry, backup and recovery targets. Keep provider state encrypted, access-controlled, versioned and locked; never print secret state.
3. Separate validation/plan from apply. A concrete saved plan identifies account/project, region, cost envelope, resource changes and destructive effects. Actual cloud/DNS changes require the relevant deployment authority; this planning package grants none.
4. Build once, promote the same digest. Gate production promotion on baseline evidence plus RS01 placement, RS03 signature verification, RS04 log policy and migrations/release compatibility. No mutable latest image is promoted.
5. Provide readiness-based rolling or blue/green deployment, graceful draining, dependency budgets and compatible rollback. Reconstruct a disposable environment from recorded state/config and admitted artefacts without copying a live database directory.
6. Test budget limits and cleanup only for explicitly disposable resources. A drift finding or failed apply must never trigger automatic destruction of source originals, production databases or active artefacts.
7. Schedule the versioned design, implementation and acceptance stages using stage_dependencies. RS01/03/04 policy design precedes the corresponding infrastructure hooks; working hooks precede observed real-environment acceptance. P15 consumers receive final evidence and are not required completed predecessors of local module work. Optional feature acceptance never becomes an implicit prerequisite of the six required production additions.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS02-W01 | Choose production target and resource model | ADR names supported target, capacity inputs, account and placement assumptions |
| RS02-W02 | Create versioned IaC modules and protected state | Validation and plans are reproducible; concurrent writers cannot corrupt state |
| RS02-W03 | Implement staged promotion/deployment workflow | Same verified digest is promoted through explicit gates and authority |
| RS02-W04 | Implement reconstruction and compatible rollback runbooks | New environment and rollback preserve acknowledged user state |
| RS02-W05 | Exercise drift, partial apply and deployment failure cases | Failures are visible, recoverable and non-destructive |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS02.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Measured target and approved account contract"] --> B["Validate IaC and create reviewable plan"]
    B --> C{"Placement, evidence and authority ready?"}
    C -->|No| D["Keep apply blocked; continue local engineering"]
    C -->|Yes| E["Apply and deploy the verified immutable digest"]
    E --> F{"Readiness and canary pass?"}
    F -->|No| G["Compatible rollback; retain user state"]
    F -->|Yes| H["Record actual resources and release evidence"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 14 stable `RS02-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Plan/apply failures, state-lock contention, drift, deployment health and recovery timings.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Preserve protected state and acknowledged user data; reconcile partial applies and use a compatible app/release rollback rather than destructive reset.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS02/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

