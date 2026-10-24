# RS14 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS14-W01 | Motorcycle and scooter meanings/options are separate and validated | Not run |
| RS14-W02 | Unsupported mode fails rather than falls back | Not run |
| RS14-W03 | Hard restrictions hold for both profiles | Not run |
| RS14-W04 | No cross-mode cached path or annotation contamination | Not run |
| RS14-W05 | Only proved mode claims become available | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS14-T001](#rs14-t001) — Each advertised mode uses actual engine profile | happy_path | RS14-W01, RS14-W02 |
| [RS14-T002](#rs14-t002) — Unsupported mode never maps to car | negative | RS14-W02 |
| [RS14-T003](#rs14-t003) — One-way and turn restrictions remain hard | security | RS14-W03 |
| [RS14-T004](#rs14-t004) — Access and road-class corpus is reviewed | data_quality | RS14-W01, RS14-W03 |
| [RS14-T005](#rs14-t005) — Ferry and coverage policy stays consistent | boundary | RS14-W03 |
| [RS14-T006](#rs14-t006) — Vehicle option boundaries are explicit | boundary | RS14-W01, RS14-W02 |
| [RS14-T007](#rs14-t007) — Cache cannot share car and motorcycle results | security | RS14-W04 |
| [RS14-T008](#rs14-t008) — Mode change creates immutable new saved path | data_quality | RS14-W04 |
| [RS14-T009](#rs14-t009) — Two-wheeler control scope is separate | compatibility | RS14-W03, RS14-W04 |
| [RS14-T010](#rs14-t010) — Graph upgrade revalidates mode corpus | recovery | RS14-W03, RS14-W05 |
| [RS14-T011](#rs14-t011) — Profile performance is measured independently | performance | RS14-W05 |
| [RS14-T012](#rs14-t012) — Feature withdrawal leaves core modes usable | recovery | RS14-W02, RS14-W05 |

## Reproducible procedures

<a id="rs14-t001"></a>
### RS14-T001 — Each advertised mode uses actual engine profile

**Category:** happy_path. **Work:** RS14-W01, RS14-W02. **Result:** planned / not run.

**Preconditions**

- Pinned engine exposes one or both tested capabilities.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Calculate each advertised mode and inspect adapter payload.

**Observable pass assertions**

- Correct profile/version is used; absent capability remains unsupported.

**Planned evidence**

- `evidence/RS14/RS14-T001/manifest.json`
- `evidence/RS14/RS14-T001/observations.json`

<a id="rs14-t002"></a>
### RS14-T002 — Unsupported mode never maps to car

**Category:** negative. **Work:** RS14-W02. **Result:** planned / not run.

**Preconditions**

- An isolated engine lacks scooter support.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Request scooter explicitly.

**Observable pass assertions**

- Typed unsupported response; no successful car result is labelled scooter.

**Planned evidence**

- `evidence/RS14/RS14-T002/manifest.json`
- `evidence/RS14/RS14-T002/observations.json`

<a id="rs14-t003"></a>
### RS14-T003 — One-way and turn restrictions remain hard

**Category:** security. **Work:** RS14-W03. **Result:** planned / not run.

**Preconditions**

- Known directed and turn-restricted fixture roads exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply strongest allowed soft preference.

**Observable pass assertions**

- No profile chooses illegal transitions to satisfy preference.

**Planned evidence**

- `evidence/RS14/RS14-T003/manifest.json`
- `evidence/RS14/RS14-T003/observations.json`

<a id="rs14-t004"></a>
### RS14-T004 — Access and road-class corpus is reviewed

**Category:** data_quality. **Work:** RS14-W01, RS14-W03. **Result:** planned / not run.

**Preconditions**

- India cases cover private/controlled access and ambiguous tagging.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Evaluate each mode under the frozen policy.

**Observable pass assertions**

- Expected admissibility is independently reviewed; missing source evidence remains a limitation.

**Planned evidence**

- `evidence/RS14/RS14-T004/manifest.json`
- `evidence/RS14/RS14-T004/observations.json`

<a id="rs14-t005"></a>
### RS14-T005 — Ferry and coverage policy stays consistent

**Category:** boundary. **Work:** RS14-W03. **Result:** planned / not run.

**Preconditions**

- Routes include ferry, islands and an outside-coverage detour.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Calculate both supported modes.

**Observable pass assertions**

- Full-path policy applies; inside endpoints alone cannot legitimise outside travel.

**Planned evidence**

- `evidence/RS14/RS14-T005/manifest.json`
- `evidence/RS14/RS14-T005/observations.json`

<a id="rs14-t006"></a>
### RS14-T006 — Vehicle option boundaries are explicit

**Category:** boundary. **Work:** RS14-W01, RS14-W02. **Result:** planned / not run.

**Preconditions**

- Supported finite option ranges are frozen.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Send minimum, maximum, outside-range and unknown options.

**Observable pass assertions**

- Valid values are preserved; invalid/unsupported controls are rejected before engine fallback/clamping.

**Planned evidence**

- `evidence/RS14/RS14-T006/manifest.json`
- `evidence/RS14/RS14-T006/observations.json`

<a id="rs14-t007"></a>
### RS14-T007 — Cache cannot share car and motorcycle results

**Category:** security. **Work:** RS14-W04. **Result:** planned / not run.

**Preconditions**

- Identical OD inputs have distinct legal optimal paths by mode.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Warm one mode then query another concurrently.

**Observable pass assertions**

- Cache identities include mode/profile/control context; no cross-mode path contamination.

**Planned evidence**

- `evidence/RS14/RS14-T007/manifest.json`
- `evidence/RS14/RS14-T007/observations.json`

<a id="rs14-t008"></a>
### RS14-T008 — Mode change creates immutable new saved path

**Category:** data_quality. **Work:** RS14-W04. **Result:** planned / not run.

**Preconditions**

- A saved auto path has segment annotations.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Recalculate and save as motorcycle.

**Observable pass assertions**

- New path revision is explicit; incompatible annotations require review and old history remains.

**Planned evidence**

- `evidence/RS14/RS14-T008/manifest.json`
- `evidence/RS14/RS14-T008/observations.json`

<a id="rs14-t009"></a>
### RS14-T009 — Two-wheeler control scope is separate

**Category:** compatibility. **Work:** RS14-W03, RS14-W04. **Result:** planned / not run.

**Preconditions**

- A typed rule applies only to one reviewed mode.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Calculate other modes/directions.

**Observable pass assertions**

- Rule affects only admitted profile/scope; arbitrary metadata stays inert.

**Planned evidence**

- `evidence/RS14/RS14-T009/manifest.json`
- `evidence/RS14/RS14-T009/observations.json`

<a id="rs14-t010"></a>
### RS14-T010 — Graph upgrade revalidates mode corpus

**Category:** recovery. **Work:** RS14-W03, RS14-W05. **Result:** planned / not run.

**Preconditions**

- Candidate graph changes access tags and profile configuration.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run candidate QA and attempt activation.

**Observable pass assertions**

- Failed required legality keeps candidate unavailable for that mode; baseline modes are independently assessed.

**Planned evidence**

- `evidence/RS14/RS14-T010/manifest.json`
- `evidence/RS14/RS14-T010/observations.json`

<a id="rs14-t011"></a>
### RS14-T011 — Profile performance is measured independently

**Category:** performance. **Work:** RS14-W05. **Result:** planned / not run.

**Preconditions**

- Short/long/dense/unreachable corpus exists per mode.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure cold/warm and error cases.

**Observable pass assertions**

- Published capability/performance is supported by mode-specific evidence and no unsupported live ETA claim.

**Planned evidence**

- `evidence/RS14/RS14-T011/manifest.json`
- `evidence/RS14/RS14-T011/observations.json`

<a id="rs14-t012"></a>
### RS14-T012 — Feature withdrawal leaves core modes usable

**Category:** recovery. **Work:** RS14-W02, RS14-W05. **Result:** planned / not run.

**Preconditions**

- A two-wheeler capability fails after a candidate rollout.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Disable/revert only affected capability/profile set.

**Observable pass assertions**

- Core map and independently validated modes remain usable; UI reports unavailability honestly.

**Planned evidence**

- `evidence/RS14/RS14-T012/manifest.json`
- `evidence/RS14/RS14-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
