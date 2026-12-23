# Phase 3 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
python3 -m unittest tests.deploy.test_image_inputs tests.deploy.test_registry tests.deploy.test_publish_gate \
  tests.deploy.test_publish_plan tests.deploy.test_pipeline_checks
python3 scripts/deploy/pins.py --check
python3 scripts/testing/pipeline_checks.py phase3 --run <publish run ID>
```

`pipeline_checks.py phase3` asserts:

- **fingerprints_current:** each pin's `_INPUTS`, recomputed from its `_COMMIT`, is the same.
- **only_changed_built:** the jobs that ran are exactly those of the images whose fingerprint changed or whose refresh was due. This is worked out again from
  the run's commit, not read from the run's own plan or log. An image asked for by hand, or missing from the registry, makes the check refuse.
- **unchanged_pins_untouched:** the pins commit did not alter any other pin file. A run that built nothing has no pins commit.
- **pins_fail_closed:** the pins script, run with each planned image's result as `failure`, `cancelled`, `skipped` or without a digest, writes nothing. The pins job's own condition must also stop it when any needed job failed or
  was cancelled.
- **refresh_due:** an image with system packages and a build date over the limit is planned even when nothing changed.

Planted defects: leave embedded files out; leave `go.sum` out; ignore the build flags; treat a cancelled build as unchanged; ignore the refresh age.

They are in `tests/deploy/mutations/`: `image_inputs.json`, `publish_plan.json`, `pins.json`, `publish_gate.json` and `pipeline3.json`.
