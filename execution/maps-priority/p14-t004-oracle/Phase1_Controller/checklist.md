# Phase 1 checklist

- [x] Read existing suites (`test_p14_oracle.py`, `p14-load.test.mjs`, `test_p14_record.py`) and map new assertions to them.
- [x] `p14_oracle.py`: procedure table, `--procedure`, mix per procedure, kinds-aware readiness/cases, evaluate per procedure.
- [x] `mixed-public-load.mjs`: `p14-t004` profile, `case` per row, ACL probes, read-back, summary blocks.
- [x] `load_users.py`: ten users; T005 takes the first six.
- [x] Tests extended; all P14 Python and node suites pass; T005 recorder tests pass (node p14-load 13/13, mixed-public-load 7/7,
  test_p14_oracle + test_load_users OK, test_p14_record + test_p13_oracle 33 OK; T005 `record.py 20261215T104510Z --check` re-derives).
- [x] Planted defects `tests/performance/mutations/p14_t004.json` all killed: 21/21, `evidence/P14/P14-T004/mutations/phase1-20261216T025636Z` (run alone). The first run, `phase1-20261216T024043Z`, is void: a
  concurrent `mutate.py` restored its live mutant at start-up (CP-113 recurrence). Recorder defects
  `p14_t004_record.json`: 20/20, `record-20261216T025308Z`. Its first run, `record-20261216T024907Z`, left two survivors:
  one equivalent mutant, replaced, and one gap, closed with a new test.
- [ ] Clean-worktree run of the suites (CP-110).
