# RS15 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS15-W01 — Define coarse-context versus detailed-layer coverage contract**
  - [ ] Acceptance: Every public layer/zoom has an explicit geographic data policy.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS15-W02 — Implement permitted detailed derivatives from buffered inputs**
  - [ ] Acceptance: Processing references cannot expand detailed public payload.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS15-W03 — Enforce policy across archive and dynamic paths**
  - [ ] Acceptance: Direct clients, filters and exports see the same admitted detail.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS15-W04 — Build independent decoded-tile boundary oracles**
  - [ ] Acceptance: Bbox overlap cannot mask outside detailed features.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS15-W05 — Run visual, precision and release acceptance**
  - [ ] Acceptance: No canonical mutation or hidden outside-detail bypass.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS15-T001` — Boundary tile contains only permitted detailed geometry; execute all stated variants.
- [ ] `RS15-T002` — Coarse world context is explicitly classified; execute all stated variants.
- [ ] `RS15-T003` — Coverage holes exclude detailed payload; execute all stated variants.
- [ ] `RS15-T004` — Islands and disconnected parts retain allowed detail; execute all stated variants.
- [ ] `RS15-T005` — Processing buffer does not leak extra roads; execute all stated variants.
- [ ] `RS15-T006` — Dynamic filter cannot bypass geographic policy; execute all stated variants.
- [ ] `RS15-T007` — Independent PMTiles client sees the same policy; execute all stated variants.
- [ ] `RS15-T008` — Clipping precision is declared at edge and corner; execute all stated variants.
- [ ] `RS15-T009` — Canonical postal and route geometry are unchanged; execute all stated variants.
- [ ] `RS15-T010` — Coverage revision cannot mix with old detailed tiles; execute all stated variants.
- [ ] `RS15-T011` — Missing approved coverage blocks production detail; execute all stated variants.
- [ ] `RS15-T012` — Dense clipping cost cannot drop required features silently; execute all stated variants.
- [ ] `RS15-T013` — Unsimplified detail path has a valid conditional branch; execute all stated variants.
- [ ] `RS15-T014` — Simplified detail path cannot skip shared-border proof; execute all stated variants.
- [ ] `RS15-T015` — Postal canonical geometry crosses the detailed display mask; execute all stated variants.
- [ ] `RS15-T016` — Geographic mask cannot authorise private overlay data; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
