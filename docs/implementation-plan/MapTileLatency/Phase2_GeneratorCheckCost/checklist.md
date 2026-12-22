# Phase 2 checklist

- [ ] Phase 1 is finished and its decision table points here.
- [ ] Check whether a P14-T005 rerun is planned, and agree with the user that it comes after this phase.
- [ ] List every use of `gzip_sha256` and `decoded_bytes` with a script, so that no profile is missed.
- [ ] Change readiness, the generator and P14-T005's recorder together. Delete the old check.
- [ ] Extend `tests/performance/p14-load.test.mjs` and `test_p14_oracle.py`; add the planted defects from [validation.md](validation.md).
- [ ] Run the affected Node and Python tests.
- [ ] Record the change and its effect on comparisons in P14-T006's `DECISIONS.md`.
- [ ] Ask the user, then run the 264 s calibration and one full run on the warm stack.
- [ ] Run V2. Compare the measured result with the estimate and write both into `plan.md`.
- [ ] If the recovered-window p95 is 70 ms or less, mark Phase 4 as not needed.
