# Phase 2 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
python3 -m unittest discover -s tests/foundation
python3 scripts/testing/clean_group.py <job> --out <folder> --ui <FoodDeliveryAppUI checkout>   # each group alone
python3 scripts/testing/pipeline_checks.py phase2 --run <first hosted run ID> --run <second hosted run ID>
```

`pipeline_checks.py phase2` asserts:

- **same_tests:** the union of test IDs over all groups of the hosted run equals `tests-before.json`, plus tests added since by name. Moved Node tests are
  matched by title. No test is in two groups. A Python test removed with the code it tested needs an entry under `replaced` that names the tests checking the same
  promise now; it must be gone from the source, and all of those must have run.
- **every_stage_once:** each entry of `STAGES` is in exactly one group, and the workflow has a job for every group.
- **verify_is_strict:** the `verify` step, run with each group's result set to `failure`, `cancelled`, `skipped` and empty in turn, fails every time.
- **no_new_skips:** the number of skipped tests did not rise.
- **within_budget:** from the first job's start to the end of `verify` is 4 minutes or less in two consecutive runs.

Planted defects: remove one stage from its group; put a test file in no shard; let `verify` accept `skipped`; move the HTTP contract check out of `go`.
