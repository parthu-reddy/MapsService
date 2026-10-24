# RS06 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS06-W01 — Define circle model, units and derivation contract**
  - [ ] Acceptance: Centre/radius identity is distinct from approximating polygon vertices.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS06-W02 — Implement geodesic validation and whole-circle coverage**
  - [ ] Acceptance: Boundaries and configured radius/error limits cannot be bypassed between samples.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS06-W03 — Implement editor forms/handles and revisions**
  - [ ] Acceptance: Mouse/touch/keyboard edits round-trip semantic shape under existing ACLs.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS06-W04 — Implement labelled GeoJSON interchange**
  - [ ] Acceptance: Derivative geometry and optional semantic envelope are explicit and validated.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS06-W05 — Run circle correctness, accessibility and lifecycle suite**
  - [ ] Acceptance: No false precision, ownership bypass or silent conversion.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS06-T001` — Circle saves semantic centre and radius; execute all stated variants.
- [ ] `RS06-T002` — Radius rejects invalid numeric values; execute all stated variants.
- [ ] `RS06-T003` — Configured radius boundary is exact; execute all stated variants.
- [ ] `RS06-T004` — Outside arc between samples is rejected; execute all stated variants.
- [ ] `RS06-T005` — Hole and multipart coverage are tested; execute all stated variants.
- [ ] `RS06-T006` — High-latitude and larger-radius error is bounded; execute all stated variants.
- [ ] `RS06-T007` — Stale radius edit cannot overwrite new centre; execute all stated variants.
- [ ] `RS06-T008` — Private circle follows every area ACL path; execute all stated variants.
- [ ] `RS06-T009` — Polygon conversion is explicit; execute all stated variants.
- [ ] `RS06-T010` — GeoJSON round trip is honest; execute all stated variants.
- [ ] `RS06-T011` — Keyboard and touch support radius entry; execute all stated variants.
- [ ] `RS06-T012` — Complexity and cancellation preserve existing state; execute all stated variants.
- [ ] `RS06-T013` — Valid-looking circle semantics disagree with supplied polygon; execute all stated variants.
- [ ] `RS06-T014` — Unproved circle coverage-error bound remains blocked; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
