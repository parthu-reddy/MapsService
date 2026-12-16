# Phase 4 checklist

- [x] Bounded run clean: run 20261215T101708Z (120 s) passed, with all 33,500 offers sent and correct and cleanup 0
      (D23). Earlier runs failed in order on: the gateway pool (ApiGateway 19826b6, PR #10), the 0.5-CPU caps of public and
      proxy (`fd54ca049`), the tile service re-gzipping every tile (`fd54ca049`), and the generator reading tiles
      uncompressed from z13/14 centres only (D23).
- [x] Rated run: 20261215T104510Z passed all 15 assertions (402,600 offers, all correct). Its controller lost the VM
      11 minutes in and the run was finished with `p14_oracle.py --resume` (D24).
- [x] `record.py --check` re-derives the result from the 402,600 rows (D25); 20 tests, 18 planted defects killed
      (`evidence/P14/P14-T005/mutations/phase4-record/`). Recorded: `evidence/P14/P14-T005/{rated-load-histograms,manifest}.json`
      (manifest audited), ledger 485/507, `execution/STATE.json`, OG28 checklist and validation, PROGRESS.
- [x] `mistakes_and_improvements.md` (CP-117, CP-118).
