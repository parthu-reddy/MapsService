# Phase 2 validation

- The controller's report for the bounded run has `errors == []` and every assertion true, including
  `drill_bursts_complete`, `cache_dropped_before_every_burst` and `database_readings_complete`.
- `record.py RUN --check --scaled` prints a verdict with every gate judged; a failed gate is diagnosed from its derived
  numbers before Phase 3 (a tooling defect is fixed and retested; a service defect is reported, not tuned away).
- Cleanup after the run: no generator container, no run folder left (`cleanup_after.cleanup.remaining` all 0).
