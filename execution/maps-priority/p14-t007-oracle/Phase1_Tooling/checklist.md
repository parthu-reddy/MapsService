# Phase 1 checklist

- [x] Generator profile `p14-t007` with its ACL clock and read-back pace; `aclOffsets(index, duration, profile)`.
- [x] `oracle_load.Merge` single pass; `merge`/`endpoint_stats` through it; P13, P14-T004 and P14-T005 suites still pass.
- [x] `Run.fetch_to` (SHA-256 checked, retried); collection streams rows; `keep_rows=False` holds none.
- [x] `run_stage` side samplers, `on_launch`, `shard_slack_seconds` (defaults leave P13/T004/T005 deadlines unchanged).
- [x] Controller procedure `P14-T007`, soak assertions, sliding-hour sign-in budget, provisional report, lock, resume of a
      dead controller.
- [x] `soak_sampler.py`.
- [x] Recorder `record.py`.
- [x] Recorder tests on a synthetic soak (`test_p14_t007_record.py`).
- [x] Planted defects for the controller/generator/sampler and the recorder, each killed by its target test.
- [x] All performance suites as CI runs them (`--test-concurrency=1` for node).

Evidence:
- evidence/P14/P14-T007/phase1/python-suites.txt (153 tests OK) and node-suites.txt (28/28).
- Planted defects in evidence/P14/P14-T007/mutations/:
  - recorder 20/20 killed (`*-record-final` plus `*-bytes` after the fixture fix);
  - controller 10/10 (`*033358Z-controller`) plus the heap guards 3/3 (`*-heap2`).
- The first controller mutation run (`*030339Z-controller`, partial) crashed: the `lock_not_exclusive` mutant made the
  resume test reach the real VM wait, and mutate.py hit its 1,200 s timeout. mutate.py restored the file. The test now
  fakes the VM for its whole body.
