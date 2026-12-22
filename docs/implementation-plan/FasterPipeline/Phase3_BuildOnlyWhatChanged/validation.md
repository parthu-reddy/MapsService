# Phase 3 validation

```bash
python3 -m unittest tests.deploy.test_image_inputs tests.deploy.test_registry tests.deploy.test_publish_gate
python3 scripts/deploy/pins.py --check
python3 scripts/testing/pipeline_checks.py phase3 --run <publish run ID>
```

`pipeline_checks.py phase3` asserts:

- **fingerprints_current:** each pin's `_INPUTS`, recomputed from the commit in its `_SOURCE`, is the same.
- **only_changed_built:** the jobs that ran are exactly the images whose fingerprint changed or whose refresh was due.
- **unchanged_pins_untouched:** the pins commit did not alter any other pin file.
- **pins_fail_closed:** the pins script, run with each planned image's result as `failure`, `cancelled`, `skipped` or without a digest, writes nothing.
- **refresh_due:** an image with system packages and a build date over the limit is planned even when nothing changed.

Planted defects: leave embedded files out; leave `go.sum` out; ignore the build flags; treat a cancelled build as unchanged; ignore the refresh age.
