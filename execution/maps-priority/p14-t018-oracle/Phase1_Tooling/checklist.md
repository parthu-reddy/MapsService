# Phase 1 checklist

- [x] Generator profile `p14-t018`.
- [x] Controller: procedure P14-T018, policies, approval, jobs, binary, files, preflight, capacity facts, cleanup,
      calibration, evaluate() build assertions, `--build-calibration` and `--reviewer`.
- [x] `scripts/performance/build_drill.py`.
- [x] `record.py` gates 1–8.
- [x] Generated policies and approvals decoded by `nationaltiles.DecodePolicy`/`DecodeApproval` (temporary Go test,
      17 Dec 2026: candidate, exhaust_memory, exhaust_disk all accepted; the temporary file was removed).
- [x] Tests: `tests/performance/test_p14_t017_t018.py` (BuildDrillScript, BuildController, Recorder18). Passing.
- [x] Planted defects `tests/performance/mutations/p14_t018.json`: 15 of 15 killed
      (`evidence/P14/P14-T018/mutations/20261217T152817Z`).
- [ ] Phase 2 (needs the VM clear and U1).
