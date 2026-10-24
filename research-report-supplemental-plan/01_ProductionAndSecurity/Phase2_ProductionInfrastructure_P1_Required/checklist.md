# RS02 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS02-W01 — Choose production target and resource model**
  - [ ] Acceptance: ADR names supported target, capacity inputs, account and placement assumptions.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS02-W02 — Create versioned IaC modules and protected state**
  - [ ] Acceptance: Validation and plans are reproducible; concurrent writers cannot corrupt state.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS02-W03 — Implement staged promotion/deployment workflow**
  - [ ] Acceptance: Same verified digest is promoted through explicit gates and authority.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS02-W04 — Implement reconstruction and compatible rollback runbooks**
  - [ ] Acceptance: New environment and rollback preserve acknowledged user state.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS02-W05 — Exercise drift, partial apply and deployment failure cases**
  - [ ] Acceptance: Failures are visible, recoverable and non-destructive.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS02-T001` — Empty target validates without provisioning; execute all stated variants.
- [ ] `RS02-T002` — State lock prevents competing applies; execute all stated variants.
- [ ] `RS02-T003` — Wrong account and region are blocked; execute all stated variants.
- [ ] `RS02-T004` — Secrets never enter rendered plan output; execute all stated variants.
- [ ] `RS02-T005` — Digest promotion is stable across environments; execute all stated variants.
- [ ] `RS02-T006` — Unverified image and missing evidence block deploy; execute all stated variants.
- [ ] `RS02-T007` — Partial apply resumes safely; execute all stated variants.
- [ ] `RS02-T008` — Readiness gates traffic and drains in-flight work; execute all stated variants.
- [ ] `RS02-T009` — App rollback preserves post-release writes; execute all stated variants.
- [ ] `RS02-T010` — Drift and destructive replacement require review; execute all stated variants.
- [ ] `RS02-T011` — Disposable reconstruction proves repeatability; execute all stated variants.
- [ ] `RS02-T012` — Budget and missing deployment authority remain gates; execute all stated variants.
- [ ] `RS02-T013` — Late acceptance is not a start prerequisite; execute all stated variants.
- [ ] `RS02-T014` — Unactivated extension cannot become an original core prerequisite; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
