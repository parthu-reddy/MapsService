# Phase 1 — tooling for an eight-hour soak

Extend the one controller and the one generator. Do not add a second of either (P14-T004 E1).

- **Generator** (`mixed-public-load.mjs`): add profile `p14-t007`, with P14-T005's mix, six users, a 28,860,000 ms cap and
  stages `bounded`/`soak`/`owned-test`. Each ACL profile now carries its own probe clock (`acl`) and read-back pace
  (`readbackPaceMs`); `aclOffsets` takes the profile.
- **Shared stage code** (`oracle_load.py`):
  - `Merge`: one pass over the rows. `merge`/`endpoint_stats` keep their output and use it.
  - `Run.fetch_to`: a streamed fetch verified against the VM's SHA-256, retried with back-off.
  - `run_stage(side=…, on_launch=…, keep_rows=…)`.
  - A per-placement `shard_slack_seconds`, used by both the container timeout and the stage deadline.
  - Collection streams every shard's rows in all procedures.
- **Controller** (`p14_oracle.py`):
  - procedure `P14-T007` (S2-S10);
  - ACL clocks per procedure;
  - row facts instead of held rows in `evaluate`;
  - sign-ins judged per sliding hour;
  - `launched` (the provisional report) and `controller_lock`; `resume` handles a dead controller;
  - `soak_sample_facts`.
- **Slow sampler** (`soak_sampler.py`, S7).
- **Recorder** (`record.py`): every gate of Phase3_Soak/validation.md, re-derived from raw evidence, streaming.
- **Tests:** extend `test_p14_oracle.py`. Add `test_p14_t007_oracle.py`, a P14-T007 test in `p14-load.test.mjs`, and
  `test_p14_t007_record.py`.
- **Planted defects:** `tests/performance/mutations/p14_t007.json` and `p14_t007_record.json`.
