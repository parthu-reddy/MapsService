# Phase 3 checklist

- [ ] validation.md bounds fixed (item 9 from Phase 2) and committed before the soak.
- [ ] No other load run active on the VM; headroom rechecked.
- [ ] Soak run of record started; run id recorded in DECISIONS.
- [ ] Controller finished (resumed if cut off), cleanup left 0.
- [ ] `record.py RUN --check` reviewed; `record.py RUN` recorded the verdict; audit clean.
- [ ] PROGRESS.md, CURRENT-BATCH/checkpoint as applicable, lessons for each phase.
- [ ] Own files committed to main and pushed; CI result recorded.
