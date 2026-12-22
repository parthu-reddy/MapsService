# Phase 1 checklist

- [x] Read CP-112, CP-117, CP-124 and CP-128, and check whether a newer T006 run changes the README's table. Also read CP-113.
      `20261222T015537Z` is added to the table.
- [x] Copy `tile_latency.py` from [validation.md](validation.md) into `scripts/performance/`. Run V1 on the five recorded runs.
      All five match the known minutes, window p95 and generator slope (run one at a time).
- [x] Add its unit test to the existing suite `tests/performance/test_p14_t006_oracle.py`, using a small made-up run folder: a fast minute, a slow
      minute, a missing shard file and a short minute.
- [x] Add the window record to `proxy/admission` and `internal/publicmaps`, extending the existing gate tests and mutation files.
- [x] Add the `cpu.pressure` reading to the sampler and its parser. A missing file is recorded as `unavailable`.
- [x] Check, read-only, that `/sys/fs/cgroup/cpu.pressure` exists on the VM. It does, for the host and for each container (22 December).
- [x] Document the new fields in `docs/development/TELEMETRY.md`.
- [x] Run the affected tests, then V2 on their output. Race tests: 38 passed in `internal/publicmaps`, 18 in `proxy`, none
      skipped. The stale planted defects named in the lessons file were not run.
- [x] Ask the user, then deploy, warm up with the 264 s calibration, and make one full run. Deploy `20261222T061104Z`, calibration
      `20261222T061326Z` (passed), full run `20261222T062317Z`.
- [x] Save the proxy and public logs for the run's window beside its evidence (`tile_hops.py RUN`). The tool ran on it (exit 0), V3 passed all four
      checks, and the records cost no measurable CPU (`proxy` and `public` +0.00 cores against `20261221T073448Z`).
- [x] Write the time per hop and the decision into this phase's `plan.md`. Correct the README where the measurement disagrees with it.
