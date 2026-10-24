# RS10 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS10-W01 | Base snapshot and upstream sequence identity are compatible and auditable | Not run |
| RS10-W02 | Gaps/reordering/corruption are detected before apply | Not run |
| RS10-W03 | Crash recovery and reference/deletion semantics preserve correctness | Not run |
| RS10-W04 | Graph/map/search/bindings use compatible input state before activation | Not run |
| RS10-W05 | Chain loss cannot damage active serving data | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS10-T001](#rs10-t001) — Compatible snapshot begins at exact sequence | happy_path | RS10-W01, RS10-W02 |
| [RS10-T002](#rs10-t002) — Incompatible regional or planet feed is rejected | negative | RS10-W01 |
| [RS10-T003](#rs10-t003) — Gap and out-of-order diffs block apply | negative | RS10-W02 |
| [RS10-T004](#rs10-t004) — Duplicate diff cannot duplicate features | concurrency | RS10-W02, RS10-W03 |
| [RS10-T005](#rs10-t005) — Checksum mismatch preserves source state | security | RS10-W02 |
| [RS10-T006](#rs10-t006) — Crash between apply and checkpoint resumes once | recovery | RS10-W03 |
| [RS10-T007](#rs10-t007) — Deleted moved and retagged features propagate | data_quality | RS10-W03, RS10-W04 |
| [RS10-T008](#rs10-t008) — Boundary relation references remain complete | data_quality | RS10-W03, RS10-W04 |
| [RS10-T009](#rs10-t009) — Failed candidate never activates partial freshness | recovery | RS10-W04 |
| [RS10-T010](#rs10-t010) — Feed rewind or unavailable history forces safe resnapshot | negative | RS10-W01, RS10-W05 |
| [RS10-T011](#rs10-t011) — Backlog disk and runtime are bounded | performance | RS10-W02, RS10-W05 |
| [RS10-T012](#rs10-t012) — Source rollback preserves user records | recovery | RS10-W04, RS10-W05 |

## Reproducible procedures

<a id="rs10-t001"></a>
### RS10-T001 — Compatible snapshot begins at exact sequence

**Category:** happy_path. **Work:** RS10-W01, RS10-W02. **Result:** planned / not run.

**Preconditions**

- A known snapshot/feed pair and state file exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply the next valid fixture diff.

**Observable pass assertions**

- Source timestamp/sequence lineage is exact and no interval is silently skipped.

**Planned evidence**

- `evidence/RS10/RS10-T001/manifest.json`
- `evidence/RS10/RS10-T001/observations.json`

<a id="rs10-t002"></a>
### RS10-T002 — Incompatible regional or planet feed is rejected

**Category:** negative. **Work:** RS10-W01. **Result:** planned / not run.

**Preconditions**

- Snapshot and diff originate from incompatible feed/extract policies.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt chain initialisation.

**Observable pass assertions**

- The mismatch blocks catch-up; timestamps alone do not establish compatibility.

**Planned evidence**

- `evidence/RS10/RS10-T002/manifest.json`
- `evidence/RS10/RS10-T002/observations.json`

<a id="rs10-t003"></a>
### RS10-T003 — Gap and out-of-order diffs block apply

**Category:** negative. **Work:** RS10-W02. **Result:** planned / not run.

**Preconditions**

- Diffs n, n+2 and reordered n+1 are available.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Try each invalid order and then the complete chain.

**Observable pass assertions**

- Only a continuous admitted chain can advance the checkpoint.

**Planned evidence**

- `evidence/RS10/RS10-T003/manifest.json`
- `evidence/RS10/RS10-T003/observations.json`

<a id="rs10-t004"></a>
### RS10-T004 — Duplicate diff cannot duplicate features

**Category:** concurrency. **Work:** RS10-W02, RS10-W03. **Result:** planned / not run.

**Preconditions**

- Two workers/retries receive the same sequence.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply concurrently with a barrier.

**Observable pass assertions**

- One logical sequence advance occurs; identity/counts remain correct.

**Planned evidence**

- `evidence/RS10/RS10-T004/manifest.json`
- `evidence/RS10/RS10-T004/observations.json`

<a id="rs10-t005"></a>
### RS10-T005 — Checksum mismatch preserves source state

**Category:** security. **Work:** RS10-W02. **Result:** planned / not run.

**Preconditions**

- A downloaded diff differs from its recorded object hash.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt parse/apply.

**Observable pass assertions**

- Corrupt input is quarantined before state/checkpoint advancement.

**Planned evidence**

- `evidence/RS10/RS10-T005/manifest.json`
- `evidence/RS10/RS10-T005/observations.json`

<a id="rs10-t006"></a>
### RS10-T006 — Crash between apply and checkpoint resumes once

**Category:** recovery. **Work:** RS10-W03. **Result:** planned / not run.

**Preconditions**

- A deterministic crash point surrounds transactional apply/checkpoint.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Crash before and after commit; retry.

**Observable pass assertions**

- Recovered state identifies whether sequence committed; no skipped or double-applied changes occur.

**Planned evidence**

- `evidence/RS10/RS10-T006/manifest.json`
- `evidence/RS10/RS10-T006/observations.json`

<a id="rs10-t007"></a>
### RS10-T007 — Deleted moved and retagged features propagate

**Category:** data_quality. **Work:** RS10-W03, RS10-W04. **Result:** planned / not run.

**Preconditions**

- Fixtures delete a road/POI, move geometry and change access.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply, rebuild and compare dependent candidates.

**Observable pass assertions**

- Stale objects disappear or become reviewed bindings; legal/profile changes reach the graph.

**Planned evidence**

- `evidence/RS10/RS10-T007/manifest.json`
- `evidence/RS10/RS10-T007/observations.json`

<a id="rs10-t008"></a>
### RS10-T008 — Boundary relation references remain complete

**Category:** data_quality. **Work:** RS10-W03, RS10-W04. **Result:** planned / not run.

**Preconditions**

- A relation references nodes/ways outside supported product coverage.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply relation edits then re-extract with the adopted strategy.

**Observable pass assertions**

- Required references are retained for processing; product coverage does not expand.

**Planned evidence**

- `evidence/RS10/RS10-T008/manifest.json`
- `evidence/RS10/RS10-T008/observations.json`

<a id="rs10-t009"></a>
### RS10-T009 — Failed candidate never activates partial freshness

**Category:** recovery. **Work:** RS10-W04. **Result:** planned / not run.

**Preconditions**

- Diff applies successfully but graph or search QA fails.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt release activation.

**Observable pass assertions**

- The old compatible release remains active; source catch-up is not falsely labelled serving freshness.

**Planned evidence**

- `evidence/RS10/RS10-T009/manifest.json`
- `evidence/RS10/RS10-T009/observations.json`

<a id="rs10-t010"></a>
### RS10-T010 — Feed rewind or unavailable history forces safe resnapshot

**Category:** negative. **Work:** RS10-W01, RS10-W05. **Result:** planned / not run.

**Preconditions**

- Upstream state rewinds or a required retained diff is missing.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt catch-up and execute resnapshot fallback.

**Observable pass assertions**

- No guessed skip; a new verified base/checkpoint is adopted without damaging active data.

**Planned evidence**

- `evidence/RS10/RS10-T010/manifest.json`
- `evidence/RS10/RS10-T010/observations.json`

<a id="rs10-t011"></a>
### RS10-T011 — Backlog disk and runtime are bounded

**Category:** performance. **Work:** RS10-W02, RS10-W05. **Result:** planned / not run.

**Preconditions**

- A representative catch-up backlog exceeds one job budget.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run under fixed scratch/time limits.

**Observable pass assertions**

- Checkpointed work pauses/fails visibly; no active data or unrelated staging is deleted for space.

**Planned evidence**

- `evidence/RS10/RS10-T011/manifest.json`
- `evidence/RS10/RS10-T011/observations.json`

<a id="rs10-t012"></a>
### RS10-T012 — Source rollback preserves user records

**Category:** recovery. **Work:** RS10-W04, RS10-W05. **Result:** planned / not run.

**Preconditions**

- Editors commit metadata during catch-up and candidate activation.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Rollback only the data release after a failed canary.

**Observable pass assertions**

- User revisions/grants survive; ambiguous changed-road binding remains review-required.

**Planned evidence**

- `evidence/RS10/RS10-T012/manifest.json`
- `evidence/RS10/RS10-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
