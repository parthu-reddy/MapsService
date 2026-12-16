# Phase 3 validation

These are read from the last bounded run's `report.json` by `python3 scripts/performance/p14_oracle.py --summary <run>`
(added in Phase 1). Phase 3 is done when that run shows:
- the generator's own drops are 0: `unsent_by_reason` has no `unsent_generator_late` or `unsent_capacity`;
- `setup_correct`, `every_shard_kept_its_session`, `cleanup_before_left_zero` and `cleanup_after_left_zero` are true;
- each shard sent its probes for the bounded window (one every 6 s), and the read-back covered every acknowledged
  write.

Service-side results (5xx, 429, latency) are recorded but are not a Phase 3 gate. They belong to the smoke. Phase 3
does not fail because the service refused or erred. It fails only when the generator, setup or tooling is wrong.
