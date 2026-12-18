# Phase 3 checklist

- [x] validation.md bounds fixed before any run (CP-117).
- [x] validation.md committed on main before the run of record: 143b894fe, merged f3eb4d995.
- [x] Preflight repeated at 00:52 UTC on 18 Dec: 0 P14 containers, no run directories, load 0.13, 19 GB memory, 37 GB disk free.
- [x] Stress run of record started: 20261218T010130Z (DECISIONS T18).
- [x] Controller finished, and cleanup left 0 (896 deleted).
- [x] `record.py RUN --check` reviewed; `record.py RUN` recorded the verdict: failed, 4 of 15 gates; audit finding exactly the expected one.
- [x] PROGRESS.md and lessons for each phase.
- [ ] Own files committed to main and pushed; CI result recorded.
- [x] Load shedding (T19) shipped: main d64293f61, pins 451d62bc1, ApiGateway 19f5a391 (PR #11). Local `scripts/dev/ci.py` exit 0; foundation-checks 50224039563 and publish-images 50225030632 passed.
- [x] Rerun 20261218T045916Z after calibrations 20261218T043850Z and 20261218T044928Z. `record.py --check` gives failed: 4 of 15 gates, with resources_recovered now passing (T20).
- [ ] Recording the rerun: `record.py RUN` refuses because the scenario is already recorded (T20). This needs a decision on the recorder's one-run rule.
