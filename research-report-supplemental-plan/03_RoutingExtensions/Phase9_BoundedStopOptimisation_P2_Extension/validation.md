# RS09 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS09-W01 | Counts/endpoints/constraints and units are unambiguous | Not run |
| RS09-W02 | Brute-force reference agrees on objective and feasibility | Not run |
| RS09-W03 | Asymmetric costs and time/cancel budgets are respected | Not run |
| RS09-W04 | Accepted order corresponds to legal covered same-context legs | Not run |
| RS09-W05 | Claims distinguish exact, heuristic, failed and cancelled states | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS09-T001](#rs09-t001) — Small exact solver matches brute force | happy_path | RS09-W01, RS09-W02 |
| [RS09-T002](#rs09-t002) — Stop thresholds use one counting convention | boundary | RS09-W01, RS09-W02, RS09-W03 |
| [RS09-T003](#rs09-t003) — Asymmetric local improvement uses directed costs | data_quality | RS09-W01, RS09-W03 |
| [RS09-T004](#rs09-t004) — Unreachable and disconnected stops are infeasible | negative | RS09-W02, RS09-W04 |
| [RS09-T005](#rs09-t005) — Fixed start end and repeated stops are respected | boundary | RS09-W01, RS09-W02, RS09-W03 |
| [RS09-T006](#rs09-t006) — Heuristic is honestly labelled | data_quality | RS09-W03, RS09-W05 |
| [RS09-T007](#rs09-t007) — Time budget and cancellation release work | recovery | RS09-W03, RS09-W05 |
| [RS09-T008](#rs09-t008) — Inside endpoints do not permit outside legs | boundary | RS09-W04 |
| [RS09-T009](#rs09-t009) — Graph and time changes cannot mix matrix cells | concurrency | RS09-W04 |
| [RS09-T010](#rs09-t010) — Reordering creates a new path revision | data_quality | RS09-W04 |
| [RS09-T011](#rs09-t011) — Private stops and results stay permission scoped | security | RS09-W04, RS09-W05 |
| [RS09-T012](#rs09-t012) — Capacity benchmark includes matrix cost | performance | RS09-W02, RS09-W03, RS09-W05 |
| [RS09-T013](#rs09-t013) — Exact solver deadline cannot certify a feasible incumbent | boundary | RS09-W05 |
| [RS09-T014](#rs09-t014) — Static matrix objective is not a time-dependent itinerary proof | compatibility | RS09-W05 |

## Reproducible procedures

<a id="rs09-t001"></a>
### RS09-T001 — Small exact solver matches brute force

**Category:** happy_path. **Work:** RS09-W01, RS09-W02. **Result:** planned / not run.

**Preconditions**

- A tiny directed graph has independently enumerated valid orders.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run exact solver and brute-force reference.

**Observable pass assertions**

- Optimal objective and feasibility agree; equal-cost order geometry need not be identical.

**Planned evidence**

- `evidence/RS09/RS09-T001/manifest.json`
- `evidence/RS09/RS09-T001/observations.json`

<a id="rs09-t002"></a>
### RS09-T002 — Stop thresholds use one counting convention

**Category:** boundary. **Work:** RS09-W01, RS09-W02, RS09-W03. **Result:** planned / not run.

**Preconditions**

- Origin/destination and visit counting are frozen.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Submit counts at 10, 11, 50 and 51 under that convention.

**Observable pass assertions**

- Correct method/limit applies; count ambiguity cannot evade the resource bound.

**Planned evidence**

- `evidence/RS09/RS09-T002/manifest.json`
- `evidence/RS09/RS09-T002/observations.json`

<a id="rs09-t003"></a>
### RS09-T003 — Asymmetric local improvement uses directed costs

**Category:** data_quality. **Work:** RS09-W01, RS09-W03. **Result:** planned / not run.

**Preconditions**

- Reverse-leg costs differ sharply from forward costs.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Optimise and independently recost every proposed order.

**Observable pass assertions**

- Returned objective equals full directed cost; symmetric 2-opt delta assumptions cannot misreport improvement.

**Planned evidence**

- `evidence/RS09/RS09-T003/manifest.json`
- `evidence/RS09/RS09-T003/observations.json`

<a id="rs09-t004"></a>
### RS09-T004 — Unreachable and disconnected stops are infeasible

**Category:** negative. **Work:** RS09-W02, RS09-W04. **Result:** planned / not run.

**Preconditions**

- Matrix has unreachable cells rather than zero cost.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt exact and heuristic routes.

**Observable pass assertions**

- No invalid leg is used; infeasible status is explicit.

**Planned evidence**

- `evidence/RS09/RS09-T004/manifest.json`
- `evidence/RS09/RS09-T004/observations.json`

<a id="rs09-t005"></a>
### RS09-T005 — Fixed start end and repeated stops are respected

**Category:** boundary. **Work:** RS09-W01, RS09-W02, RS09-W03. **Result:** planned / not run.

**Preconditions**

- Fixtures include duplicate locations and fixed endpoint constraints.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run each supported endpoint mode.

**Observable pass assertions**

- The chosen convention is preserved; duplicate input identity is not silently dropped.

**Planned evidence**

- `evidence/RS09/RS09-T005/manifest.json`
- `evidence/RS09/RS09-T005/observations.json`

<a id="rs09-t006"></a>
### RS09-T006 — Heuristic is honestly labelled

**Category:** data_quality. **Work:** RS09-W03, RS09-W05. **Result:** planned / not run.

**Preconditions**

- An instance has a known optimum that the heuristic may miss.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run with limited iterations/time.

**Observable pass assertions**

- Method and non-guaranteed optimality are explicit; no exact claim is inferred from small tests.

**Planned evidence**

- `evidence/RS09/RS09-T006/manifest.json`
- `evidence/RS09/RS09-T006/observations.json`

<a id="rs09-t007"></a>
### RS09-T007 — Time budget and cancellation release work

**Category:** recovery. **Work:** RS09-W03, RS09-W05. **Result:** planned / not run.

**Preconditions**

- A maximum-sized request and deterministic cancellation barrier exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Cancel mid-matrix and mid-local-search; expire deadline.

**Observable pass assertions**

- Work stops under the adopted bound; no successful partial route is silently substituted.

**Planned evidence**

- `evidence/RS09/RS09-T007/manifest.json`
- `evidence/RS09/RS09-T007/observations.json`

<a id="rs09-t008"></a>
### RS09-T008 — Inside endpoints do not permit outside legs

**Category:** boundary. **Work:** RS09-W04. **Result:** planned / not run.

**Preconditions**

- A cheaper connecting path leaves a coverage hole/border.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Optimise through that pair.

**Observable pass assertions**

- Only proved covered/legal legs are accepted; a visual clip cannot validate the route.

**Planned evidence**

- `evidence/RS09/RS09-T008/manifest.json`
- `evidence/RS09/RS09-T008/observations.json`

<a id="rs09-t009"></a>
### RS09-T009 — Graph and time changes cannot mix matrix cells

**Category:** concurrency. **Work:** RS09-W04. **Result:** planned / not run.

**Preconditions**

- An active release/time context changes during matrix build.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Complete calculations across the switch.

**Observable pass assertions**

- One compatible context is pinned or the request fails explicitly; cells from different graph/policy contexts are not combined.

**Planned evidence**

- `evidence/RS09/RS09-T009/manifest.json`
- `evidence/RS09/RS09-T009/observations.json`

<a id="rs09-t010"></a>
### RS09-T010 — Reordering creates a new path revision

**Category:** data_quality. **Work:** RS09-W04. **Result:** planned / not run.

**Preconditions**

- A saved path has route-specific segment annotations.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Accept a newly ordered route.

**Observable pass assertions**

- Original history remains; changed-path notes require review and road facts retain independent scope.

**Planned evidence**

- `evidence/RS09/RS09-T010/manifest.json`
- `evidence/RS09/RS09-T010/observations.json`

<a id="rs09-t011"></a>
### RS09-T011 — Private stops and results stay permission scoped

**Category:** security. **Work:** RS09-W04, RS09-W05. **Result:** planned / not run.

**Preconditions**

- A uses a private area/route stop and B reuses the request/result reference.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Probe cached and job-result access as B/revoked A.

**Observable pass assertions**

- Current grants apply; no private coordinate/name/result leakage through optimisation.

**Planned evidence**

- `evidence/RS09/RS09-T011/manifest.json`
- `evidence/RS09/RS09-T011/observations.json`

<a id="rs09-t012"></a>
### RS09-T012 — Capacity benchmark includes matrix cost

**Category:** performance. **Work:** RS09-W02, RS09-W03, RS09-W05. **Result:** planned / not run.

**Preconditions**

- Representative directed 10/25/50-stop inputs exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure end-to-end matrix, solving and path validation cost.

**Observable pass assertions**

- Reported limits include dependency work and failures; unsupported sizes remain disabled rather than threatening core routing.

**Planned evidence**

- `evidence/RS09/RS09-T012/manifest.json`
- `evidence/RS09/RS09-T012/observations.json`

<a id="rs09-t013"></a>
### RS09-T013 — Exact solver deadline cannot certify a feasible incumbent

**Category:** boundary. **Work:** RS09-W05. **Result:** planned / not run.

**Preconditions**

- A tiny-instance exact search is interrupted before proving optimality after finding a feasible order.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Expire the solver deadline and inspect status/optimality/objective fields.

**Observable pass assertions**

- The result is deadline/unresolved or explicitly feasible-unproved under the chosen API; it is never labelled optimal merely because the method family is exact.

**Planned evidence**

- `evidence/RS09/RS09-T013/manifest.json`
- `evidence/RS09/RS09-T013/observations.json`

<a id="rs09-t014"></a>
### RS09-T014 — Static matrix objective is not a time-dependent itinerary proof

**Category:** compatibility. **Work:** RS09-W05. **Result:** planned / not run.

**Preconditions**

- A directed matrix is calculated at one pinned departure context; a hypothetical traversal-time rule would change later-leg costs.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Optimise under the declared static objective and inspect labels/ETA claims.

**Observable pass assertions**

- The returned order is labelled for its actual static context. It does not claim traversal-time or calibrated arrival optimality; unsupported semantics require a separate gate.

**Planned evidence**

- `evidence/RS09/RS09-T014/manifest.json`
- `evidence/RS09/RS09-T014/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
