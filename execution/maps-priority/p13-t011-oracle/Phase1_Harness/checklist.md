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
- [ ] Bounded run after the D4 ship (0c76889ff), then Phase 2.
- [ ] mistakes_and_improvements.md after Phase 2.
