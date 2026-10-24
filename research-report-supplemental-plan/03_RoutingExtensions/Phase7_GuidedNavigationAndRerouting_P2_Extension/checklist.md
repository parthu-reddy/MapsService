# RS07 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS07-W01 — Define foreground navigation state and privacy contract**
  - [ ] Acceptance: Start/pause/stop/generation and trace retention are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS07-W02 — Implement fix-quality and path-progress matcher**
  - [ ] Acceptance: Noise, direction and ambiguous roads do not create false progress.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS07-W03 — Implement hysteresis and bounded reroute controller**
  - [ ] Acceptance: No reroute storm, stale response or lost waypoint intent.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS07-W04 — Integrate immutable paths, controls and coverage**
  - [ ] Acceptance: Recalculation cannot transfer annotations or weaken authorisation.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS07-W05 — Execute replay, browser and latency acceptance**
  - [ ] Acceptance: Independent recorded traces and actual dependencies prove the feature.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS07-T001` — Navigation starts and stops only by explicit action; execute all stated variants.
- [ ] `RS07-T002` — Noisy stationary fixes do not cause reroute storms; execute all stated variants.
- [ ] `RS07-T003` — Parallel road and flyover remain ambiguous; execute all stated variants.
- [ ] `RS07-T004` — Stale and impossible fixes are ignored; execute all stated variants.
- [ ] `RS07-T005` — Remaining waypoint intent survives reroute; execute all stated variants.
- [ ] `RS07-T006` — Late reroute cannot replace new session; execute all stated variants.
- [ ] `RS07-T007` — Outside coverage fix never becomes supported route; execute all stated variants.
- [ ] `RS07-T008` — Saved path annotations remain revision scoped; execute all stated variants.
- [ ] `RS07-T009` — Permission loss clears protected navigation context; execute all stated variants.
- [ ] `RS07-T010` — Graph/control switch is explicit; execute all stated variants.
- [ ] `RS07-T011` — Network and engine failure have recoverable state; execute all stated variants.
- [ ] `RS07-T012` — Reroute budget is measured with privacy; execute all stated variants.
- [ ] `RS07-T013` — Denied initial navigation permission does not start watches; execute all stated variants.
- [ ] `RS07-T014` — Pause background freeze and resume cannot duplicate navigation workers; execute all stated variants.
- [ ] `RS07-T015` — Identity switch cannot inherit private navigation context; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
