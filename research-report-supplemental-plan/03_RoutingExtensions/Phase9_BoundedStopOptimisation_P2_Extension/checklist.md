# RS09 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS09-W01 — Freeze objective, directed costs and stop-count contract**
  - [ ] Acceptance: Counts/endpoints/constraints and units are unambiguous.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS09-W02 — Implement and prove small exact solver**
  - [ ] Acceptance: Brute-force reference agrees on objective and feasibility.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS09-W03 — Implement bounded labelled larger-instance heuristic**
  - [ ] Acceptance: Asymmetric costs and time/cancel budgets are respected.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS09-W04 — Integrate real matrix/path coverage and revisions**
  - [ ] Acceptance: Accepted order corresponds to legal covered same-context legs.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS09-W05 — Run size, infeasibility and load acceptance**
  - [ ] Acceptance: Claims distinguish exact, heuristic, failed and cancelled states.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS09-T001` — Small exact solver matches brute force; execute all stated variants.
- [ ] `RS09-T002` — Stop thresholds use one counting convention; execute all stated variants.
- [ ] `RS09-T003` — Asymmetric local improvement uses directed costs; execute all stated variants.
- [ ] `RS09-T004` — Unreachable and disconnected stops are infeasible; execute all stated variants.
- [ ] `RS09-T005` — Fixed start end and repeated stops are respected; execute all stated variants.
- [ ] `RS09-T006` — Heuristic is honestly labelled; execute all stated variants.
- [ ] `RS09-T007` — Time budget and cancellation release work; execute all stated variants.
- [ ] `RS09-T008` — Inside endpoints do not permit outside legs; execute all stated variants.
- [ ] `RS09-T009` — Graph and time changes cannot mix matrix cells; execute all stated variants.
- [ ] `RS09-T010` — Reordering creates a new path revision; execute all stated variants.
- [ ] `RS09-T011` — Private stops and results stay permission scoped; execute all stated variants.
- [ ] `RS09-T012` — Capacity benchmark includes matrix cost; execute all stated variants.
- [ ] `RS09-T013` — Exact solver deadline cannot certify a feasible incumbent; execute all stated variants.
- [ ] `RS09-T014` — Static matrix objective is not a time-dependent itinerary proof; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
