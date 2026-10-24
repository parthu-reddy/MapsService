# RS13 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS13-W01 — Admit official algorithm/specification and rights**
  - [ ] Acceptance: Revision, permitted use and independent official vectors are captured.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS13-W02 — Implement typed local encoder/decoder**
  - [ ] Acceptance: Invalid identifiers and unsupported extent fail explicitly.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS13-W03 — Integrate search/UI without postal confusion**
  - [ ] Acceptance: Six-digit PIN and digital-address dispatch remain distinct.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS13-W04 — Enforce coverage, precision and location privacy**
  - [ ] Acceptance: Cell interpretation is honest and protected location semantics apply.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS13-W05 — Run official vectors and negative/edge acceptance**
  - [ ] Acceptance: Activation has actual codec evidence and rollback path.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS13-T001` — Official encode and decode vectors pass; execute all stated variants.
- [ ] `RS13-T002` — Six-digit PIN never enters DIGIPIN codec; execute all stated variants.
- [ ] `RS13-T003` — Invalid alphabet length and format are rejected; execute all stated variants.
- [ ] `RS13-T004` — Coordinate extent and nonfinite values fail; execute all stated variants.
- [ ] `RS13-T005` — Cell boundary convention is stable; execute all stated variants.
- [ ] `RS13-T006` — Decoded cell is not authoritative address; execute all stated variants.
- [ ] `RS13-T007` — Local codec works without public runtime service; execute all stated variants.
- [ ] `RS13-T008` — Location-bearing codes are redacted; execute all stated variants.
- [ ] `RS13-T009` — No automatic location capture occurs; execute all stated variants.
- [ ] `RS13-T010` — Algorithm revision change is explicit; execute all stated variants.
- [ ] `RS13-T011` — Missing licence or official vectors blocks activation; execute all stated variants.
- [ ] `RS13-T012` — Disable digital feature without affecting core; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
