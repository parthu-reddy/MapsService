# Phase 1 checklist

- [x] Generator staging mode + 2 tests (`tests/performance/mixed-public-load.test.mjs`, 7 pass); planted: host-name
      check skipped, tile release ignored — both red.
- [x] Controller `scripts/performance/p13_oracle.py`; `tests/performance/test_p13_oracle.py` (6 pass; each of 14
      original failure modes fails its own assertion).
- [ ] Bounded engineering run on the VM (`--baseline-seconds 120`) after the routing ship: upload, images, readiness
      capture, both candidate stages, cleanup.
- [ ] mistakes_and_improvements.md after Phase 2.
