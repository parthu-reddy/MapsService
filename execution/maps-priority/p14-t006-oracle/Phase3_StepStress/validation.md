# Phase 3 validation — gates of the step stress (fixed before any run, CP-117)

`record.py` judges each gate below from the run's raw files and states its numbers. The report records this file's
SHA-256, so any change after the run makes the run unrecordable. Every number here is restated in `record.py`, not
imported from the controller.

**Recordable at all**

All of the following must hold:
- procedure `P14-T006`, stage `stress`, `seconds == 1320`, warm-up 30 s, ten shards, users 481–490;
- the step plan is the frozen one: [[30, 1], [300, 1], [120, 1.5], [120, 2], [180, 2.5], [600, 1]];
- the controller reported `errors == []` and `cleanup == "removed"`;
- at most one interruption, of kind `RemoteError`, `TimeoutExpired` or `ControllerStopped` (resumed);
- every shard started within 0.05 s of the others;
- every row matches the one schedule:
  - offer index, kind, actor, case, endpoint and user;
  - class;
  - step;
  - scheduled instant, within 0.001 ms of the stepped schedule;
- the report's own counts and percentiles equal the rows'.

Anything else is refused. A bounded run is never the step stress of record.

**Safety stop.** When the guard tripped (`report.guard.tripped` not empty), the run is recorded as `failed_on_staging`
with the single gate `safety_limits_held` false. The limits it crossed are named, and the partial counts by step come from
whatever rows exist. No other gate is judged.

**Windows** (ms after the shared start instant):

| Window | From | To | Offers/s |
|---|---|---|---|
| warm-up | 0 | 30,000 | 220 |
| baseline | 30,000 | 330,000 | 220 |
| step 1.5x | 330,000 | 450,000 | 330 |
| step 2x | 450,000 | 570,000 | 440 |
| hold 2.5x | 570,000 | 750,000 | 550 |
| recovery | 750,000 | 1,350,000 | 220 |

- **Recovered window:** from 870,000 to 1,350,000 ms (the recovery step after the 120 s budget, T9). It is judged in
  eight 60 s buckets.
- **Late recovery:** from 1,050,000 to 1,350,000 ms (the last 300 s), for resource series.
- **Explicit refusal:** status 429 or 503 carrying a finite refusal code.
- **Unexplained failure:** any other failure: a 5xx that is not a named 503, a timeout, a transport error, `other`,
  `cancelled`, or a 4xx other than 429.
- **Populations:** "dynamic" is every non-tile endpoint, and "tiles" is `map`.
- **Latency:** offered latency (completion minus the scheduled instant), by nearest rank.
- **Targets:** each endpoint's target is its workloads.v1.json target, as P14-T007 maps them:
  - map → dynamic_public_mvt 100/250 ms;
  - postal_neighbours 120/250;
  - area and note reads and writes → area_metadata 200/500;
  - route_short → short_route 300/800;
  - route_long → long_route;
  - search_text and search_poi → forward_geocode;
  - search_reverse → reverse_geocode.

  immutable_tile_hit is not measured (no edge, D23).

1. **workload_adopted_and_steps_frozen**
   - The workload and budget file hashes are the adopted ones.
   - The mix is map 200, postal 6, route 5, search 4, area_read 3, write 1, relation 1 per second.
   - The cycle hash matches, and the report's step plan equals the frozen plan.
2. **full_window_covered**
   - All 396,000 offers appear once each, with the expected kind counts.
   - The per-step counts are 6,600, 66,000, 39,600, 52,800, 99,000 and 132,000.
   - 25 actors; every shard ran ≥ 1,350 s; warm-up rows present.
   - Per-second sampler gaps ≤ 10 s and 10-second sampler gaps ≤ 30 s inside the window, edges included.
   - 0 sampler errors.
3. **saturation_reached** (hold 2.5x): at least one of the following holds:
   - an explicit refusal was answered to a hold offer;
   - an endpoint's hold p95 exceeds its target p95;
   - correct answers are < 95% of the hold's offers;
   - the mean host CPU busy over the hold, from the per-second sampler, is ≥ 90%.

   If none holds, the stack was not driven to saturation and the procedure was not exercised.
4. **no_offer_dropped:** 0 unsent offers in every step. The recorder reports them by reason: `unsent_capacity` means the
   stack held 640 requests (T5), and `unsent_generator_late` names the co-located generator (T12).
5. **backpressure_explicit**
   - Every 429 and 503 in the run carries a refusal code.
   - In every window, for the dynamic population and for the tiles separately, unexplained failures are < 0.005 of the
     window's offers (the adopted `dynamic_5xx_timeout_fraction_max_exclusive`).
6. **baseline_within_adopted_targets** (the baseline window)
   - No explicit refusal.
   - The unexplained fraction is < 0.005 per population.
   - Every mapped endpoint meets its target's p95 and p99.
7. **limits_bounded_under_stress** (10-second samples, the whole window)
   - No serving container restarted, and none disappeared.
   - Each container's anon + shmem stays ≤ 90% of its memory limit.
   - The outbox's dead-lettered count does not rise.
   - Swap use rises by ≤ 64 MiB.
   - At least 12 services were sampled.
8. **latency_recovered_within_budget** (recovered window)
   - In each of the eight 60 s buckets:
     - no explicit refusal;
     - the unexplained fraction is < 0.005 per population;
     - latency per bucket is reported, not judged (user's decision, 22 December 2026, T26).
   - Over the whole recovered window, every mapped endpoint meets its target. Every endpoint with ≥ 100 measured requests
     in both the baseline and the recovered window has a recovered p95 ≤ 1.25 × its baseline p95 + 10 ms.
   - The recorder also reports the time to recover: the start of the first 60 s bucket after the return to 1x from
     which every later bucket passes, its latency included.
9. **resources_recovered**
   - Mean host CPU busy over the recovered window ≤ the baseline's mean + 10 percentage points.
   - For each bounded series, the late-recovery median must be ≤ the baseline maximum + the tolerance:
     - per container: fds, threads, pids, established_in, established_out, time_wait;
     - database: connections, idle_in_transaction, locks_waiting, outbox_pending,
       outbox_pending_after_failed_attempt, delivery_jobs_open.

     The tolerance is max(m, ⌈10% of the baseline's 95th percentile⌉), with P14-T007's m per series: fds 16, threads 8,
     pids 8, established_in 16, established_out 16, time_wait 64, connections 4, idle_in_transaction 2, locks_waiting 4,
     outbox_pending 8, outbox_pending_after_failed_attempt 2, delivery_jobs_open 2.
   - A series missing from either window fails.
10. **no_incorrect_2xx:** 0 in every window.
11. **no_private_response_mixed** (ACL probes)
    - 1,345 probes: shard k at 5,000 + 1,000·k ms and then every 10,000 ms, cycling a foreign area read, a foreign note
      read, a foreign area update, and an anonymous area read.
    - Each row names its probe, user, peer and scheduled instant.
    - No probe is answered 2xx.
    - In every window at least 50% of that window's probes get their expected answer (404 NOT_FOUND, or 401 for the
      anonymous one).
    - Every other probe was refused explicitly or went unanswered. A wrong status is not allowed.
12. **no_acknowledged_write_lost**
    - Each shard reads back 4 setup items plus every acknowledged create and note.
    - Each read-back must return 200 and be correct, with revision ≥ expected; area A must still be at revision 1.
    - lost = 0.
13. **sessions_within_budget_and_quota** (per shard keeper)
    - ≥ 1 sign-in; ≤ 14 sign-ins in any sliding hour.
    - Successful refresh or sign-in gaps ≤ 180 s, through to the window end.
    - 0 failed passes; the keeper stopped.
    - Each user's writes, relations and foreign-PUT probes come to ≤ 40 in any 60 s, by scheduled instant.
    - 40 setup items, all correct.
14. **cleanup_zero_release_and_containers_unchanged**
    - Cleanup before and after succeeded and left 0 rows in every class.
    - Deleted rows ≥ acknowledged creates and notes + 40.
    - Release and container set identical before and after.
15. **geography_minimums:** ≥ 20 tile cities, ≥ 10 route cities, ≥ 10 search places, and every postal circle in the
    pinned source (D25).

The run passes only if all 15 gates hold. If any gate fails, the row is recorded as `failed_on_staging` with the failing
gates named.
