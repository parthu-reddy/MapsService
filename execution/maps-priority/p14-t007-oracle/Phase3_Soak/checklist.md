# Phase 3 checklist

- [x] validation.md bounds fixed (item 9 from Phase 2) and committed before the soak (3ab71d1d2).
- [x] No other load run active on the VM; headroom rechecked (17 Dec, 37 GB disk, 20.5 GB memory free). Repeat before the next run.
- [x ] Soak run of record started; run id recorded in DECISIONS. 20261217T052454Z never reached its stage (S18). 20261217T052758Z dropped 153 offers to a startup stall (S19) and was stopped at the user's request after 75 min (S20): not a soak. Next: a fresh run with the S19 fix. Run of record: 20261217T081025Z (S21).
- [x] Controller finished (the Mac slept; collection at 23:13 UTC, no resume needed), cleanup left 0 (19,242 deleted).
- [x] `record.py RUN --check` reviewed; `record.py RUN` recorded the verdict: failed, 3 of 15 gates (S22); audit finding exactly the expected one.
- [x] PROGRESS.md and lessons for each phase.
- [ ] Own files committed to main and pushed; CI result recorded.
