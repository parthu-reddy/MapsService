# Supplemental Phase 3 — ArtifactSigning

**ID:** `RS03`. **Priority:** `P1_Required`. **Classification:** `missing_contract`. **Status:** planned; implementation not started.

## 1. Objective and outcome

Signed immutable images are an explicit report readiness condition, but producing and checking signatures/provenance is not an owned baseline work package.

## 2. Scope and activation boundary

Before claiming the report's deployment-readiness state or deploying its production release profile.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 278, 314. [Report](../../../maps-deep-research-report.md).

The baseline pins image digests and scans dependencies; it does not specify signing identities or verification at deployment.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS03:design` → `RS03:implementation` (always); `RS03:implementation` → `RS03:acceptance` (always); `RS01:design` → `RS03:design` (always); `RS02:implementation` → `RS03:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P02-W01` — **version_policy_input**; [original owner OG03](../../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P03-W05` — **build_pipeline_input**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P13-W01` — **release_manifest_integration**; [original owner OG07](../../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W01` — **security_acceptance**; [original owner OG29](../../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W06` — **activation_consumer**; [original owner OG33](../../../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Define a release trust policy for first-party images and activation manifests: trusted builder/issuer or managed signing key, allowed repository/workflow/ref, approved digest, provenance/SBOM predicates and revocation procedure.
2. Use Cosign or an equivalent tested verifier. Choose managed-key signing or tightly restricted keyless identity through an ADR. A valid signature from an arbitrary identity is insufficient; avoid publishing sensitive internal names/coordinates in public transparency material.
3. Sign immutable digests, not mutable tags. Bind build input commit/config/dependency lock, target architecture and test/evidence references to the release. A signature proves origin/integrity under a trust policy, not absence of vulnerabilities or source-data correctness.
4. Verify in the promotion workflow and immediately before execution; prevent a verifier bypass through a different deploy path. Cache verification only for exact digest and trust-policy revision with explicit freshness/revocation rules.
5. Keep key rotation, compromised-builder revocation, trusted offline verification bundles and recovery policies explicit. Verification outages must not turn into automatic allow; any emergency exception is narrowly authorised, recorded and expires.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS03-W01 | Define signing identities and provenance trust policy | Allowed builders/keys, predicates and revocation rules are explicit |
| RS03-W02 | Produce signatures and build attestations for immutable releases | A release binds exact digest, inputs, architecture and evidence |
| RS03-W03 | Enforce verification in every production execution path | Unsigned, tampered or wrong-identity content cannot execute |
| RS03-W04 | Implement trust rotation and recovery controls | Retired trust cannot silently re-enter through caches or rollback |
| RS03-W05 | Run adversarial supply-chain acceptance | Positive verification and failure/rotation variants have stored evidence |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS03.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Build and test exact immutable digest"] --> B["Attach approved signature and provenance"]
    B --> C["Verify digest, identity and release policy"]
    C --> D{"All trust checks pass?"}
    D -->|No| E["Block promotion and execution"]
    D -->|Yes| F["Deploy the same verified digest"]
    G["Trust rotation or revocation"] --> C
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 12 stable `RS03-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Verification failure classes, trust-policy revision, revoked identities and blocked promotions.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Block untrusted execution; restore approved trust metadata or verified exact-digest offline bundles. Never recover by globally disabling verification.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS03/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

