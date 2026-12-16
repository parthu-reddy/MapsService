# Phase 4 checklist

- [x] validation.md committed before the smoke (`f3d98bdee`, unchanged since); the run's report carries its SHA-256
  (`816ed235bd2e…`), equal to the file's current hash, and the recorder checks it.
- [x] Recorder written: 27 tests pass on a synthetic 30,000-offer smoke; 23 planted defects killed
  (`record-20261216T025308Z`, `record-phase3-20261216T034427Z`). Dry-runs on both bounded runs found two tile-case
  defects before the smoke (Phase 3).
- [x] Smoke of record run: `20261216T035907Z`, from commit `1e2507857`, the first `smoke` stage (E12). The
  report and first failures are kept.
- [x] `record.py 20261216T035907Z --check` re-derived every item from the 30,000 raw rows; `record.py 20261216T035907Z`
  wrote the receipts and the ledger. **Verdict: failed.** The failing gates are `no_dropped_iterations` (9,275
  `unsent_capacity`) and `source_zero_5xx` (not met because of the drops; 5xx 0, timeouts 0).
- [x] Manifest audited with `review_maps_core.audit_manifest`. Every digest and the schema close. Its one finding,
  "Missing passed scoped invocation", is the failed status itself: the canonical audit certifies only passed
  receipts. (This item said "0 errors" when it was written for a pass.) The recorder's first try put the failing
  gates in the manifest, and the audit refused the extra field. The recorder stopped before touching the ledger;
  the gates now go in the report and the ledger decision.
- [x] Ledger row `failed_on_staging`, counts unchanged at 485/507; STATE.json, OG28 checklist and validation, and
  PROGRESS.md updated.
- [x] mistakes_and_improvements.md written from observed events.
