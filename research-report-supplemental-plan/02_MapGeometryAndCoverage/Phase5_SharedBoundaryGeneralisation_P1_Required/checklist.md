# RS05 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS05-W01 — Define valid coverage groups and derivative invariants**
  - [ ] Acceptance: Canonical/display separation and invalid-group fallback are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS05-W02 — Prove pinned shared-arc simplification on fixtures**
  - [ ] Acceptance: Adjacent output features reuse consistent common boundaries.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS05-W03 — Build versioned multi-zoom derivatives and MVT integration**
  - [ ] Acceptance: IDs, tolerance/CRS and tile quantisation remain compatible.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS05-W04 — Add geometric and visual seam oracles**
  - [ ] Acceptance: Common borders, holes and tile boundaries have independent expected results.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS05-W05 — Benchmark and rehearse fallback/rollback**
  - [ ] Acceptance: No silent canonical mutation or quality regression is accepted for speed.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS05-T001` — Zigzag shared border remains one common arc; execute all stated variants.
- [ ] `RS05-T002` — Canonical adjacency never reads display geometry; execute all stated variants.
- [ ] `RS05-T003` — Invalid coverage does not get silently repaired; execute all stated variants.
- [ ] `RS05-T004` — Holes and multipart identities survive; execute all stated variants.
- [ ] `RS05-T005` — Tolerance uses declared metric units; execute all stated variants.
- [ ] `RS05-T006` — Exterior coverage boundary follows policy; execute all stated variants.
- [ ] `RS05-T007` — Tile edge and corner quantisation is consistent; execute all stated variants.
- [ ] `RS05-T008` — Rendered seam review spans zoom and DPR; execute all stated variants.
- [ ] `RS05-T009` — Builder interruption cannot switch partial LOD; execute all stated variants.
- [ ] `RS05-T010` — Missing GEOS capability triggers explicit alternative; execute all stated variants.
- [ ] `RS05-T011` — Dense coverage build meets quality and capacity budgets; execute all stated variants.
- [ ] `RS05-T012` — Rollback restores a coherent display set; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
