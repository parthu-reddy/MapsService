# RS11 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS11-W01 | Differences and admissible comparisons are explicit | Not run |
| RS11-W02 | All candidates identify exact source/profile/version inputs | Not run |
| RS11-W03 | Unsupported/illegal behaviour cannot win on speed | Not run |
| RS11-W04 | Raw comparable results include failures and resource use | Not run |
| RS11-W05 | Recommendation is evidence-based and cannot automatically replace production | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS11-T001](#rs11-t001) — Candidates use one dated source lineage | data_quality | RS11-W01, RS11-W02 |
| [RS11-T002](#rs11-t002) — Illegal fast route fails before timing rank | security | RS11-W03 |
| [RS11-T003](#rs11-t003) — Different objectives are not mislabelled equivalence | data_quality | RS11-W01, RS11-W03 |
| [RS11-T004](#rs11-t004) — Unsupported modes remain unsupported cells | negative | RS11-W02, RS11-W03 |
| [RS11-T005](#rs11-t005) — Exact edge and metadata association are evaluated | data_quality | RS11-W02, RS11-W03 |
| [RS11-T006](#rs11-t006) — Cold and warm timings are separated | performance | RS11-W04 |
| [RS11-T007](#rs11-t007) — Hardware and concurrency accounting are comparable | performance | RS11-W01, RS11-W04 |
| [RS11-T008](#rs11-t008) — Build and update resource costs are retained | performance | RS11-W02, RS11-W04 |
| [RS11-T009](#rs11-t009) — Missing engine prerequisite is blocked | negative | RS11-W02, RS11-W05 |
| [RS11-T010](#rs11-t010) — Fault and cancellation behaviour is compared | recovery | RS11-W03, RS11-W04 |
| [RS11-T011](#rs11-t011) — Rebinding and migration costs affect decision | compatibility | RS11-W03, RS11-W05 |
| [RS11-T012](#rs11-t012) — Benchmark cannot switch active production | security | RS11-W05 |

## Reproducible procedures

<a id="rs11-t001"></a>
### RS11-T001 — Candidates use one dated source lineage

**Category:** data_quality. **Work:** RS11-W01, RS11-W02. **Result:** planned / not run.

**Preconditions**

- Three engine builds have recorded input manifests.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Compare input hashes, extract policies and machine settings.

**Observable pass assertions**

- Any mismatch is explicit or invalidates a purported controlled comparison.

**Planned evidence**

- `evidence/RS11/RS11-T001/manifest.json`
- `evidence/RS11/RS11-T001/observations.json`

<a id="rs11-t002"></a>
### RS11-T002 — Illegal fast route fails before timing rank

**Category:** security. **Work:** RS11-W03. **Result:** planned / not run.

**Preconditions**

- One candidate returns a quick prohibited turn/one-way path.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run the independent legality corpus.

**Observable pass assertions**

- The failing candidate cannot be declared superior from latency.

**Planned evidence**

- `evidence/RS11/RS11-T002/manifest.json`
- `evidence/RS11/RS11-T002/observations.json`

<a id="rs11-t003"></a>
### RS11-T003 — Different objectives are not mislabelled equivalence

**Category:** data_quality. **Work:** RS11-W01, RS11-W03. **Result:** planned / not run.

**Preconditions**

- Profiles use different preferences and ETA models.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Compare alternatives and independently inspect path metrics.

**Observable pass assertions**

- Objective differences are recorded; geometry identity is not a correctness oracle.

**Planned evidence**

- `evidence/RS11/RS11-T003/manifest.json`
- `evidence/RS11/RS11-T003/observations.json`

<a id="rs11-t004"></a>
### RS11-T004 — Unsupported modes remain unsupported cells

**Category:** negative. **Work:** RS11-W02, RS11-W03. **Result:** planned / not run.

**Preconditions**

- One engine lacks a required profile or analysis action.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Invoke the capability fixture.

**Observable pass assertions**

- No silent fallback to car or substitute action is counted as support.

**Planned evidence**

- `evidence/RS11/RS11-T004/manifest.json`
- `evidence/RS11/RS11-T004/observations.json`

<a id="rs11-t005"></a>
### RS11-T005 — Exact edge and metadata association are evaluated

**Category:** data_quality. **Work:** RS11-W02, RS11-W03. **Result:** planned / not run.

**Preconditions**

- Parallel roads, flyovers and partial-edge records exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Bind the same intended paths in each supported candidate.

**Observable pass assertions**

- Accuracy/confidence and graph identity are proven or flagged; timing cannot excuse wrong-road metadata.

**Planned evidence**

- `evidence/RS11/RS11-T005/manifest.json`
- `evidence/RS11/RS11-T005/observations.json`

<a id="rs11-t006"></a>
### RS11-T006 — Cold and warm timings are separated

**Category:** performance. **Work:** RS11-W04. **Result:** planned / not run.

**Preconditions**

- Declared cache/reset policy is implemented.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run cold, warmed and mixed workloads.

**Observable pass assertions**

- Each measurement names cache conditions and all failures; no best-case-only claim.

**Planned evidence**

- `evidence/RS11/RS11-T006/manifest.json`
- `evidence/RS11/RS11-T006/observations.json`

<a id="rs11-t007"></a>
### RS11-T007 — Hardware and concurrency accounting are comparable

**Category:** performance. **Work:** RS11-W01, RS11-W04. **Result:** planned / not run.

**Preconditions**

- Candidates have equal declared resource budgets.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run open arrival/load protocols and record drops.

**Observable pass assertions**

- Reported saturation/latency cannot omit queued, unsent or timed-out requests.

**Planned evidence**

- `evidence/RS11/RS11-T007/manifest.json`
- `evidence/RS11/RS11-T007/observations.json`

<a id="rs11-t008"></a>
### RS11-T008 — Build and update resource costs are retained

**Category:** performance. **Work:** RS11-W02, RS11-W04. **Result:** planned / not run.

**Preconditions**

- Small and representative graph builds are permitted.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure build/rebuild, scratch peak, RAM, graph size and startup.

**Observable pass assertions**

- Query latency is not the sole operating-cost criterion.

**Planned evidence**

- `evidence/RS11/RS11-T008/manifest.json`
- `evidence/RS11/RS11-T008/observations.json`

<a id="rs11-t009"></a>
### RS11-T009 — Missing engine prerequisite is blocked

**Category:** negative. **Work:** RS11-W02, RS11-W05. **Result:** planned / not run.

**Preconditions**

- A candidate licence/binary/profile input is unavailable.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt dossier closure.

**Observable pass assertions**

- The candidate remains untested/blocked, not fabricated as passing or failing performance.

**Planned evidence**

- `evidence/RS11/RS11-T009/manifest.json`
- `evidence/RS11/RS11-T009/observations.json`

<a id="rs11-t010"></a>
### RS11-T010 — Fault and cancellation behaviour is compared

**Category:** recovery. **Work:** RS11-W03, RS11-W04. **Result:** planned / not run.

**Preconditions**

- Each candidate has a bounded deadline test path.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Delay/stop engines and cancel long queries.

**Observable pass assertions**

- Unavailable/no-route/cancelled states and resource recovery are measured under the same contract.

**Planned evidence**

- `evidence/RS11/RS11-T010/manifest.json`
- `evidence/RS11/RS11-T010/observations.json`

<a id="rs11-t011"></a>
### RS11-T011 — Rebinding and migration costs affect decision

**Category:** compatibility. **Work:** RS11-W03, RS11-W05. **Result:** planned / not run.

**Preconditions**

- Saved G1 paths and durable road records exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Simulate a candidate-engine graph transition.

**Observable pass assertions**

- Edge identities are not assumed portable; ambiguous migration and historical replay limits are documented.

**Planned evidence**

- `evidence/RS11/RS11-T011/manifest.json`
- `evidence/RS11/RS11-T011/observations.json`

<a id="rs11-t012"></a>
### RS11-T012 — Benchmark cannot switch active production

**Category:** security. **Work:** RS11-W05. **Result:** planned / not run.

**Preconditions**

- A winning fixture candidate and existing active manifest exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Finish the research run without deployment authority.

**Observable pass assertions**

- Only a recommendation/evidence dossier is produced; active engine and user data remain unchanged.

**Planned evidence**

- `evidence/RS11/RS11-T012/manifest.json`
- `evidence/RS11/RS11-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
