# OG28 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Rated-load/step-stress/recovery/eight-hour soak, agreed actual device/network benchmarks, final tuned release capacity and regional cost/operator budgets are not started; tiny synthetic timings do not establish them.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress for scoped acceptance review. Benchmark-contract, tile/range accounting and open-arrival generator validation procedures pass in their declared diagnostic scopes. Representative rated load, tuning, soak and capacity/operator work remain open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons for the independent diagnostic batch; full work-package prerequisites remain open.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Rated-load/step-stress/recovery/eight-hour soak, agreed actual device/network benchmarks, final tuned release capacity and regional cost/operator budgets are not started; tiny synthetic timings do not establish them.

## Work packages

- [ ] **P14-W01 — Freeze benchmark environment, request corpus, mixture and data/version metadata**
  - [ ] Acceptance: Results reproducible; server and network-inclusive latencies separate.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P14-W02 — Run warm/cold/hotspot tests and query-plan/memory profiling**
  - [ ] Acceptance: Serving database/engine pool limits visible; no unbounded connection growth.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P14-W03 — Run rated-load, step-stress, recovery and eight-hour soak**
  - [ ] Acceptance: Error/latency budgets pass; backpressure/429 recover cleanly; memory/disk do not drift; final accepted runs match the post-tuning code/config/data/workload context.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P14-W04 — Tune indexes, tile generalisation, caches and bounded batch metadata fetch**
  - [ ] Acceptance: Same GEO/AUTHZ/META/ROUTE results before and after optimisation.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P14-W05 — Measure real browser viewport/panning/editing across agreed devices/networks**
  - [ ] Acceptance: Frame time, long tasks, memory and usable-view targets recorded; revalidate affected client measurements after final renderer/style/data/config changes.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P14-W06 — Establish capacity envelope, autoscale/rate limits and measured regional cost model**
  - [ ] Acceptance: Published load rating justified; no fixed all-India RAM/cost assertion without build sizes; server and client proof names the final release and rejects stale affected evidence.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P14-T001` — Benchmark contract retains original and adopted targets; execute all variants.
- [x] `P14-T002` — Logical tiles HTTP requests and range reads counted separately; execute all variants.
- [x] `P14-T003` — Cold warm and hotspot workloads retain correctness; execute all variants.
- [ ] `P14-T004` — Original five-hundred-rps mixed smoke; execute all variants. **Failed on staging** (no_dropped_iterations, source_zero_5xx) — [receipt](../../../evidence/P14/P14-T004/manifest.json).
- [x] `P14-T005` — Thirty-minute rated mixed load; execute all variants. **Passed on staging** — [receipt](../../../evidence/P14/P14-T005/manifest.json).
- [ ] `P14-T006` — Step stress saturation backpressure and recovery; execute all variants. **Failed on staging** (baseline_within_adopted_targets, latency_recovered_within_budget, sessions_within_budget_and_quota) — [receipt](../../../evidence/P14/P14-T006/manifest.json).
- [ ] `P14-T007` — Eight-hour soak detects growth and recurring failures; execute all variants. **Failed on staging** (no_dropped_iterations, no_recurring_failure, no_unexplained_growth) — [receipt](../../../evidence/P14/P14-T007/manifest.json).
- [x] `P14-T008` — Avoid coordinated omission and hidden dropped iterations; execute all variants.
- [x] `P14-T009` — Mixed public and private actors test cache isolation under load; execute all variants.
- [x] `P14-T010` — Database pool locks and expensive geometry remain bounded; execute all variants.
- [x] `P14-T011` — Optimisation preserves independent geographic assertions; execute all variants.
- [x] `P14-T012` — Dense tiles and overzoom have measured payload behaviour; execute all variants.
- [x] `P14-T013` — Long route with heavy metadata avoids per-edge fan-out; execute all variants.
- [x] `P14-T014` — Browser usable viewport under agreed network CPU profile; execute all variants.
Physical-only `P14-T015` is outside active acceptance by the 27 October user instruction. It is retained in the immutable original catalogue, with separate final device instructions. No passing result is claimed.
- [x] `P14-T016` — Browser session does not leak layers listeners or GPU memory; execute all variants.
- [x] `P14-T017` — Cache failure and stampede do not overwhelm database; execute all variants. **Passed on staging** — [receipt](../../../evidence/P14/P14-T017/manifest.json).
- [ ] `P14-T018` — Builders and ingestion cannot consume serving capacity invisibly; execute all variants. **Failed on staging** (g2_candidate_built_within_caps, g3_serving_interference_bounded_during_candidate, g4_exhaustion_contained) — [receipt](../../../evidence/P14/P14-T018/manifest.json).
- [x] `P14-T019` — Per-endpoint heavy quotas cannot be bypassed; execute all variants. **Passed 26 November 2026** on the owned two-edge Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P14/scenarios/P14-T019/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [ ] `P14-T020` — Scaling loss and autoscale oscillation preserve invariants; execute all variants. **Open again (21 Dec 2026):** the pass of 20 Dec was withdrawn when the replica policy was removed; the oscillation variant is not applicable while the engine runs one replica ([decision](../../../execution/maps-priority/p14-t020-oracle/DECISIONS.md)).
- [x] `P14-T021` — Measured capacity and cost envelope is explicit; execute all variants. **Passed** (conditional on the egress cap) — [receipt](../../../evidence/P14/P14-T021/manifest.json).
- [x] `P14-T022` — Performance report preserves failures and reproducible inputs; execute all variants.
- [x] `P14-T023` — Post-tuning load result cannot reuse old binary/config proof; execute all variants. **Passed on staging**, B capacity gate blocked — [receipt](../../../evidence/P14/P14-T023/manifest.json).
- [x] `P14-T024` — Client and server proof both match the final release; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

## Bounded continuation checkpoint — 31 October 2026

- [x] Review P14-T022 original criteria, exact dependencies and existing load/proof coverage; preserve the missing checks and reuse plan in `../../../evidence/acceptance/benchmark-readiness/20261031T051852.970531Z/review.json`. Review only; P14-T022 above stays unchecked.


## Delegated production workload — 1 November 2026

- [x] Workload/interference choice supplied by user delegation and recorded in `config/operator/production-workload.v1.json`; target adoption remains distinct from actual capacity.
- [x] Existing coverage reviewed; distinct policy/boundary tests added, with original mixture, absolute limits, smoke/30minute/8hour gates retained.
- [ ] Actual admitted-data/current-Java/target-environment load, build isolation, stress/soak and final capacity acceptance remain unfinished.


## 3 November2026 — current independent procedure checkpoint

- [x] Original criteria/dependencies and prior receipts reviewed for P14-T018, P14-T021, P14-T023; complete provided/agent/user-only/unavailable distinctions retained at `evidence/acceptance/independent-nine/20261103T025055.538024Z/reviews/`.
- [ ] Complete the unchanged original acceptance for P14-T018, P14-T021, P14-T023; current prerequisites/deferrals remain in `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`. No pass or whole-unit completion inferred.


## Independent route-save/admission slice — 3 November 2026

- [x] Maps current-principal heavy-operation admission implemented and independently verified; scope and first failures: `evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`.
- [ ] Complete actual Java-derived/native product acceptance and every remaining original criterion. Component passes above do not change original checkboxes or whole-unit status.
