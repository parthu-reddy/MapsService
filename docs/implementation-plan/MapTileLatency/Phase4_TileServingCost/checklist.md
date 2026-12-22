# Phase 4 checklist

**Not needed (22 December 2026).** Phase 2's gate ended with exit 0 on run `20261222T072624Z`: recovered-window p95 15.5 ms, no minute over target.

- [ ] Phase 2's gate ended with exit 1. Otherwise write "not needed" here with the run id, and stop.
- [ ] Phase 1's time per hop does not contradict the order of the steps.
- [ ] **Step 1:** set the priorities, extend `tests/deploy/test_stack_configure.py`, ask the user, then deploy and run. Run V2. Keep or remove the
      setting on the result.
- [ ] **Step 2:** add the cache and its tests, the memory limit and the idle connections. Document the new hit-rate field in `TELEMETRY.md`. Ask the
      user, then run with 32 MB and with the chosen size. Run V2 on both.
- [ ] **Step 3:** ask the user first. If yes, move each lost protection to the proxy with a test before changing the route.
- [ ] After each step, write the measured gain beside the expected one in `plan.md`.
