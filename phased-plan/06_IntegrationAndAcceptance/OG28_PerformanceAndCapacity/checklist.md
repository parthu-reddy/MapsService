# OG28 — Implementation checklist

**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.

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

- [ ] `P14-T001` — Benchmark contract retains original and adopted targets; execute all variants.
- [ ] `P14-T002` — Logical tiles HTTP requests and range reads counted separately; execute all variants.
- [ ] `P14-T003` — Cold warm and hotspot workloads retain correctness; execute all variants.
- [ ] `P14-T004` — Original five-hundred-rps mixed smoke; execute all variants.
- [ ] `P14-T005` — Thirty-minute rated mixed load; execute all variants.
- [ ] `P14-T006` — Step stress saturation backpressure and recovery; execute all variants.
- [ ] `P14-T007` — Eight-hour soak detects growth and recurring failures; execute all variants.
- [ ] `P14-T008` — Avoid coordinated omission and hidden dropped iterations; execute all variants.
- [ ] `P14-T009` — Mixed public and private actors test cache isolation under load; execute all variants.
- [ ] `P14-T010` — Database pool locks and expensive geometry remain bounded; execute all variants.
- [ ] `P14-T011` — Optimisation preserves independent geographic assertions; execute all variants.
- [ ] `P14-T012` — Dense tiles and overzoom have measured payload behaviour; execute all variants.
- [ ] `P14-T013` — Long route with heavy metadata avoids per-edge fan-out; execute all variants.
- [ ] `P14-T014` — Browser usable viewport under agreed network CPU profile; execute all variants.
- [ ] `P14-T015` — Real mobile frame memory and thermal profile; execute all variants.
- [ ] `P14-T016` — Browser session does not leak layers listeners or GPU memory; execute all variants.
- [ ] `P14-T017` — Cache failure and stampede do not overwhelm database; execute all variants.
- [ ] `P14-T018` — Builders and ingestion cannot consume serving capacity invisibly; execute all variants.
- [ ] `P14-T019` — Per-endpoint heavy quotas cannot be bypassed; execute all variants.
- [ ] `P14-T020` — Scaling loss and autoscale oscillation preserve invariants; execute all variants.
- [ ] `P14-T021` — Measured capacity and cost envelope is explicit; execute all variants.
- [ ] `P14-T022` — Performance report preserves failures and reproducible inputs; execute all variants.
- [ ] `P14-T023` — Post-tuning load result cannot reuse old binary/config proof; execute all variants.
- [ ] `P14-T024` — Client and server proof both match the final release; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
