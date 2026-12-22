# Phase 1 checklist

- [ ] Read CP-112, CP-117, CP-124 and CP-128, and check whether a newer T006 run changes the README's table.
- [ ] Copy `tile_latency.py` from [validation.md](validation.md) into `scripts/performance/`. Run V1 on the five recorded runs.
- [ ] Add its unit test to the existing suite `tests/performance/test_p14_t006_oracle.py`, using a small made-up run folder: a fast minute, a slow
      minute, a missing shard file and a short minute.
- [ ] Add the window record to `proxy/admission` and `internal/publicmaps`, extending the existing gate tests and mutation files.
- [ ] Check, read-only, that `/sys/fs/cgroup/cpu.pressure` exists on the VM. Add the reading to the sampler and its parser.
- [ ] Document the new fields in `docs/development/TELEMETRY.md`.
- [ ] Run the affected tests, then V2 on their output.
- [ ] Ask the user, then deploy, warm up with the 264 s calibration, and make one full run.
- [ ] Save the proxy and public logs for the run's window beside its evidence. Run V1 and V3 on it.
- [ ] Write the time per hop and the decision into this phase's `plan.md`. Correct the README where the measurement disagrees with it.
