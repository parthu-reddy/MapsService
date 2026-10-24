# RS12 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS12-W01 | Expected legality/cost is independent of the algorithm under test | Not run |
| RS12-W02 | Supported variants identify exact implementation and limitations | Not run |
| RS12-W03 | No stale inadmissible heuristic or customised metric is reused | Not run |
| RS12-W04 | Results are reproducible with seeds and raw distributions | Not run |
| RS12-W05 | No toy benchmark becomes an India production claim | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS12-T001](#rs12-t001) — Reference answers match independent enumeration | happy_path | RS12-W01, RS12-W02 |
| [RS12-T002](#rs12-t002) — Equal cost does not require identical geometry | boundary | RS12-W01, RS12-W02 |
| [RS12-T003](#rs12-t003) — Unreachable nodes return no path | negative | RS12-W01, RS12-W02 |
| [RS12-T004](#rs12-t004) — Direction and turn-state restrictions are retained | security | RS12-W01, RS12-W02 |
| [RS12-T005](#rs12-t005) — Changed costs invalidate inadmissible heuristic | data_quality | RS12-W03 |
| [RS12-T006](#rs12-t006) — Negative costs are explicit unsupported input | negative | RS12-W01, RS12-W03 |
| [RS12-T007](#rs12-t007) — Zero-weight and repeated edges are handled | boundary | RS12-W02, RS12-W03 |
| [RS12-T008](#rs12-t008) — Customisation is separated from preprocessing | performance | RS12-W03, RS12-W04 |
| [RS12-T009](#rs12-t009) — Random seeds are reproducible and preserved | data_quality | RS12-W01, RS12-W04 |
| [RS12-T010](#rs12-t010) — Cancellation bounds research resources | recovery | RS12-W02, RS12-W04 |
| [RS12-T011](#rs12-t011) — Unimplemented concepts are not fabricated | data_quality | RS12-W02, RS12-W05 |
| [RS12-T012](#rs12-t012) — Synthetic speed is not national capacity proof | data_quality | RS12-W04, RS12-W05 |

## Reproducible procedures

<a id="rs12-t001"></a>
### RS12-T001 — Reference answers match independent enumeration

**Category:** happy_path. **Work:** RS12-W01, RS12-W02. **Result:** planned / not run.

**Preconditions**

- Tiny directed graphs have enumerated admissible paths.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run each implemented baseline.

**Observable pass assertions**

- Feasibility and minimum objective agree with the independent oracle.

**Planned evidence**

- `evidence/RS12/RS12-T001/manifest.json`
- `evidence/RS12/RS12-T001/observations.json`

<a id="rs12-t002"></a>
### RS12-T002 — Equal cost does not require identical geometry

**Category:** boundary. **Work:** RS12-W01, RS12-W02. **Result:** planned / not run.

**Preconditions**

- Two admissible paths tie exactly.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Compare algorithm outputs.

**Observable pass assertions**

- Either path may pass; objective and legality determine correctness.

**Planned evidence**

- `evidence/RS12/RS12-T002/manifest.json`
- `evidence/RS12/RS12-T002/observations.json`

<a id="rs12-t003"></a>
### RS12-T003 — Unreachable nodes return no path

**Category:** negative. **Work:** RS12-W01, RS12-W02. **Result:** planned / not run.

**Preconditions**

- A disconnected component exists.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Query between components.

**Observable pass assertions**

- No zero-cost/fabricated path is returned.

**Planned evidence**

- `evidence/RS12/RS12-T003/manifest.json`
- `evidence/RS12/RS12-T003/observations.json`

<a id="rs12-t004"></a>
### RS12-T004 — Direction and turn-state restrictions are retained

**Category:** security. **Work:** RS12-W01, RS12-W02. **Result:** planned / not run.

**Preconditions**

- Graphs include asymmetric arcs and prohibited turn-state transitions.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Query paths that would be cheaper if restrictions were ignored.

**Observable pass assertions**

- Every variant respects the same admissible state graph.

**Planned evidence**

- `evidence/RS12/RS12-T004/manifest.json`
- `evidence/RS12/RS12-T004/observations.json`

<a id="rs12-t005"></a>
### RS12-T005 — Changed costs invalidate inadmissible heuristic

**Category:** data_quality. **Work:** RS12-W03. **Result:** planned / not run.

**Preconditions**

- A cost decrease makes a prior lower-bound heuristic unsafe.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Change metric and rerun with validation.

**Observable pass assertions**

- Invalid bounds are recomputed or the variant is rejected; stale preprocessing cannot produce a claimed exact answer.

**Planned evidence**

- `evidence/RS12/RS12-T005/manifest.json`
- `evidence/RS12/RS12-T005/observations.json`

<a id="rs12-t006"></a>
### RS12-T006 — Negative costs are explicit unsupported input

**Category:** negative. **Work:** RS12-W01, RS12-W03. **Result:** planned / not run.

**Preconditions**

- A request injects a negative edge cost into a non-negative contract.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt preprocessing/query.

**Observable pass assertions**

- The input is rejected rather than silently used by an invalid algorithm assumption.

**Planned evidence**

- `evidence/RS12/RS12-T006/manifest.json`
- `evidence/RS12/RS12-T006/observations.json`

<a id="rs12-t007"></a>
### RS12-T007 — Zero-weight and repeated edges are handled

**Category:** boundary. **Work:** RS12-W02, RS12-W03. **Result:** planned / not run.

**Preconditions**

- A directed graph includes zero-weight edges and cycles.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run preprocessing and path reconstruction.

**Observable pass assertions**

- Termination, sequence and objective remain correct under the declared supported model.

**Planned evidence**

- `evidence/RS12/RS12-T007/manifest.json`
- `evidence/RS12/RS12-T007/observations.json`

<a id="rs12-t008"></a>
### RS12-T008 — Customisation is separated from preprocessing

**Category:** performance. **Work:** RS12-W03, RS12-W04. **Result:** planned / not run.

**Preconditions**

- A supported customisable implementation and two valid metrics exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure topology preprocessing, each metric change and query independently.

**Observable pass assertions**

- Timing labels are accurate; changing metrics cannot silently reuse old shortcut weights.

**Planned evidence**

- `evidence/RS12/RS12-T008/manifest.json`
- `evidence/RS12/RS12-T008/observations.json`

<a id="rs12-t009"></a>
### RS12-T009 — Random seeds are reproducible and preserved

**Category:** data_quality. **Work:** RS12-W01, RS12-W04. **Result:** planned / not run.

**Preconditions**

- Generated graph tests use fixed seeds.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Reproduce a failing seed and rerun after repair.

**Observable pass assertions**

- The same graph/expected result is recoverable and remains a regression fixture.

**Planned evidence**

- `evidence/RS12/RS12-T009/manifest.json`
- `evidence/RS12/RS12-T009/observations.json`

<a id="rs12-t010"></a>
### RS12-T010 — Cancellation bounds research resources

**Category:** recovery. **Work:** RS12-W02, RS12-W04. **Result:** planned / not run.

**Preconditions**

- A large synthetic experiment exceeds the research budget.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Cancel preprocessing and query work.

**Observable pass assertions**

- Workers stop under declared bounds; no production services/data are touched.

**Planned evidence**

- `evidence/RS12/RS12-T010/manifest.json`
- `evidence/RS12/RS12-T010/observations.json`

<a id="rs12-t011"></a>
### RS12-T011 — Unimplemented concepts are not fabricated

**Category:** data_quality. **Work:** RS12-W02, RS12-W05. **Result:** planned / not run.

**Preconditions**

- Only Dijkstra/A* implementations exist; CH/CCH is discussed conceptually.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Produce the comparison report.

**Observable pass assertions**

- Implemented, external, conceptual and untested variants are distinctly labelled.

**Planned evidence**

- `evidence/RS12/RS12-T011/manifest.json`
- `evidence/RS12/RS12-T011/observations.json`

<a id="rs12-t012"></a>
### RS12-T012 — Synthetic speed is not national capacity proof

**Category:** data_quality. **Work:** RS12-W04, RS12-W05. **Result:** planned / not run.

**Preconditions**

- Toy graph results are fast but no actual India graph was tested.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Review claimed conclusions.

**Observable pass assertions**

- The report cannot establish India legality, graph binding, memory or production query capacity from toy results.

**Planned evidence**

- `evidence/RS12/RS12-T012/manifest.json`
- `evidence/RS12/RS12-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
