# Phase 1 validation

Programmatic checks. Each must pass, and each new guard must be seen failing on a planted defect (CP-115).

1. `python3 -m unittest tests.performance.test_p13_oracle tests.performance.test_p14_oracle tests.performance.test_p14_t007_oracle
   tests.performance.test_p14_record tests.performance.test_p14_t004_record tests.performance.test_load_users tests.performance.test_p14_t007_record`
   passes.
2. `node --test --test-concurrency=1 tests/performance/*.test.mjs` passes, including the P14-T007 test.
3. `python3 scripts/testing/mutate.py tests/performance/mutations/p14_t007.json --out <new folder>` kills every mutant. Run it
   alone in the checkout (CP-113), with no controller run starting or collecting meanwhile.
4. `python3 scripts/testing/mutate.py tests/performance/mutations/p14_t007_record.json --out <new folder>` kills every
   mutant, under the same conditions.
5. The tests prove these properties, each by name:
   - streamed and held collection give identical summaries and evidence (`test_streamed_rows_merge_exactly_as_held_rows…`);
   - a broken transfer is fetched again (`test_a_broken_transfer_is_fetched_again…`);
   - a dead controller's run is resumable, a live controller blocks `--resume`, and a silent death is named
     (`DeadController`);
   - the soak's 28,830 s configurations are accepted by the generator and partition the single schedule (`Schedule`);
   - sign-ins are judged per sliding hour (`Keeper`);
   - the sampler prints no address (`test_the_sampler_counts_sockets…`);
   - the recorder refuses any run but the full soak, and fails each gate on its own defect (`test_p14_t007_record.py`).
