# Supplemental Phase 4 — SecurityLogGovernance

**ID:** `RS04`. **Priority:** `P1_Required`. **Classification:** `partial_implementation`. **Status:** planned; implementation not started.

## 1. Objective and outcome

The report's proposed security-log baseline is not translated into source-class retention, protected collection, deletion controls, legal applicability evidence and incident retrieval.

## 2. Scope and activation boundary

Before production security acceptance; exact legal scope and retention periods require current operator-specific review.

This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.

## 3. Existing coverage and source evidence

**Research report lines:** 199, 262–268, 298–300. [Report](../../../maps-deep-research-report.md).

Redacted audit events, metrics and operator-specific retention review are covered; no explicit security-log retention/integrity implementation case exists.

Read the [comparison audit](../../REPORT-COMPARISON.md) and [priority/index contract](../../README.md). Source recommendations are planning inputs, not deployment instructions.

## 4. Prerequisites and decision gates

**Stage dependencies:** `RS04:design` → `RS04:implementation` (always); `RS04:implementation` → `RS04:acceptance` (always); `RS01:design` → `RS04:design` (always); `RS02:implementation` → `RS04:acceptance` (always)

Read the [stage/ownership contract](../../DEPENDENCIES-AND-OWNERSHIP.md). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.

- `P03-W05` — **build_pipeline_input**; [original owner OG04](../../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P05-W04` — **domain_audit_contract**; [original owner OG05](../../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W01` — **security_acceptance**; [original owner OG29](../../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W04` — **policy_acceptance**; [original owner OG31](../../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.
- `P15-W05` — **dossier_consumer**; [original owner OG32](../../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md). A named contract/source may be required at the relevant stage; late acceptance/consumer references are never prerequisites for starting design or local implementation.

The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.

## 5. Decisions and normative implementation contracts

1. Maintain a current obligations register by operator/entity and log class. Treat the report's 180-day security-log proposal as a planning input until applicable current directions, commencement, exemptions and owner decisions are verified; do not apply it to every debug trace or arbitrary metadata.
2. Define minimal event schema: UTC time plus synchronisation health, source, actor/reference where justified, action/result, request/release IDs, severity and integrity metadata. Exclude tokens, passwords, raw route traces and full custom attributes from normal logs.
3. Collect identity, publisher, grant, admin, deployment and access-security events into protected in-region storage under RS01. Separate append permissions from query/export/delete permissions; preserve tamper evidence and record collector gaps.
4. Implement per-class retention and expiry, legal/security hold workflow, authorised retrieval and audited export. Make the precedence between minimal retained audit proof and removal of unnecessary sensitive payload explicit.
5. Choose bounded local spool, alert and sensitive-action admission behaviour for collector outages/full disk. Baseline atomic domain audit/outbox remains transactional; do not introduce an unbounded synchronous remote log dependency or silently discard mandatory audit proof.
6. Rehearse incident retrieval, time reconstruction, collector recovery and backup restore. This phase specifies technical evidence and owner sign-off; it does not certify compliance or automatically send any report to an external authority.
7. Define a trust anchor outside the local log writer: a protected checkpoint/receipt and independently controlled retention authority, with identity/key/epoch and sequence-range verification. Detect whole-tail deletion and a locally recomputed chain against that anchor; a self-consistent hash chain alone is insufficient. Record authorised expiry separately, enforce legal holds and access separation, and block acceptance when independent integrity/retention proof is unavailable.

## 6. Components and ownership

Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.

## 7. Ordered work packages

| ID | Deliverable | Acceptance |
|---|---|---|
| RS04-W01 | Adopt log-class obligations and retention matrix | Periods, placement, access, holds and reviewer evidence are explicit |
| RS04-W02 | Implement minimal redacted security event schema | Useful traceability exists without raw secrets/location/metadata payload |
| RS04-W03 | Implement protected collection and integrity checks | Missing/tampered events and unauthorised deletion are detectable |
| RS04-W04 | Implement expiry, holds, retrieval and outage controls | Retention boundaries and bounded failure behaviour are proven |
| RS04-W05 | Run incident and restore evidence rehearsal | Authorised reviewer can retrieve the required intact timeline |

Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.

## 8. Flow diagram

**FD-RS04.** The chart describes intended behaviour, including failure paths.

```mermaid
flowchart TD
    A["Current operator and log-class obligations"] --> B["Minimise and redact security events"]
    B --> C["Protected collection with integrity and gap checks"]
    C --> D{"Collector healthy and policy satisfied?"}
    D -->|No| E["Bounded spool or declared sensitive-action block"]
    D -->|Yes| F["Retain by class; audit retrieval and holds"]
    F --> G["Expire only when policy permits"]
```

## 9. Completion checklist

Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.

## 10. Exact fixtures and test procedures

Use the 14 stable `RS04-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json](../../SUPPLEMENTAL-PLAN.json).

## 11. Test classes and independent oracles

Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.

## 12. Performance and quality gates

Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.

## 13. Negative and concurrency obligations

Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.

## 14. Observability

Collector lag/gaps, spool saturation, integrity failures, hold/expiry outcomes and retrieval duration.

Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.

## 15. Deployment, rollback and recovery

Recover bounded spool/collector, verify event gaps and current holds/security policy before reopening log access. No fabricated complete timeline.

Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.

## 16. Evidence and go/no-go decision

Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/RS04/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.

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

