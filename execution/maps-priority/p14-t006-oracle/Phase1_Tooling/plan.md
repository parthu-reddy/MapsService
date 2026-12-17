# Phase 1 — tooling for the step stress

Extend the one controller and the one generator. Do not add a second of either (P14-T004 E1).

- **Generator** (`mixed-public-load.mjs`):
  - Profile `p14-t006`: P14-T005's mix, ten shards and users, stages `bounded`/`stress`/`owned-test`, a cap of
    1,350,000 ms, an ACL probe every 10 s per shard (the first at 5 s + 1 s × shard index), and read-back at 100 ms.
  - The steps `[[30,1],[300,1],[120,1.5],[120,2],[180,2.5],[600,1]]` (T2).
  - `schedule(rate, steps, durationMs)` is exported. Step i offers rate × m_i per second, and the cycle and its
    assignment are unchanged, so the mix is the same in every step. Each row records its `step`.
  - `validSteps` refuses any of the following:
    - steps on a profile that has none;
    - a changed multiplier or step count;
    - a fractional length, or a rate × m that is not an integer;
    - full-stage lengths other than the frozen ones;
    - lengths that do not sum to the window.
- **Shared stage code** (`oracle_load.py`): each side script takes its own arguments; `{label}` becomes the run's
  container label filter.
- **Safety guard** (`stress_guard.py`, T4):
  - It reads MemAvailable and root disk free space every second, and each serving container's restart count, OOM flag
    and state every 5 s.
  - When a limit is crossed, it kills the run's generator containers by label and writes `tripped`.
  - It writes `stopped` on SIGTERM or at its end, and never prints an address.
- **Controller** (`p14_oracle.py`):
  - procedure `P14-T006` with `STRESS_PLACEMENT` (ten shards, 64 in flight each, so 640 against the gateway's pool of
    512, T5);
  - `step_plan`, which scales the lengths for bounded runs, and `offer_schedule`;
  - `config['steps']`;
  - the 10 s slow sampler and the guard as side scripts;
  - `guard_facts`;
  - the stepped assertions: `acl_probes_complete_without_breach` and `safety_limits_held`. Refusals and budgets are the
    recorder's (T10).
- **Recorder** (`record.py`): every gate of Phase3_StepStress/validation.md, re-derived from raw evidence and streamed.
  It also handles the safety-stop path.
- **Tests:**
  - `test_p14_t006_oracle.py` and `test_p14_t006_record.py`;
  - three P14-T006 tests in `p14-load.test.mjs`.
- **Planted defects:** `tests/performance/mutations/p14_t006.json` (generator, controller, guard, stage script) and
  `p14_t006_record.json` (recorder gates and the row checks).
