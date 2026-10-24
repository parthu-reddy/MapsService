# RS12 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS12-W01 — Define equivalent graph/objective fixtures and oracles**
  - [ ] Acceptance: Expected legality/cost is independent of the algorithm under test.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS12-W02 — Implement selected reference baselines behind one harness**
  - [ ] Acceptance: Supported variants identify exact implementation and limitations.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS12-W03 — Validate preprocessing and metric-update semantics**
  - [ ] Acceptance: No stale inadmissible heuristic or customised metric is reused.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS12-W04 — Measure preprocessing, query and memory separately**
  - [ ] Acceptance: Results are reproducible with seeds and raw distributions.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS12-W05 — Publish bounded research conclusion**
  - [ ] Acceptance: No toy benchmark becomes an India production claim.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS12-T001` — Reference answers match independent enumeration; execute all stated variants.
- [ ] `RS12-T002` — Equal cost does not require identical geometry; execute all stated variants.
- [ ] `RS12-T003` — Unreachable nodes return no path; execute all stated variants.
- [ ] `RS12-T004` — Direction and turn-state restrictions are retained; execute all stated variants.
- [ ] `RS12-T005` — Changed costs invalidate inadmissible heuristic; execute all stated variants.
- [ ] `RS12-T006` — Negative costs are explicit unsupported input; execute all stated variants.
- [ ] `RS12-T007` — Zero-weight and repeated edges are handled; execute all stated variants.
- [ ] `RS12-T008` — Customisation is separated from preprocessing; execute all stated variants.
- [ ] `RS12-T009` — Random seeds are reproducible and preserved; execute all stated variants.
- [ ] `RS12-T010` — Cancellation bounds research resources; execute all stated variants.
- [ ] `RS12-T011` — Unimplemented concepts are not fabricated; execute all stated variants.
- [ ] `RS12-T012` — Synthetic speed is not national capacity proof; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
