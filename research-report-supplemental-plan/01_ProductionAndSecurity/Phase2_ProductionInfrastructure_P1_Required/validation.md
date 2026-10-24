# RS02 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS02-W01 | ADR names supported target, capacity inputs, account and placement assumptions | Not run |
| RS02-W02 | Validation and plans are reproducible; concurrent writers cannot corrupt state | Not run |
| RS02-W03 | Same verified digest is promoted through explicit gates and authority | Not run |
| RS02-W04 | New environment and rollback preserve acknowledged user state | Not run |
| RS02-W05 | Failures are visible, recoverable and non-destructive | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS02-T001](#rs02-t001) — Empty target validates without provisioning | happy_path | RS02-W01, RS02-W02 |
| [RS02-T002](#rs02-t002) — State lock prevents competing applies | concurrency | RS02-W02 |
| [RS02-T003](#rs02-t003) — Wrong account and region are blocked | security | RS02-W01, RS02-W02 |
| [RS02-T004](#rs02-t004) — Secrets never enter rendered plan output | security | RS02-W02 |
| [RS02-T005](#rs02-t005) — Digest promotion is stable across environments | happy_path | RS02-W03 |
| [RS02-T006](#rs02-t006) — Unverified image and missing evidence block deploy | negative | RS02-W03 |
| [RS02-T007](#rs02-t007) — Partial apply resumes safely | recovery | RS02-W02, RS02-W05 |
| [RS02-T008](#rs02-t008) — Readiness gates traffic and drains in-flight work | recovery | RS02-W03, RS02-W04 |
| [RS02-T009](#rs02-t009) — App rollback preserves post-release writes | recovery | RS02-W04 |
| [RS02-T010](#rs02-t010) — Drift and destructive replacement require review | negative | RS02-W02, RS02-W05 |
| [RS02-T011](#rs02-t011) — Disposable reconstruction proves repeatability | compatibility | RS02-W04, RS02-W05 |
| [RS02-T012](#rs02-t012) — Budget and missing deployment authority remain gates | data_quality | RS02-W01, RS02-W03, RS02-W05 |
| [RS02-T013](#rs02-t013) — Late acceptance is not a start prerequisite | compatibility | RS02-W05 |
| [RS02-T014](#rs02-t014) — Unactivated extension cannot become an original core prerequisite | compatibility | RS02-W05 |

## Reproducible procedures

<a id="rs02-t001"></a>
### RS02-T001 — Empty target validates without provisioning

**Category:** happy_path. **Work:** RS02-W01, RS02-W02. **Result:** planned / not run.

**Preconditions**

- Pinned IaC and a declared disposable account profile exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run format/validate and produce a plan only.

**Observable pass assertions**

- Required resource classes are represented; planning does not create cloud resources.

**Planned evidence**

- `evidence/RS02/RS02-T001/manifest.json`
- `evidence/RS02/RS02-T001/observations.json`

<a id="rs02-t002"></a>
### RS02-T002 — State lock prevents competing applies

**Category:** concurrency. **Work:** RS02-W02. **Result:** planned / not run.

**Preconditions**

- Two isolated apply workers share the protected state backend.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Start both with a deterministic barrier.

**Observable pass assertions**

- At most one writer owns the lock; the other waits/fails explicitly without state corruption.

**Planned evidence**

- `evidence/RS02/RS02-T002/manifest.json`
- `evidence/RS02/RS02-T002/observations.json`

<a id="rs02-t003"></a>
### RS02-T003 — Wrong account and region are blocked

**Category:** security. **Work:** RS02-W01, RS02-W02. **Result:** planned / not run.

**Preconditions**

- A saved plan targets an unapproved account or location.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run pre-apply identity and placement checks.

**Observable pass assertions**

- The mismatch blocks apply before resources change.

**Planned evidence**

- `evidence/RS02/RS02-T003/manifest.json`
- `evidence/RS02/RS02-T003/observations.json`

<a id="rs02-t004"></a>
### RS02-T004 — Secrets never enter rendered plan output

**Category:** security. **Work:** RS02-W02. **Result:** planned / not run.

**Preconditions**

- Secret references and canary credentials exist in an isolated fixture.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect logs, plan artefacts and state access permissions.

**Observable pass assertions**

- Ordinary outputs contain no credential canary; sensitive state is restricted and encrypted.

**Planned evidence**

- `evidence/RS02/RS02-T004/manifest.json`
- `evidence/RS02/RS02-T004/observations.json`

<a id="rs02-t005"></a>
### RS02-T005 — Digest promotion is stable across environments

**Category:** happy_path. **Work:** RS02-W03. **Result:** planned / not run.

**Preconditions**

- A tested application digest and its evidence manifest exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Promote staging to production candidate without rebuilding.

**Observable pass assertions**

- Both stages identify the same immutable image digest and compatible release set.

**Planned evidence**

- `evidence/RS02/RS02-T005/manifest.json`
- `evidence/RS02/RS02-T005/observations.json`

<a id="rs02-t006"></a>
### RS02-T006 — Unverified image and missing evidence block deploy

**Category:** negative. **Work:** RS02-W03. **Result:** planned / not run.

**Preconditions**

- The candidate lacks RS03 verification or a mandatory baseline acceptance.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt promotion in an isolated workflow.

**Observable pass assertions**

- The exact failed gate is named; a green build alone cannot authorise deployment.

**Planned evidence**

- `evidence/RS02/RS02-T006/manifest.json`
- `evidence/RS02/RS02-T006/observations.json`

<a id="rs02-t007"></a>
### RS02-T007 — Partial apply resumes safely

**Category:** recovery. **Work:** RS02-W02, RS02-W05. **Result:** planned / not run.

**Preconditions**

- A disposable apply fails after creating only some resources.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Retry the same declared desired state.

**Observable pass assertions**

- The workflow reconciles existing resources and does not create duplicates or delete unrelated state.

**Planned evidence**

- `evidence/RS02/RS02-T007/manifest.json`
- `evidence/RS02/RS02-T007/observations.json`

<a id="rs02-t008"></a>
### RS02-T008 — Readiness gates traffic and drains in-flight work

**Category:** recovery. **Work:** RS02-W03, RS02-W04. **Result:** planned / not run.

**Preconditions**

- Old/new pools process route and idempotent write traffic.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Deploy a not-ready candidate and then a healthy one.

**Observable pass assertions**

- The not-ready pool receives no traffic; healthy switch/drain respects deadlines and graph pinning.

**Planned evidence**

- `evidence/RS02/RS02-T008/manifest.json`
- `evidence/RS02/RS02-T008/observations.json`

<a id="rs02-t009"></a>
### RS02-T009 — App rollback preserves post-release writes

**Category:** recovery. **Work:** RS02-W04. **Result:** planned / not run.

**Preconditions**

- A compatible prior app exists; editors write after new release.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Revert the application using the release runbook.

**Observable pass assertions**

- Acknowledged content and grants survive; no source rollback restores an older user-state snapshot.

**Planned evidence**

- `evidence/RS02/RS02-T009/manifest.json`
- `evidence/RS02/RS02-T009/observations.json`

<a id="rs02-t010"></a>
### RS02-T010 — Drift and destructive replacement require review

**Category:** negative. **Work:** RS02-W02, RS02-W05. **Result:** planned / not run.

**Preconditions**

- A review copy includes database replacement or manual security drift.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Generate and inspect the next plan.

**Observable pass assertions**

- Destruction is explicit and blocked by default; drift never authorises automatic data loss.

**Planned evidence**

- `evidence/RS02/RS02-T010/manifest.json`
- `evidence/RS02/RS02-T010/observations.json`

<a id="rs02-t011"></a>
### RS02-T011 — Disposable reconstruction proves repeatability

**Category:** compatibility. **Work:** RS02-W04, RS02-W05. **Result:** planned / not run.

**Preconditions**

- A permitted empty target and required backups/artefacts are available.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Reconstruct and run baseline public/editor smoke journeys.

**Observable pass assertions**

- Functional dependencies, access policy and releases are proven from recorded inputs, not a pre-existing workstation.

**Planned evidence**

- `evidence/RS02/RS02-T011/manifest.json`
- `evidence/RS02/RS02-T011/observations.json`

<a id="rs02-t012"></a>
### RS02-T012 — Budget and missing deployment authority remain gates

**Category:** data_quality. **Work:** RS02-W01, RS02-W03, RS02-W05. **Result:** planned / not run.

**Preconditions**

- The target is costed but no actual account/DNS permission is supplied.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Prepare the concrete deploy dossier.

**Observable pass assertions**

- The plan is reviewable with cost assumptions; external apply/deployment remains unexecuted and blocked.

**Planned evidence**

- `evidence/RS02/RS02-T012/manifest.json`
- `evidence/RS02/RS02-T012/observations.json`

<a id="rs02-t013"></a>
### RS02-T013 — Late acceptance is not a start prerequisite

**Category:** compatibility. **Work:** RS02-W05. **Result:** planned / not run.

**Preconditions**

- Implementation modules do not exist; final source/operator/deployment acceptance is pending.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Schedule design and local module work through typed reference roles.
2. Attempt to treat every P15 reference as a required completed predecessor.

**Observable pass assertions**

- Local design/implementation can proceed from available contracts; final acceptance remains gated. The second interpretation is rejected and does not create an artificial go-live-before-build requirement.

**Planned evidence**

- `evidence/RS02/RS02-T013/manifest.json`
- `evidence/RS02/RS02-T013/observations.json`

<a id="rs02-t014"></a>
### RS02-T014 — Unactivated extension cannot become an original core prerequisite

**Category:** compatibility. **Work:** RS02-W05. **Result:** planned / not run.

**Preconditions**

- The original core is evaluated without activating optional report capabilities.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Review the original final closure and supplemental capability applicability decisions.

**Observable pass assertions**

- Optional scope remains separate and visibly unactivated. No merge, hidden optional dependency or invented passing result is introduced; required applicable production contracts still need their stated evidence.

**Planned evidence**

- `evidence/RS02/RS02-T014/manifest.json`
- `evidence/RS02/RS02-T014/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
