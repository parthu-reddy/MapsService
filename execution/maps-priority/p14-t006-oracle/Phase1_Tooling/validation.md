# Phase 1 validation

These are programmatic checks. Each must pass, and each new guard must be seen failing on a planted defect (CP-115).

1. `python3 scripts/dev/unittest_outcomes.py tests/performance <out.json>` passes. It covers every Python performance
   suite, including `test_p14_t006_oracle` (controller, partition, stage script, guard, stepped assertions) and
   `test_p14_t006_record` (each gate failing alone).
2. `node --test --test-concurrency=1 tests/performance/*.test.mjs` passes, including the three P14-T006 tests:
   - stepped instants and `step` on every row, plus ACL probes and read-back;
   - `invalid_steps` refusals;
   - first-second lag under 100 ms at the full 1,350 s (CP-119).
3. `python3 scripts/testing/mutate.py tests/performance/mutations/p14_t006.json --out <new folder>` kills all 17
   mutants. Run it alone in the checkout (CP-113).
4. `python3 scripts/testing/mutate.py tests/performance/mutations/p14_t006_record.json --out <new folder>` kills all 18
   mutants, under the same conditions.
5. `python3 scripts/dev/ci.py` stages `performance` and `performance-node` pass in the worktree.
6. The tests prove these properties, each by name:
   - **The schedules agree.** The controller's and the generator's stepped schedules agree offer for offer, at 1,350 s
     and at a bounded length (`test_the_controllers_schedule_is_the_generators_offer_for_offer`). The recorder's
     constants equal the controller's (`test_the_recorders_constants_are_the_controllers`).
   - **The shards partition the schedule.** The ten shards partition the stepped schedule at 264 s and 1,320 s, one user
     per shard, each under 100 offers/s at the 2.5x hold (`test_the_ten_shards_partition…`).
   - **The stage script.** It starts the 10 s sampler and the guard with the run's label
     (`test_the_stress_stage_starts…`).
   - **The guard.** It names each limit when crossed and nothing else; a trip kills the generators once; SIGTERM stops it
     (`Guard`).
   - **The recorder.** It refuses any run but the full stress stage, records a tripped guard as a safety failure, and
     fails each gate on its own defect (`test_p14_t006_record.py`).
