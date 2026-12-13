# Phase 1 checklist

- [x] Generator staging mode + 2 tests (`tests/performance/mixed-public-load.test.mjs`, 7 pass); planted: host-name
      check skipped, tile release ignored — both red.
- [x] Controller `scripts/performance/p13_oracle.py`; `tests/performance/test_p13_oracle.py` (6 pass; each of 14
      original failure modes fails its own assertion).
- [x] Bounded run 20261213T052022Z: stopped at readiness capture (`map.json` 404). Fixed: follow the browser's chain
      (deployed asset release → basemap.json → tile template).
- [x] Bounded run 20261213T052140Z: every stage ran and cleanup removed everything. Candidates: healthy built in 12 s
      (peak 349 MiB of 768); exhausted refused ENGINE_CHECKPOINT_FAILED, 0 bytes scratch left, exits 1 1, nothing
      sealed. Load failed for 3 reasons, each fixed: gateway per-client 429 (D3, 5 shards); route set id varied per
      request (D4, `routing.SetID`); active release read the wrong field (`release`).
- [x] Run 20261213T061330Z: every shard refused by the generator's own validation → explicit shard field and a
      cross-language test (71b47632c).
- [x] Run 20261213T061511Z: Valhalla aborted 40× (double free) under concurrent routes → D5 per-thread cache
      (71b47632c, shipped as pins 40ad449a5). Restart assertion added.
- [x] Run 20261213T065928Z: zero restarts, every post-readiness request correct; first-10 s ramp → D6.
- [x] Run 20261213T072055Z: every stage correct, absolute budgets pass; interference fails (route p95 +52% / +44%),
      engine-side slowdown of unknown cause outlasting the build. Investigate before Phase 2.
- [x] Resource sampler beside every stage (host CPU/steal/memory, per-container CPU, throttling, faults); run
      20261213T091106Z showed no resource moved and recovery without a candidate was as slow → cause was the shards'
      independent clocks (D7). Shards now partition the single schedule from one VM start instant.
- [x] Run 20261213T092829Z: every assertion except the bounded baseline's duration and rate passes (route +8% / +2%,
      map +9% / +16%). Phase 1 complete; Phase 2 full rated run started.
- [x] mistakes_and_improvements.md after Phase 2 (../mistakes_and_improvements.md).
