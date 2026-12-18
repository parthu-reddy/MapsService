# Phase 2 checklist

- [x] Preflight (18 Dec 00:20 UTC: P14-T007 recorded, 0 P14 containers, stack status/verify ok, 19 GB memory, 37 GB disk free): the P14-T007 session says the VM is clear; no `maps.p14-oracle` containers; the stack is healthy; disk
  and memory headroom recorded.
- [ ] Bounded run (`--seconds 264`) finished; run id recorded here. Run 1: 20261218T002145Z. Controller: every_endpoint_answered and per_endpoint_statistics false. Recorder --check --scaled: 6 gates failing. Tooling fixes were sent to the prep session: pseudo-endpoints from unsent signed offers; 200 + body timeout counted as incorrect 2xx; area_get contract under uncertain writes (fixed in ec23751cf, DECISIONS T13–T17). My other two readings were wrong: the baseline latency was not empty, only unprinted, and three endpoints missed their targets at 1x (a real finding); and the in-flight cap did not limit 2.5x, since the services saturated at 1.5x (98.8% host busy).
- [ ] validation.md items 1–5 hold (read programmatically from the run's files).
- [ ] Measurements recorded: 2.5x dispatch lag and `unsent_generator_late`, host busy per step, guard minimums,
  evidence size and fetch time.
- [ ] Any tooling fix is committed and its affected tests are rerun before the next bounded run (at most three).
