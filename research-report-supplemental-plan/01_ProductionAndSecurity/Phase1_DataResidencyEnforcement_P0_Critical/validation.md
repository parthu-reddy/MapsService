# RS01 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS01-W01 | Every storage/processing/cache/backup class has an explicit owner and allowed locations | Not run |
| RS01-W02 | A disallowed region or detailed-data CDN policy fails before apply | Not run |
| RS01-W03 | Observed origins, replicas, logging and recovery targets match the approved matrix | Not run |
| RS01-W04 | Recovery and temporary exceptions cannot silently expand approved placement | Not run |
| RS01-W05 | Positive worldwide access and negative disallowed-copy cases both pass | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS01-T001](#rs01-t001) — Every data class has a placement owner | data_quality | RS01-W01 |
| [RS01-T002](#rs01-t002) — Global shell excludes detailed payload | security | RS01-W01, RS01-W02 |
| [RS01-T003](#rs01-t003) — Region mismatch fails before provisioning | negative | RS01-W02 |
| [RS01-T004](#rs01-t004) — Observed replica drift is detected | recovery | RS01-W03 |
| [RS01-T005](#rs01-t005) — Builder scratch stays in allowed locations | security | RS01-W03 |
| [RS01-T006](#rs01-t006) — Failover target remains within policy | recovery | RS01-W04 |
| [RS01-T007](#rs01-t007) — Exceptions expire at exact boundary | boundary | RS01-W04 |
| [RS01-T008](#rs01-t008) — Keys and telemetry are independently assessed | security | RS01-W01, RS01-W03 |
| [RS01-T009](#rs01-t009) — Provider policy outage is not a false pass | negative | RS01-W03 |
| [RS01-T010](#rs01-t010) — Private fetches never use shell fallback | security | RS01-W02, RS01-W05 |
| [RS01-T011](#rs01-t011) — Restore reconciles placement with security fence | recovery | RS01-W04, RS01-W05 |
| [RS01-T012](#rs01-t012) — Evidence distinguishes policy from legal clearance | data_quality | RS01-W01, RS01-W05 |

## Reproducible procedures

<a id="rs01-t001"></a>
### RS01-T001 — Every data class has a placement owner

**Category:** data_quality. **Work:** RS01-W01. **Result:** planned / not run.

**Preconditions**

- A fixture inventories every service and storage destination.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Remove the backup or telemetry class from the matrix.

**Observable pass assertions**

- Validation identifies the missing class and prevents a placement-complete verdict.

**Planned evidence**

- `evidence/RS01/RS01-T001/manifest.json`
- `evidence/RS01/RS01-T001/observations.json`

<a id="rs01-t002"></a>
### RS01-T002 — Global shell excludes detailed payload

**Category:** security. **Work:** RS01-W01, RS01-W02. **Result:** planned / not run.

**Preconditions**

- Shell and detailed tiles have distinct origins/cache policies.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Fetch the app from a permitted overseas client; request tile and private paths through the global shell cache.

**Observable pass assertions**

- The shell remains usable worldwide; detailed/private paths cannot enter the shell cache.

**Planned evidence**

- `evidence/RS01/RS01-T002/manifest.json`
- `evidence/RS01/RS01-T002/observations.json`

<a id="rs01-t003"></a>
### RS01-T003 — Region mismatch fails before provisioning

**Category:** negative. **Work:** RS01-W02. **Result:** planned / not run.

**Preconditions**

- An IaC review copy puts a graph bucket or database outside the approved region set.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run the placement guard without applying infrastructure.

**Observable pass assertions**

- The exact resource/class/region is reported; no apply is authorised by a failed check.

**Planned evidence**

- `evidence/RS01/RS01-T003/manifest.json`
- `evidence/RS01/RS01-T003/observations.json`

<a id="rs01-t004"></a>
### RS01-T004 — Observed replica drift is detected

**Category:** recovery. **Work:** RS01-W03. **Result:** planned / not run.

**Preconditions**

- An isolated deployment has an unapproved replication or logging destination.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Compare actual service configuration against the approved matrix.

**Observable pass assertions**

- Drift is actionable and activation is fenced; the check does not inspect only declared IaC.

**Planned evidence**

- `evidence/RS01/RS01-T004/manifest.json`
- `evidence/RS01/RS01-T004/observations.json`

<a id="rs01-t005"></a>
### RS01-T005 — Builder scratch stays in allowed locations

**Category:** security. **Work:** RS01-W03. **Result:** planned / not run.

**Preconditions**

- Graph/geocoder workers contain a source canary.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect scratch volumes, crash dumps, job logs and artefact uploads.

**Observable pass assertions**

- No detailed canary is copied to an unapproved CI or diagnostic destination.

**Planned evidence**

- `evidence/RS01/RS01-T005/manifest.json`
- `evidence/RS01/RS01-T005/observations.json`

<a id="rs01-t006"></a>
### RS01-T006 — Failover target remains within policy

**Category:** recovery. **Work:** RS01-W04. **Result:** planned / not run.

**Preconditions**

- Allowed and disallowed recovery targets are configured in an isolated drill.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Fail the primary and attempt both targets.

**Observable pass assertions**

- Only an admitted target may activate; otherwise recovery remains blocked with an explicit reason.

**Planned evidence**

- `evidence/RS01/RS01-T006/manifest.json`
- `evidence/RS01/RS01-T006/observations.json`

<a id="rs01-t007"></a>
### RS01-T007 — Exceptions expire at exact boundary

**Category:** boundary. **Work:** RS01-W04. **Result:** planned / not run.

**Preconditions**

- A data-class exception has a fixed UTC expiry and fake clock.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Evaluate just before, at and after expiry.

**Observable pass assertions**

- The half-open exception interval is enforced; expired permission cannot become a permanent bypass.

**Planned evidence**

- `evidence/RS01/RS01-T007/manifest.json`
- `evidence/RS01/RS01-T007/observations.json`

<a id="rs01-t008"></a>
### RS01-T008 — Keys and telemetry are independently assessed

**Category:** security. **Work:** RS01-W01, RS01-W03. **Result:** planned / not run.

**Preconditions**

- A database is in-region but keys or raw diagnostic exports are not approved.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run class-aware policy validation.

**Observable pass assertions**

- Database placement cannot grandfather the key or telemetry exception; sensitive exports remain blocked.

**Planned evidence**

- `evidence/RS01/RS01-T008/manifest.json`
- `evidence/RS01/RS01-T008/observations.json`

<a id="rs01-t009"></a>
### RS01-T009 — Provider policy outage is not a false pass

**Category:** negative. **Work:** RS01-W03. **Result:** planned / not run.

**Preconditions**

- One API used to discover replication/backup settings is unavailable.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run the observed-state review.

**Observable pass assertions**

- The missing evidence is unknown/blocked, not an inferred compliant setting.

**Planned evidence**

- `evidence/RS01/RS01-T009/manifest.json`
- `evidence/RS01/RS01-T009/observations.json`

<a id="rs01-t010"></a>
### RS01-T010 — Private fetches never use shell fallback

**Category:** security. **Work:** RS01-W02, RS01-W05. **Result:** planned / not run.

**Preconditions**

- Private tiles fail while a public shell cache remains healthy.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Load editor content and trigger the failure.

**Observable pass assertions**

- The application reports protected content unavailable; it does not proxy private payload through a global public fallback.

**Planned evidence**

- `evidence/RS01/RS01-T010/manifest.json`
- `evidence/RS01/RS01-T010/observations.json`

<a id="rs01-t011"></a>
### RS01-T011 — Restore reconciles placement with security fence

**Category:** recovery. **Work:** RS01-W04, RS01-W05. **Result:** planned / not run.

**Preconditions**

- An isolated restored deployment uses the baseline recovery epoch.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt reopening while placement or current security history is unverified.

**Observable pass assertions**

- Both the placement and existing security-reconciliation gates must pass before protected serving resumes.

**Planned evidence**

- `evidence/RS01/RS01-T011/manifest.json`
- `evidence/RS01/RS01-T011/observations.json`

<a id="rs01-t012"></a>
### RS01-T012 — Evidence distinguishes policy from legal clearance

**Category:** data_quality. **Work:** RS01-W01, RS01-W05. **Result:** planned / not run.

**Preconditions**

- Synthetic tests pass but operator/source applicability is not approved.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Prepare the activation dossier.

**Observable pass assertions**

- Technical policy evidence is retained; legal/source clearance stays unresolved and is not invented.

**Planned evidence**

- `evidence/RS01/RS01-T012/manifest.json`
- `evidence/RS01/RS01-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
