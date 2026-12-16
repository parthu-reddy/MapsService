# Phase 4: the smoke of record

```bash
python3 scripts/performance/p14_oracle.py --procedure P14-T004 --seconds 60
```

- Stage `smoke`, 60 s, 30,000 offers, no warm-up (E3). If the controller is cut off, finish with
  `p14_oracle.py --resume <run>` (D24).
- The first smoke run after this folder's validation.md is committed is the run of record (E12).
- Record it with `python3 execution/maps-priority/p14-t004-oracle/record.py <run>`. This re-derives every number in
  validation.md from the raw rows, writes `evidence/P14/P14-T004/500rps-smoke-report.json` and `manifest.json`, audits
  the manifest with `review_maps_core.audit_manifest`, and marks the ledger row with consistent counts. If the run
  passed, the row becomes `passed` (ledger 486/507). If not, it is recorded as `failed_on_staging` with the failing
  assertions, and the counts stay.
- `--check` re-derives and prints without writing anything.
- Recorder tests: `tests/performance/test_p14_t004_record.py`, on a synthetic smoke whose report comes from the
  controller's own merge. Planted defects: `tests/performance/mutations/p14_t004_record.json`.
- Then update `execution/STATE.json`, the OG28 checklist and validation, and PROGRESS.md, and write
  mistakes_and_improvements.md.
