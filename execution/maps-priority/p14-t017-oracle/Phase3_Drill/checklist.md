# Phase 3 checklist

- [x] Phase 2 passed its validation; validation.md unchanged since (its SHA-256 is in the report).
- [x] Runs of record, `--seconds 1500`: 20261218T163717Z failed gate 5 (K13). After the short-route deadline was deployed
      (pins of publish run 50420299278, deploy receipt 20261219T005425Z), 20261219T005603Z passed all nine gates.
- [x] `record.py 20261219T005603Z`: verdict `passed`; evidence/P14/P14-T017/{cache-stampede-drill.json, manifest.json}.
      The controller logs the drill stage as `offered_work_failed` because it counts every refused request; refusals are what the
      drill causes, and gates 2, 3 and 5 judge them.
- [x] Observed for the 120 s around each cache loss: 3.5-4.4% of dynamic and 5.4-7.1% of tile requests got no 200, at most
      0.11% of all requests had no explained answer, and the tile p95 reached 259 ms. The steady windows had no refusal and met every target.
- [ ] Ledger, STATE, OG28 checklist and PROGRESS updated by the recording session: P14-T017 passed.
