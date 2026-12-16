# Phase 1: the P14-T004 procedure in the P14 controller and generator

Goal: `python3 scripts/performance/p14_oracle.py --procedure P14-T004 --seconds 60` runs the source smoke on staging
through the same code path as P14-T005 (E1).

## Changes

1. `scripts/performance/p14_oracle.py`:
   - A `PROCEDURES` table holds, per procedure: mix source, users, shards, warm-up, stages and the rated length,
     placement, evidence folder, VM folder and container prefix. `--procedure` defaults to nothing, so the user must
     choose.
   - `mix(procedure)` returns T005's adopted mix (unchanged) or T004's `source_500_rps_smoke` (map/postal/route/write).
   - The readiness and `cases()` kinds follow the mix. T004 has no search cases.
   - `evaluate()` takes the procedure. Users, shard count, warm-up and setup size come from it. For T004 it adds:
     - `acl_sample_correct`: 100 probes, each with the expected status and code;
     - `acknowledged_writes_read_back`: no acknowledged write lost;
     - `every_offer_answered`: no timeout, transport or unsent;
     - `source_zero_5xx`;
     - `no_incorrect_2xx`;
     - `no_unexpected_4xx`: every 4xx other than 429 counts as a correctness error.
     It drops `all_offered_work_correct` for T004, because 429 is reported, not failed (README gates). It keeps that
     assertion for T005.
   - The report carries `procedure`, `validation_sha256` (Phase4_Smoke/validation.md for T004), the shard results'
     `acl` and `readback`, and the dropped-iteration counts by reason.
2. `scripts/performance/mixed-public-load.mjs`:
   - Profile `p14-t004`: mix {map 425, postal 50, route 20, write 5}, 25 actors, 10 shards, 10 users, timeout 5000 ms,
     body cap 8 MiB, lag 250 ms, `maxDurationMs` 60,000, stages `bounded`/`smoke`/`owned-test`, gzip tile check.
   - `case` on every public row.
   - Profiles with `acl: true` (T004 only): after setup, write `acl-<index>.json` to the results folder, read the peers'
     files at the start instant, send the E7 probes during the window, and do the E8 read-back after it. The summary
     gets `acl` and `readback` blocks: rows, counts, and failures by safe fields.
3. `scripts/performance/load_users.py`: `USERS` = 481–490 (E5). `writes_per_user_per_minute(users, rate)`.
4. Tests: extend `tests/performance/test_p14_oracle.py` and `tests/performance/p14-load.test.mjs`. Add tests only for
   distinct contracts: T004's mix and schedule; the ACL probe answers; read-back of lost and uncertain writes; T004's
   evaluate assertions; the profile/controller number agreement for both procedures. Planted defects go in
   `tests/performance/mutations/p14_t004.json`.

## Not changed

T005's numbers, assertions and recorder. `execution/maps-priority/p14-t005-oracle/record.py` must still pass its
own tests against the refactored controller.
