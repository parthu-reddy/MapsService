# RS10 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS10-W01 — Define feed/snapshot/checkpoint contract**
  - [ ] Acceptance: Base snapshot and upstream sequence identity are compatible and auditable.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS10-W02 — Implement verified ordered diff acquisition**
  - [ ] Acceptance: Gaps/reordering/corruption are detected before apply.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS10-W03 — Implement inactive idempotent change application**
  - [ ] Acceptance: Crash recovery and reference/deletion semantics preserve correctness.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS10-W04 — Integrate complete dependent candidate rebuilds**
  - [ ] Acceptance: Graph/map/search/bindings use compatible input state before activation.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS10-W05 — Prove catch-up, full-resnapshot fallback and capacity**
  - [ ] Acceptance: Chain loss cannot damage active serving data.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS10-T001` — Compatible snapshot begins at exact sequence; execute all stated variants.
- [ ] `RS10-T002` — Incompatible regional or planet feed is rejected; execute all stated variants.
- [ ] `RS10-T003` — Gap and out-of-order diffs block apply; execute all stated variants.
- [ ] `RS10-T004` — Duplicate diff cannot duplicate features; execute all stated variants.
- [ ] `RS10-T005` — Checksum mismatch preserves source state; execute all stated variants.
- [ ] `RS10-T006` — Crash between apply and checkpoint resumes once; execute all stated variants.
- [ ] `RS10-T007` — Deleted moved and retagged features propagate; execute all stated variants.
- [ ] `RS10-T008` — Boundary relation references remain complete; execute all stated variants.
- [ ] `RS10-T009` — Failed candidate never activates partial freshness; execute all stated variants.
- [ ] `RS10-T010` — Feed rewind or unavailable history forces safe resnapshot; execute all stated variants.
- [ ] `RS10-T011` — Backlog disk and runtime are bounded; execute all stated variants.
- [ ] `RS10-T012` — Source rollback preserves user records; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
