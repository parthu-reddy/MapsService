# RS01 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS01-W01 — Define data-class placement matrix and approval record**
  - [ ] Acceptance: Every storage/processing/cache/backup class has an explicit owner and allowed locations.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS01-W02 — Implement configuration validation and IaC placement guards**
  - [ ] Acceptance: A disallowed region or detailed-data CDN policy fails before apply.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS01-W03 — Inventory effective service settings and copy destinations**
  - [ ] Acceptance: Observed origins, replicas, logging and recovery targets match the approved matrix.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS01-W04 — Enforce failover/export and exception-expiry rules**
  - [ ] Acceptance: Recovery and temporary exceptions cannot silently expand approved placement.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS01-W05 — Run placement and global-access acceptance with evidence**
  - [ ] Acceptance: Positive worldwide access and negative disallowed-copy cases both pass.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS01-T001` — Every data class has a placement owner; execute all stated variants.
- [ ] `RS01-T002` — Global shell excludes detailed payload; execute all stated variants.
- [ ] `RS01-T003` — Region mismatch fails before provisioning; execute all stated variants.
- [ ] `RS01-T004` — Observed replica drift is detected; execute all stated variants.
- [ ] `RS01-T005` — Builder scratch stays in allowed locations; execute all stated variants.
- [ ] `RS01-T006` — Failover target remains within policy; execute all stated variants.
- [ ] `RS01-T007` — Exceptions expire at exact boundary; execute all stated variants.
- [ ] `RS01-T008` — Keys and telemetry are independently assessed; execute all stated variants.
- [ ] `RS01-T009` — Provider policy outage is not a false pass; execute all stated variants.
- [ ] `RS01-T010` — Private fetches never use shell fallback; execute all stated variants.
- [ ] `RS01-T011` — Restore reconciles placement with security fence; execute all stated variants.
- [ ] `RS01-T012` — Evidence distinguishes policy from legal clearance; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
