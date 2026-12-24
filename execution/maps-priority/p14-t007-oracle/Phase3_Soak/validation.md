# Phase 3 validation — gates of the eight-hour soak (fixed before the run, CP-117)

`record.py` judges each gate below from the run's raw files and states its numbers. The report records this file's
SHA-256, so any change after the run makes the run unrecordable.

**Recordable at all**

All of the following must hold:
- procedure `P14-T007`, stage `soak`, `seconds == 28800`, warm-up 30 s, six shards, users 481-486;
- the controller reported `errors == []` and `cleanup == "removed"`;
- at most one interruption, of kind `RemoteError`, `TimeoutExpired` or `ControllerStopped` (resumed);
- every shard started within 0.05 s of the others;
- every row matches the one schedule (offer index, kind, actor, case, endpoint, user, class);
- the report's own counts and percentiles equal the rows'.

Anything else is refused: a shorter run cannot be labelled an eight-hour soak.

"Hour h" means seconds [3600·h, 3600·(h+1)) after the warm-up, for h = 0..7.

1. **workload_adopted_and_mix_is_small_pilot**
   - The workload and budget file hashes are the adopted ones.
   - The mix is map 200, postal 6, route 5, search 4, area_read 3, write 1, relation 1 per second.
   - The cycle hash matches.
2. **full_window_covered**
   - All 6,342,600 offers appear once each, with the expected kind counts.
   - 25 actors; every shard ran ≥ 28,830 s; warm-up rows present.
   - Per-second sampler gaps ≤ 10 s and per-minute sampler gaps ≤ 180 s inside the window, edges included.
   - 0 sampler errors.
3. **no_dropped_iterations:** 0 unsent.
4. **no_incorrect_2xx:** 0.
5. **no_unexpected_4xx:** 0 4xx other than 429.
6. **no_429:** 0 (`normal_traffic_429_max` 0).
7. **unanswered_fraction_within_budget_every_hour**
   - Unanswered means 5xx, timeout, transport, other or cancelled.
   - For the dynamic population and for the tiles separately, the unanswered fraction must be < 0.005 over the full
     window and in each of the 8 hours.
8. **latency_targets_met_full_window_and_every_hour**
   - Each mapped endpoint must meet its workloads.v1.json p95 and p99, over the full window and in each hour:
     - map → dynamic_public_mvt 100/250 ms;
     - postal_neighbours 120/250;
     - area and note reads and writes → area_metadata 200/500;
     - route_short → short_route 300/800;
     - route_long → long_route;
     - search_text and search_poi → forward_geocode;
     - search_reverse → reverse_geocode.
   - immutable_tile_hit is not measured (no edge, D23).
   - This is offered latency, by nearest rank.
9. **no_unexplained_growth**
   - Judged per series over the per-minute samples. A series missing samples in any hour counts as growth.
   - At least 12 services must have memory series. The database series connections, outbox_pending,
     outbox_pending_after_failed_attempt and wal_bytes must be present.
   - **memory** (anon and shmem per container) is growth only when **both** of these hold:
     - the hour-8 median exceeds the hour-2 median by more than max(32 MiB, 5% of the container's limit);
     - the hour-8 median plus the Theil-Sen slope (per hour, over 10-minute medians from hour 2 onward), projected to
       168 h, exceeds 90% of the limit.
     - **The database's shmem** (S23, fixed 24 Dec 2026 before the second run of record) is judged against the cap Postgres
       enforces: it reserves its main shared memory once, at start, and cannot enlarge it. The series is bounded when its
       maximum in the window is at most 150 MiB (`shared_memory_size`) + 8 MiB for dynamic segments, and every sample
       reports `shared_memory_bytes` = 150 MiB. If either fails, the two conditions above judge it. No other series is
       exempt.
   - **bounded** is growth when the second half's 95th percentile exceeds the first half's, or the hour-8 median exceeds
     the hour-2 median, by more than max(m, ⌈10% of the first half's 95th percentile⌉). Nearest-rank percentiles are used,
     so a one-sample spike is not growth. The minimum m per series:

     | Series | m |
     |---|---|
     | fds | 16 |
     | threads | 8 |
     | pids | 8 |
     | established_in | 16 |
     | established_out | 16 |
     | time_wait | 64 |
     | db connections | 4 |
     | idle_in_transaction | 2 |
     | outbox_pending | 8 |
     | outbox_pending_after_failed_attempt | 2 |
     | delivery_jobs_open | 2 |
     | locks_waiting | 4 |
     | wal_bytes | 64 MiB |
     | host scratch_bytes | 256 MiB |
     | swap_used | 64 MiB |

     For the byte series (wal_bytes, scratch_bytes, swap_used) the tolerance is m alone, with no 10% term: they sit on
     large baselines, and 10% of the root filesystem would hide gigabytes.
     Host scratch is root-filesystem use less the run's own results and less the database's own data and WAL growth.
   - **zero/restarts:** any increase in container restarts or dead-lettered outbox rows during the window is growth.
   - **floor:** host MemAvailable must not fall more than 512 MiB below its first-half minimum in the second half.
   - **data:** database size growth must be ≤ DB_BYTES_PER_WRITE_MAX × acknowledged writes + 64 MiB.
     DB_BYTES_PER_WRITE_MAX = **5,120 B**: twice the largest calibration measurement (2,371 B, run
     20261217T041043Z), rounded up to a whole KiB.
10. **no_recurring_failure:** no failure signature (endpoint | class | refusal or error kind) appears in 3 or more distinct
    hours.
11. **acl_probes_correct**
    - 2,877 probes: shard k at 60,000 + 10,000·k ms and then every 60,000 ms, cycling area-get, note-get and area-put
      on a foreign user's items, then anonymous area-get.
    - Each probe must get its expected refusal: 404 NOT_FOUND, or 401 for the anonymous one. None may return 2xx.
12. **no_acknowledged_write_lost**
    - Each shard reads back 4 setup items plus every acknowledged create and note.
    - Each read-back must return 200 and be correct, with revision ≥ expected; area A must still be at revision 1.
    - lost = 0.
13. **sessions_rotated_within_budget_and_quota** (per shard keeper)
    - ≥ 1 sign-in; ≤ 14 sign-ins in any sliding hour.
    - Successful refresh or sign-in gaps ≤ 180 s, through to the window end.
    - 0 failed passes; the keeper stopped.
    - Writes plus foreign-PUT probes ≤ 40 per user per minute.
    - 24 setup items, all correct.
14. **cleanup_zero_release_and_containers_unchanged**
    - Cleanup before and after succeeded and left 0 rows in every class.
    - Deleted rows ≥ acknowledged creates and notes + 24.
    - Release and container set identical before and after.
15. **geography_minimums:** ≥ 20 tile cities, ≥ 10 route cities, ≥ 10 search places, and every postal circle in the
    pinned source (D25).

The run passes only if all 15 gates hold. If any gate fails, the row is recorded as `failed_on_staging` with the failing
gates named.
