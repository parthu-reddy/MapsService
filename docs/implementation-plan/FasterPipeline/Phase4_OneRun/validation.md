# Phase 4 validation

```bash
python3 -m unittest tests.deploy.test_ship tests.deploy.test_ship_public tests.deploy.test_publish_gate tests.contract.test_ci_scan
python3 scripts/testing/pipeline_checks.py phase4 --run <run ID>
```

`pipeline_checks.py phase4` asserts:

- **pins_need_everything:** in the parsed workflow, `pins` needs `checks` and every build job, and only `pins` can write to the repository.
- **exact_commit:** `gate`, run with another commit or another branch, fails.
- **first_failure_stops:** with recorded job lists, `ship.py` ends within one poll of the first failed job, names it and cancels the run.
- **deploy_after_pins:** in the real ship's receipt, the deploy starts within 30 s of `pins` finishing.
- **scan_reported:** the same run has a finished scan with a report, whatever its verdict.
- **private_again:** the receipt records the time the visibility was read back as private.
- **within_budget:** dispatch to `pins` is 5 minutes or less.

Planted defects: remove `checks` from what `pins` needs; accept any commit; wait for the whole run; let a refused scan pass unnoticed.
