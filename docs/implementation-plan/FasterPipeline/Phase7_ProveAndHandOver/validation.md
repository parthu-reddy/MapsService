# Phase 7 validation

Only these, once, by the [testing rule](../EXECUTION.md#testing-only-the-few-main-things).

```bash
python3 -m unittest tests.deploy.test_ship
python3 scripts/deploy/pipeline_report.py --last 2 --json
python3 scripts/testing/pipeline_plan.py
```

- **budget_warning:** a ship over a budget prints the stage and still succeeds (unit test, one planted defect).
- **two_in_a_row:** the two ships are the newest consecutive ordinary receipts, and a missed target is written as missed.
- **nothing_lost:** the post-deploy check names in both receipts are at least the phase 1 set.

The vulnerability scan is on hold by the user's decision, so no check asks for it.
