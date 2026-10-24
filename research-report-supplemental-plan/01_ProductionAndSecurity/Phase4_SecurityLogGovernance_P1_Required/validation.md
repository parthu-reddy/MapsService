# RS04 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS04-W01 | Periods, placement, access, holds and reviewer evidence are explicit | Not run |
| RS04-W02 | Useful traceability exists without raw secrets/location/metadata payload | Not run |
| RS04-W03 | Missing/tampered events and unauthorised deletion are detectable | Not run |
| RS04-W04 | Retention boundaries and bounded failure behaviour are proven | Not run |
| RS04-W05 | Authorised reviewer can retrieve the required intact timeline | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS04-T001](#rs04-t001) — Retention is log-class specific | data_quality | RS04-W01 |
| [RS04-T002](#rs04-t002) — Canaries are redacted before collection | security | RS04-W02 |
| [RS04-T003](#rs04-t003) — Unauthorised delete and export fail | security | RS04-W03 |
| [RS04-T004](#rs04-t004) — Tampered or missing sequence is detected | security | RS04-W03 |
| [RS04-T005](#rs04-t005) — Retention cutoff uses controlled clock | boundary | RS04-W01, RS04-W04 |
| [RS04-T006](#rs04-t006) — Hold prevents expiry and release resumes it | boundary | RS04-W04 |
| [RS04-T007](#rs04-t007) — Collector outage does not lose atomic mutation audit | recovery | RS04-W03, RS04-W04 |
| [RS04-T008](#rs04-t008) — Clock skew is visible in incident reconstruction | data_quality | RS04-W02, RS04-W05 |
| [RS04-T009](#rs04-t009) — Protected log storage obeys placement policy | security | RS04-W01, RS04-W03 |
| [RS04-T010](#rs04-t010) — Queries and incident export are bounded | performance | RS04-W04, RS04-W05 |
| [RS04-T011](#rs04-t011) — Restore preserves holds and security fences | recovery | RS04-W03, RS04-W04, RS04-W05 |
| [RS04-T012](#rs04-t012) — Applicability changes reopen affected acceptance | data_quality | RS04-W01, RS04-W05 |
| [RS04-T013](#rs04-t013) — Whole log-tail truncation is detected | security | RS04-W05 |
| [RS04-T014](#rs04-t014) — Recomputed local hashes cannot forge accepted history | security | RS04-W05 |

## Reproducible procedures

<a id="rs04-t001"></a>
### RS04-T001 — Retention is log-class specific

**Category:** data_quality. **Work:** RS04-W01. **Result:** planned / not run.

**Preconditions**

- Security, debug, metric and diagnostic classes have independent policy fixtures.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Remove applicability evidence or apply one period indiscriminately.

**Observable pass assertions**

- Review fails incomplete policy; the report is not treated as proof of a universal legal period.

**Planned evidence**

- `evidence/RS04/RS04-T001/manifest.json`
- `evidence/RS04/RS04-T001/observations.json`

<a id="rs04-t002"></a>
### RS04-T002 — Canaries are redacted before collection

**Category:** security. **Work:** RS04-W02. **Result:** planned / not run.

**Preconditions**

- Authentication, route and arbitrary-field canaries are sent through success/error paths.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect local and central event payloads.

**Observable pass assertions**

- Ordinary logs contain no secret/raw location/full custom-field canary; necessary references follow the approved schema.

**Planned evidence**

- `evidence/RS04/RS04-T002/manifest.json`
- `evidence/RS04/RS04-T002/observations.json`

<a id="rs04-t003"></a>
### RS04-T003 — Unauthorised delete and export fail

**Category:** security. **Work:** RS04-W03. **Result:** planned / not run.

**Preconditions**

- Writer, reviewer and retention-admin roles are separate.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt cross-role log deletion and bulk export.

**Observable pass assertions**

- Writers cannot erase evidence or export it; authorised actions are themselves audited.

**Planned evidence**

- `evidence/RS04/RS04-T003/manifest.json`
- `evidence/RS04/RS04-T003/observations.json`

<a id="rs04-t004"></a>
### RS04-T004 — Tampered or missing sequence is detected

**Category:** security. **Work:** RS04-W03. **Result:** planned / not run.

**Preconditions**

- A disposable log chain contains known event IDs/checksums.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Alter or remove one segment.

**Observable pass assertions**

- Integrity/gap verification reports the exact affected scope and does not present a complete incident timeline.

**Planned evidence**

- `evidence/RS04/RS04-T004/manifest.json`
- `evidence/RS04/RS04-T004/observations.json`

<a id="rs04-t005"></a>
### RS04-T005 — Retention cutoff uses controlled clock

**Category:** boundary. **Work:** RS04-W01, RS04-W04. **Result:** planned / not run.

**Preconditions**

- The adopted period and UTC fake clock are fixed.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run expiry at cutoff minus one tick, cutoff and after cutoff.

**Observable pass assertions**

- The declared boundary is deterministic; no premature deletion or unbounded retention occurs.

**Planned evidence**

- `evidence/RS04/RS04-T005/manifest.json`
- `evidence/RS04/RS04-T005/observations.json`

<a id="rs04-t006"></a>
### RS04-T006 — Hold prevents expiry and release resumes it

**Category:** boundary. **Work:** RS04-W04. **Result:** planned / not run.

**Preconditions**

- A restricted hold applies to one event scope.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Expire held/unheld items, then authorise hold release.

**Observable pass assertions**

- Only the held scope is preserved; release is audited and normal policy resumes.

**Planned evidence**

- `evidence/RS04/RS04-T006/manifest.json`
- `evidence/RS04/RS04-T006/observations.json`

<a id="rs04-t007"></a>
### RS04-T007 — Collector outage does not lose atomic mutation audit

**Category:** recovery. **Work:** RS04-W03, RS04-W04. **Result:** planned / not run.

**Preconditions**

- Domain outbox works but external collector is down.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Commit permitted writes; fill bounded spool; recover collector.

**Observable pass assertions**

- Atomic audit proof persists; the adopted backpressure/block policy is explicit and duplicate delivery is deduplicated.

**Planned evidence**

- `evidence/RS04/RS04-T007/manifest.json`
- `evidence/RS04/RS04-T007/observations.json`

<a id="rs04-t008"></a>
### RS04-T008 — Clock skew is visible in incident reconstruction

**Category:** data_quality. **Work:** RS04-W02, RS04-W05. **Result:** planned / not run.

**Preconditions**

- Two hosts have a known injected clock offset.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Collect a cross-service incident trace.

**Observable pass assertions**

- The timeline records skew/uncertainty and correlation rather than claiming false exact ordering.

**Planned evidence**

- `evidence/RS04/RS04-T008/manifest.json`
- `evidence/RS04/RS04-T008/observations.json`

<a id="rs04-t009"></a>
### RS04-T009 — Protected log storage obeys placement policy

**Category:** security. **Work:** RS04-W01, RS04-W03. **Result:** planned / not run.

**Preconditions**

- Primary storage is approved but a replication/export target is not.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Validate effective settings and attempt export.

**Observable pass assertions**

- RS01 policy covers logs and copies; disallowed target is blocked.

**Planned evidence**

- `evidence/RS04/RS04-T009/manifest.json`
- `evidence/RS04/RS04-T009/observations.json`

<a id="rs04-t010"></a>
### RS04-T010 — Queries and incident export are bounded

**Category:** performance. **Work:** RS04-W04, RS04-W05. **Result:** planned / not run.

**Preconditions**

- A retained representative log volume and isolated reviewer exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Retrieve a scoped incident and attempt an over-budget broad query.

**Observable pass assertions**

- Useful incident evidence meets the adopted retrieval budget; overload is explicit and secrets are not exposed.

**Planned evidence**

- `evidence/RS04/RS04-T010/manifest.json`
- `evidence/RS04/RS04-T010/observations.json`

<a id="rs04-t011"></a>
### RS04-T011 — Restore preserves holds and security fences

**Category:** recovery. **Work:** RS04-W03, RS04-W04, RS04-W05. **Result:** planned / not run.

**Preconditions**

- Backup predates a hold/revocation; current security history remains external to it.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Restore and reconcile before protected log access opens.

**Observable pass assertions**

- Current holds/access policy are reapplied; old state cannot reopen unauthorised access or prematurely expire required proof.

**Planned evidence**

- `evidence/RS04/RS04-T011/manifest.json`
- `evidence/RS04/RS04-T011/observations.json`

<a id="rs04-t012"></a>
### RS04-T012 — Applicability changes reopen affected acceptance

**Category:** data_quality. **Work:** RS04-W01, RS04-W05. **Result:** planned / not run.

**Preconditions**

- An adopted obligation or operator classification changes in a review copy.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Recompute impacted retention and release gates.

**Observable pass assertions**

- Affected acceptance is reopened with owner/version; unrelated data is not blindly kept or purged.

**Planned evidence**

- `evidence/RS04/RS04-T012/manifest.json`
- `evidence/RS04/RS04-T012/observations.json`

<a id="rs04-t013"></a>
### RS04-T013 — Whole log-tail truncation is detected

**Category:** security. **Work:** RS04-W05. **Result:** planned / not run.

**Preconditions**

- A protected expected checkpoint or equivalent trusted retention authority exists outside the mutable log segment under test.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Delete the last retained segment without updating the protected authority.
2. Run integrity/gap verification.

**Observable pass assertions**

- The missing tail is reported; absence of a later local hash is not mistaken for a complete timeline. Authorised policy expiry is distinguished from deletion.

**Planned evidence**

- `evidence/RS04/RS04-T013/manifest.json`
- `evidence/RS04/RS04-T013/observations.json`

<a id="rs04-t014"></a>
### RS04-T014 — Recomputed local hashes cannot forge accepted history

**Category:** security. **Work:** RS04-W05. **Result:** planned / not run.

**Preconditions**

- The chosen threat model allows local segment mutation but protects the declared checkpoint/root or equivalent storage proof.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Rewrite fixture history and recompute local chain hashes.
2. Verify against the independent authority.

**Observable pass assertions**

- The forged history fails the adopted integrity proof; evidence states the actual trust boundary and never claims resistance to compromise of every trust authority.

**Planned evidence**

- `evidence/RS04/RS04-T014/manifest.json`
- `evidence/RS04/RS04-T014/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
