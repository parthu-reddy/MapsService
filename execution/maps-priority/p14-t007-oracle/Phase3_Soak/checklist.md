# Phase 3 checklist

- [x] validation.md bounds fixed (item 9 from Phase 2) and committed before the soak (3ab71d1d2).
- [x] No other load run active on the VM; headroom rechecked (17 Dec, 37 GB disk, 20.5 GB memory free). Repeat before the next run.
- [ ] Soak run of record started; run id recorded in DECISIONS. 20261217T052454Z never reached its stage (S18). 20261217T052758Z dropped 153 offers to a startup stall (S19) and was stopped at the user's request after 75 min (S20): not a soak. Next: a fresh run with the S19 fix.
- [ ] Controller finished (resumed if cut off), cleanup left 0.
- [ ] `record.py RUN --check` reviewed; `record.py RUN` recorded the verdict; audit clean.
- [ ] PROGRESS.md, CURRENT-BATCH/checkpoint as applicable, lessons for each phase.
- [ ] Own files committed to main and pushed; CI result recorded.
