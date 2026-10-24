# RS11 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS11-W01 — Freeze comparable corpus, hardware and capability matrix**
  - [ ] Acceptance: Differences and admissible comparisons are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS11-W02 — Build pinned candidate engine adapters and graphs**
  - [ ] Acceptance: All candidates identify exact source/profile/version inputs.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS11-W03 — Run independent correctness and feature gates**
  - [ ] Acceptance: Unsupported/illegal behaviour cannot win on speed.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS11-W04 — Measure build/query/update/cost envelope**
  - [ ] Acceptance: Raw comparable results include failures and resource use.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS11-W05 — Produce engine ADR and migration consequences**
  - [ ] Acceptance: Recommendation is evidence-based and cannot automatically replace production.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS11-T001` — Candidates use one dated source lineage; execute all stated variants.
- [ ] `RS11-T002` — Illegal fast route fails before timing rank; execute all stated variants.
- [ ] `RS11-T003` — Different objectives are not mislabelled equivalence; execute all stated variants.
- [ ] `RS11-T004` — Unsupported modes remain unsupported cells; execute all stated variants.
- [ ] `RS11-T005` — Exact edge and metadata association are evaluated; execute all stated variants.
- [ ] `RS11-T006` — Cold and warm timings are separated; execute all stated variants.
- [ ] `RS11-T007` — Hardware and concurrency accounting are comparable; execute all stated variants.
- [ ] `RS11-T008` — Build and update resource costs are retained; execute all stated variants.
- [ ] `RS11-T009` — Missing engine prerequisite is blocked; execute all stated variants.
- [ ] `RS11-T010` — Fault and cancellation behaviour is compared; execute all stated variants.
- [ ] `RS11-T011` — Rebinding and migration costs affect decision; execute all stated variants.
- [ ] `RS11-T012` — Benchmark cannot switch active production; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
