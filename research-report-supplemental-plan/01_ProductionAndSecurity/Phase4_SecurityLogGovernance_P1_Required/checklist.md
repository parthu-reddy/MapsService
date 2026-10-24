# RS04 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS04-W01 — Adopt log-class obligations and retention matrix**
  - [ ] Acceptance: Periods, placement, access, holds and reviewer evidence are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS04-W02 — Implement minimal redacted security event schema**
  - [ ] Acceptance: Useful traceability exists without raw secrets/location/metadata payload.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS04-W03 — Implement protected collection and integrity checks**
  - [ ] Acceptance: Missing/tampered events and unauthorised deletion are detectable.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS04-W04 — Implement expiry, holds, retrieval and outage controls**
  - [ ] Acceptance: Retention boundaries and bounded failure behaviour are proven.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS04-W05 — Run incident and restore evidence rehearsal**
  - [ ] Acceptance: Authorised reviewer can retrieve the required intact timeline.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS04-T001` — Retention is log-class specific; execute all stated variants.
- [ ] `RS04-T002` — Canaries are redacted before collection; execute all stated variants.
- [ ] `RS04-T003` — Unauthorised delete and export fail; execute all stated variants.
- [ ] `RS04-T004` — Tampered or missing sequence is detected; execute all stated variants.
- [ ] `RS04-T005` — Retention cutoff uses controlled clock; execute all stated variants.
- [ ] `RS04-T006` — Hold prevents expiry and release resumes it; execute all stated variants.
- [ ] `RS04-T007` — Collector outage does not lose atomic mutation audit; execute all stated variants.
- [ ] `RS04-T008` — Clock skew is visible in incident reconstruction; execute all stated variants.
- [ ] `RS04-T009` — Protected log storage obeys placement policy; execute all stated variants.
- [ ] `RS04-T010` — Queries and incident export are bounded; execute all stated variants.
- [ ] `RS04-T011` — Restore preserves holds and security fences; execute all stated variants.
- [ ] `RS04-T012` — Applicability changes reopen affected acceptance; execute all stated variants.
- [ ] `RS04-T013` — Whole log-tail truncation is detected; execute all stated variants.
- [ ] `RS04-T014` — Recomputed local hashes cannot forge accepted history; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
