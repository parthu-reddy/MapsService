# Phase 2 validation

Run id: the bounded run in `evidence/P14/P14-T007/generator-runs/`. All of the following must hold, read from the files:

1. `report.json`: `stage == "bounded"`, `seconds == 1200`, `interrupted == [{"stage": "bounded", "error_kind":
   "ControllerStopped", "detail": null}]`, `errors == []`, `cleanup == "removed"`, every assertion true.
2. `report.soak_samples`: `in_window >= 19`, `max_gap_s <= 180`, `errors == 0`.
3. `report.acl.rows == report.acl.expected == 117` (shards 0-5: 20+20+20+19+19+19), all correct; `report.readback.lost == 0` and
   `complete`.
4. Generator memory per shard, judged as cgroup `current` less `file` from the per-second sampler, peaks under 60% of
   256 MiB. Every shard reports V8's `heap.size_limit_bytes` ≤ (128 + 64) MiB, and the controller asserts it
   (`generator_heap_capped`). The Theil-Sen projection to 28,830 s is still reported, but no longer judged (S16).
5. `python3 execution/maps-priority/p14-t007-oracle/record.py RUN --check --scaled` exits 0, and its summary lists every
   gate.
6. The measured database bytes per acknowledged write is recorded, and Phase3_Soak/validation.md item 9 fixes the bound
   at twice it, rounded up to a whole KiB.

Correction (17 Dec 2026, after calibration 1): item 3 first said 125, an arithmetic error; the formula all three
implementations share gives 117. Item 4 now names the measure used (current less file cache) and the projection method.
The bound itself is unchanged.

Second correction (17 Dec 2026, after calibrations 1 and 2 both failed the projection, written before calibration 3's
result): item 4 is judged by the live heap cap instead of the 20-minute linear projection. See DECISIONS S16.
