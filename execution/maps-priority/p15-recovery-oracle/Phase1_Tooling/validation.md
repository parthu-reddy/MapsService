# Phase 1 validation

1. `python3 -m unittest tests.deploy.test_staging_restore tests.deploy.test_p15_recovery_record tests.deploy.test_edge_drill`
   passes.
2. `python3 -m unittest discover -s tests/deploy` passes (no other deploy test broken).
3. `python3 scripts/testing/mutate.py tests/deploy/mutations/p15_recovery.json --out <new folder>` kills all 27, each on its
   named test (CP-066). Run it alone in the checkout (CP-113).
4. The tests prove, by name:
   - the restore verifies the dump first, refuses during a load run, stops writers before the drop and never starts the
     edge (`RestoreScript`);
   - every step the recorder requires can be written by the CLI (`test_every_recorded_step_can_be_written_by_the_cli`);
   - the probe covers exactly the protected paths the recorder judges, and the drill users are not P14-T005's (`Probe`);
   - each recorder gate fails on its own defect, and a clean run is still `blocked` by reapproval and objectives
     (`Recorder`);
   - each P15-T020 judge finds its own defect and passes a correct answer (`Judges`).
