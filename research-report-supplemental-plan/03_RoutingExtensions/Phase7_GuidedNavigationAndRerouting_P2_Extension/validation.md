# RS07 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS07-W01 | Start/pause/stop/generation and trace retention are explicit | Not run |
| RS07-W02 | Noise, direction and ambiguous roads do not create false progress | Not run |
| RS07-W03 | No reroute storm, stale response or lost waypoint intent | Not run |
| RS07-W04 | Recalculation cannot transfer annotations or weaken authorisation | Not run |
| RS07-W05 | Independent recorded traces and actual dependencies prove the feature | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS07-T001](#rs07-t001) — Navigation starts and stops only by explicit action | security | RS07-W01 |
| [RS07-T002](#rs07-t002) — Noisy stationary fixes do not cause reroute storms | boundary | RS07-W02, RS07-W03 |
| [RS07-T003](#rs07-t003) — Parallel road and flyover remain ambiguous | data_quality | RS07-W02 |
| [RS07-T004](#rs07-t004) — Stale and impossible fixes are ignored | negative | RS07-W02 |
| [RS07-T005](#rs07-t005) — Remaining waypoint intent survives reroute | happy_path | RS07-W03, RS07-W04 |
| [RS07-T006](#rs07-t006) — Late reroute cannot replace new session | concurrency | RS07-W03 |
| [RS07-T007](#rs07-t007) — Outside coverage fix never becomes supported route | boundary | RS07-W04 |
| [RS07-T008](#rs07-t008) — Saved path annotations remain revision scoped | data_quality | RS07-W04 |
| [RS07-T009](#rs07-t009) — Permission loss clears protected navigation context | security | RS07-W01, RS07-W04 |
| [RS07-T010](#rs07-t010) — Graph/control switch is explicit | compatibility | RS07-W04 |
| [RS07-T011](#rs07-t011) — Network and engine failure have recoverable state | recovery | RS07-W03, RS07-W05 |
| [RS07-T012](#rs07-t012) — Reroute budget is measured with privacy | performance | RS07-W01, RS07-W05 |
| [RS07-T013](#rs07-t013) — Denied initial navigation permission does not start watches | negative | RS07-W05 |
| [RS07-T014](#rs07-t014) — Pause background freeze and resume cannot duplicate navigation workers | recovery | RS07-W05 |
| [RS07-T015](#rs07-t015) — Identity switch cannot inherit private navigation context | security | RS07-W05 |

## Reproducible procedures

<a id="rs07-t001"></a>
### RS07-T001 — Navigation starts and stops only by explicit action

**Category:** security. **Work:** RS07-W01. **Result:** planned / not run.

**Preconditions**

- Browser has no active navigation session.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Load map, start navigation, then stop.

**Observable pass assertions**

- No default tracking occurs; stop cancels watches/requests and prevents later fixes from restarting work.

**Planned evidence**

- `evidence/RS07/RS07-T001/manifest.json`
- `evidence/RS07/RS07-T001/observations.json`

<a id="rs07-t002"></a>
### RS07-T002 — Noisy stationary fixes do not cause reroute storms

**Category:** boundary. **Work:** RS07-W02, RS07-W03. **Result:** planned / not run.

**Preconditions**

- A deterministic trace jitters near a route under poor accuracy.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Replay the trace with a fixed clock.

**Observable pass assertions**

- Hysteresis/cooldown prevents repeated reroutes; uncertain progress is labelled.

**Planned evidence**

- `evidence/RS07/RS07-T002/manifest.json`
- `evidence/RS07/RS07-T002/observations.json`

<a id="rs07-t003"></a>
### RS07-T003 — Parallel road and flyover remain ambiguous

**Category:** data_quality. **Work:** RS07-W02. **Result:** planned / not run.

**Preconditions**

- Trace fixtures cover grade-separated and parallel corridors.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Replay plausible ambiguous fixes.

**Observable pass assertions**

- The matcher reports confidence/ambiguity rather than inventing exact road progress.

**Planned evidence**

- `evidence/RS07/RS07-T003/manifest.json`
- `evidence/RS07/RS07-T003/observations.json`

<a id="rs07-t004"></a>
### RS07-T004 — Stale and impossible fixes are ignored

**Category:** negative. **Work:** RS07-W02. **Result:** planned / not run.

**Preconditions**

- Fixtures include reversed timestamps and impossible jumps.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Feed each variant to the controller.

**Observable pass assertions**

- Invalid fixes do not advance progress or trigger a route mutation.

**Planned evidence**

- `evidence/RS07/RS07-T004/manifest.json`
- `evidence/RS07/RS07-T004/observations.json`

<a id="rs07-t005"></a>
### RS07-T005 — Remaining waypoint intent survives reroute

**Category:** happy_path. **Work:** RS07-W03, RS07-W04. **Result:** planned / not run.

**Preconditions**

- A route contains ordered unvisited stops.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Go confidently off route after the first stop.

**Observable pass assertions**

- New route preserves remaining order/profile/constraints; completed stops are not silently repeated.

**Planned evidence**

- `evidence/RS07/RS07-T005/manifest.json`
- `evidence/RS07/RS07-T005/observations.json`

<a id="rs07-t006"></a>
### RS07-T006 — Late reroute cannot replace new session

**Category:** concurrency. **Work:** RS07-W03. **Result:** planned / not run.

**Preconditions**

- Old/new sessions issue overlapping route requests.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Deliver old response last after stop/restart or destination change.

**Observable pass assertions**

- Generation checking rejects it; current path and UI remain unchanged.

**Planned evidence**

- `evidence/RS07/RS07-T006/manifest.json`
- `evidence/RS07/RS07-T006/observations.json`

<a id="rs07-t007"></a>
### RS07-T007 — Outside coverage fix never becomes supported route

**Category:** boundary. **Work:** RS07-W04. **Result:** planned / not run.

**Preconditions**

- An off-route trace crosses a coverage hole/border.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt reroute.

**Observable pass assertions**

- Current input/snapping/full-path checks apply; no outside result is presented as supported.

**Planned evidence**

- `evidence/RS07/RS07-T007/manifest.json`
- `evidence/RS07/RS07-T007/observations.json`

<a id="rs07-t008"></a>
### RS07-T008 — Saved path annotations remain revision scoped

**Category:** data_quality. **Work:** RS07-W04. **Result:** planned / not run.

**Preconditions**

- Saved path has segment/point notes.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Reroute to a materially different path.

**Observable pass assertions**

- Original path history persists and incompatible path-specific notes require review; road facts retain their independent scope.

**Planned evidence**

- `evidence/RS07/RS07-T008/manifest.json`
- `evidence/RS07/RS07-T008/observations.json`

<a id="rs07-t009"></a>
### RS07-T009 — Permission loss clears protected navigation context

**Category:** security. **Work:** RS07-W01, RS07-W04. **Result:** planned / not run.

**Preconditions**

- Session includes private route/metadata and a granted user.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Revoke location permission and separately revoke resource access.

**Observable pass assertions**

- Watches stop or session pauses as appropriate; protected data cannot reappear through delayed responses.

**Planned evidence**

- `evidence/RS07/RS07-T009/manifest.json`
- `evidence/RS07/RS07-T009/observations.json`

<a id="rs07-t010"></a>
### RS07-T010 — Graph/control switch is explicit

**Category:** compatibility. **Work:** RS07-W04. **Result:** planned / not run.

**Preconditions**

- A pinned graph pool and new control/release exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Switch release during navigation and force reroute.

**Observable pass assertions**

- The documented pin/recalculate policy is followed without mixing IDs or ignoring required current controls.

**Planned evidence**

- `evidence/RS07/RS07-T010/manifest.json`
- `evidence/RS07/RS07-T010/observations.json`

<a id="rs07-t011"></a>
### RS07-T011 — Network and engine failure have recoverable state

**Category:** recovery. **Work:** RS07-W03, RS07-W05. **Result:** planned / not run.

**Preconditions**

- A valid session loses network or routing service.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Continue fixes and restore service.

**Observable pass assertions**

- No false successful reroute or unbounded queue; current guidance limitations are visible and recovery is deliberate.

**Planned evidence**

- `evidence/RS07/RS07-T011/manifest.json`
- `evidence/RS07/RS07-T011/observations.json`

<a id="rs07-t012"></a>
### RS07-T012 — Reroute budget is measured with privacy

**Category:** performance. **Work:** RS07-W01, RS07-W05. **Result:** planned / not run.

**Preconditions**

- Adopted foreground workload and reviewed replay traces exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure cold/warm reroute latency and inspect telemetry/storage.

**Observable pass assertions**

- Raw results include failures and declared context; no default durable raw trace and no unsupported live-traffic claim.

**Planned evidence**

- `evidence/RS07/RS07-T012/manifest.json`
- `evidence/RS07/RS07-T012/observations.json`

<a id="rs07-t013"></a>
### RS07-T013 — Denied initial navigation permission does not start watches

**Category:** negative. **Work:** RS07-W05. **Result:** planned / not run.

**Preconditions**

- A visitor has not granted location permission and has no active navigation session.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Start navigation and deny, dismiss or time out the permission request.

**Observable pass assertions**

- No navigation tracking or reroute loop begins; the ordinary map/manual route UI remains usable and the user can deliberately retry.

**Planned evidence**

- `evidence/RS07/RS07-T013/manifest.json`
- `evidence/RS07/RS07-T013/observations.json`

<a id="rs07-t014"></a>
### RS07-T014 — Pause background freeze and resume cannot duplicate navigation workers

**Category:** recovery. **Work:** RS07-W05. **Result:** planned / not run.

**Preconditions**

- A navigation session has an active location watch and pending reroute request.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Pause, freeze/background the page and resume using a supported browser lifecycle fixture.
2. Deliver delayed fixes/responses from before pause.

**Observable pass assertions**

- The documented foreground policy is followed with at most the intended watch/controller generation; old callbacks cannot restart a stopped session or create a reroute storm.

**Planned evidence**

- `evidence/RS07/RS07-T014/manifest.json`
- `evidence/RS07/RS07-T014/observations.json`

<a id="rs07-t015"></a>
### RS07-T015 — Identity switch cannot inherit private navigation context

**Category:** security. **Work:** RS07-W05. **Result:** planned / not run.

**Preconditions**

- Editor A navigates a private saved path and B signs in on the same browser after A logs out.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Deliver A late callbacks and then start B navigation.

**Observable pass assertions**

- A private path/draft/metadata is not inherited; current identity/grants and session generation govern all new work.

**Planned evidence**

- `evidence/RS07/RS07-T015/manifest.json`
- `evidence/RS07/RS07-T015/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
