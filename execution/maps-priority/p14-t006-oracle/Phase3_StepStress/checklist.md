# Phase 3 checklist

- [x] validation.md bounds fixed before any run (CP-117).
- [ ] validation.md committed on main before the run of record; commit recorded here.
- [ ] Preflight repeated: the VM is clear, no other load run, the stack is healthy, headroom recorded.
- [ ] Stress run of record started; run id recorded in DECISIONS T11.
- [ ] Controller finished (resumed if cut off), and cleanup left 0.
- [ ] `record.py RUN --check` reviewed; `record.py RUN` recorded the verdict; audit clean.
- [ ] PROGRESS.md, CURRENT-BATCH/checkpoint as applicable, and lessons for each phase.
- [ ] Own files committed to main and pushed; CI result recorded.
