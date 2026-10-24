# RS14 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS14-W01 — Define two-wheeler capabilities and reviewed profile contract**
  - [ ] Acceptance: Motorcycle and scooter meanings/options are separate and validated.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS14-W02 — Implement pinned-engine adapter and UI mode choices**
  - [ ] Acceptance: Unsupported mode fails rather than falls back.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS14-W03 — Build India legality/coverage and preference corpus**
  - [ ] Acceptance: Hard restrictions hold for both profiles.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS14-W04 — Integrate mode-specific cache, controls and saved revisions**
  - [ ] Acceptance: No cross-mode cached path or annotation contamination.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS14-W05 — Measure and activate each mode independently**
  - [ ] Acceptance: Only proved mode claims become available.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS14-T001` — Each advertised mode uses actual engine profile; execute all stated variants.
- [ ] `RS14-T002` — Unsupported mode never maps to car; execute all stated variants.
- [ ] `RS14-T003` — One-way and turn restrictions remain hard; execute all stated variants.
- [ ] `RS14-T004` — Access and road-class corpus is reviewed; execute all stated variants.
- [ ] `RS14-T005` — Ferry and coverage policy stays consistent; execute all stated variants.
- [ ] `RS14-T006` — Vehicle option boundaries are explicit; execute all stated variants.
- [ ] `RS14-T007` — Cache cannot share car and motorcycle results; execute all stated variants.
- [ ] `RS14-T008` — Mode change creates immutable new saved path; execute all stated variants.
- [ ] `RS14-T009` — Two-wheeler control scope is separate; execute all stated variants.
- [ ] `RS14-T010` — Graph upgrade revalidates mode corpus; execute all stated variants.
- [ ] `RS14-T011` — Profile performance is measured independently; execute all stated variants.
- [ ] `RS14-T012` — Feature withdrawal leaves core modes usable; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
