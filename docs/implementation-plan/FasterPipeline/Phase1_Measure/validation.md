# Phase 1 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
python3 -m unittest tests.deploy.test_pipeline_report tests.deploy.test_ship tests.deploy.test_operate
python3 scripts/testing/pipeline_checks.py phase1
```

`pipeline_checks.py phase1` asserts:

- **ship_receipt_complete:** the baseline ship's receipt has every stage `ship()` runs, each with seconds and a run ID where one exists.
- **deploy_time_explained:** the deploy receipt's stages add up to at least 95% of its start-to-end time.
- **report_matches_github:** the report's check and publish durations for the baseline equal GitHub's own job times, to the second.
- **failures_are_counted:** on the recorded responses the report finds the exact refused and failed runs.
- **receipts_listed:** `receipts.json` equals a fresh scan of the evidence manifests.

Planted defects: drop the receipt on failure; leave the web build untimed; count a refused run as a failed test; omit one manifest.
