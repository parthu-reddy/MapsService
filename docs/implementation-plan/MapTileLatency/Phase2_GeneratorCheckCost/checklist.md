# Phase 2 checklist

- [x] Phase 1 is finished and its decision table points here. The code was merged after Phase 1's run with the old generator was recorded.
- [ ] Check whether a P14-T005 rerun is planned, and agree with the user that it comes after this phase. **Open.**
- [x] List every use of `gzip_sha256` and `decoded_bytes` with a script, so that no profile is missed.
- [x] Change readiness, the generator and P14-T005's recorder together. Delete the old check. Also the drill's Cloudflare
      check (now against the capture's decoded hash) and `tile_latency.py`. P13's plain `sha256` check is unchanged.
- [x] Extend `tests/performance/p14-load.test.mjs` and `test_p14_oracle.py`; add the planted defects from [validation.md](validation.md).
- [x] Run the affected Node and Python tests.
- [x] Record the change and its effect on comparisons in P14-T006's `DECISIONS.md`.
- [x] Ask the user, then run the 264 s calibration and one full run on the warm stack. Calibration `20261222T071639Z`, full run `20261222T072624Z`.
- [x] Run V2 (exit 0). Compare the measured result with the estimate and write both into `plan.md`.
- [x] If the recovered-window p95 is 70 ms or less, mark Phase 4 as not needed. It is 15.5 ms.
