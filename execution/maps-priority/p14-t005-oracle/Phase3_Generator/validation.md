# Phase 3 validation

1. `node --test tests/performance/*.test.mjs` and `python3 -m unittest tests.performance.test_p13_oracle
   tests.performance.test_p14_oracle` pass.
2. The shards' combined offers equal the single schedule for the full 1810 s length.
3. Planted defects go red:
   - a dropped endpoint in the mix;
   - a wrong answer counted as correct;
   - an unsent offer that goes unreported.
