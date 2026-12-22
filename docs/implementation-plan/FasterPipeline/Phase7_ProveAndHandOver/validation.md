# Phase 7 validation

```bash
python3 scripts/deploy/pipeline_report.py --last 5 --json
python3 scripts/testing/pipeline_checks.py phase7
python3 scripts/testing/pipeline_plan.py
```

`pipeline_checks.py phase7` asserts:

- **five_in_a_row:** the five ships are consecutive in the full list of ship receipts, with none left out.
- **targets_met:** each is inside every budget for its kind of change.
- **nothing_lost:** test IDs, post-deploy check names and scanned images are each at least the phase 1 set.
- **scans_ran:** every ship that built an image has a finished scan report.
- **table_is_generated:** the README's "after" column equals a fresh run of the report.

Planted defects: hide a slow ship from the list; raise a budget above the README's target; remove one post-deploy check from the baseline.
