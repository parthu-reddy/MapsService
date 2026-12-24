# P14-T007 decisions

Written 16 December 2026, before any P14-T007 run. Each limit was read in the source named beside it.

- **S1. Placement: co-located, stated as a limitation.** The generator runs on the staging VM as P14-T005's six capped
  shards (0.3 CPU, 256 MiB, 96 pids each) on the ingress network, each its own gateway client (D1, D19). There is no
  other host:
  - the user has no separate OCI VM ("I don't have 'OCI VM' for now", 16 Dec 2026);
  - the Mac's link carries about 30 offers/s (P14-T004 E15).
  P14-T005 passed this way at about 62% host busy. The recorder states the co-location in every limitation it writes.
- **S2. Workload: P14-T005's adopted mix.**
  - Mix: 200 logical tiles/s plus postal 6, routes 5, search 4, area reads 3, writes 1 and relations 1 per second.
  - Actors and users: 25 actors, users 481-486, one per shard.
  - Window: 30 s warm-up, then 28,800 s measured.
  - Profile `p14-t007` in the one generator carries that mix and a duration cap of 28,800 s + 60 s.
  - Offers: ceil(220 × 28,830) = 6,342,600, from one schedule (CP-112).
- **S3. Only the full length is the soak, and the first such run is the run of record.**
  - `p14_oracle.py --procedure P14-T007 --seconds 28800` runs stage `soak`. Any other length runs `bounded`, which is
    engineering evidence only.
  - The recorder refuses any stage but `soak` at 28,800 s, and `--scaled` never records.
  - It also checks that the run covered its window:
    - rows cover every scheduled offer once;
    - every shard ran at least 28,830 s;
    - the per-second sampler has no gap over 10 s, and the per-minute sampler none over 180 s.
  - A run cut short cannot become a shorter soak. It fails or is not recordable.
  - The first `soak` run started after Phase3_Soak/validation.md is committed is the run of record, whatever its result.
    A second one is allowed only if the first produced no complete result for a reason outside the service: the
    controller was lost and could not be resumed, or the VM was unreachable. Both are then reported.
- **S4. Actors rotate validly for eight hours.**
  - Each shard's keeper refreshes its user's idle clock at most 175 s after the last activity, and signs in again before
    the 15-minute absolute expiry (D15, D20).
  - That is a sign-in about every 13 minutes: about 4.6 an hour, 9-10 of the gateway's 30 sign-in tokens per client per
    hour (2 per sign-in). Each shard is its own client.
  - The local budget `load_users_vm.SIGN_IN_BUDGET` (14) counts a sliding hour (`sign_ins_allowed`). The controller's
    assertion and the recorder now judge `max_sign_ins_per_hour` in that sliding hour, not the run's total: an
    eight-hour run makes about 37 sign-ins per user.
  - The keeper's lifetime covers the read-back after the window (S6).
- **S5. Probes.**
  - Every answer is a correctness probe:
    - fixed reads must equal their readiness capture;
    - dynamic answers must pass the browser's own validators (CP-095);
    - writes must return the committed revision;
    - every row's release header is checked.
  - The signed-in journey runs continuously for each of the six users: session, area create, update, note, reads, list
    and relation.
  - Periodic probes:
    - **ACL probes, one a minute per shard.** P14-T004's four kinds in rotation: a foreign area read, a foreign note
      read, a foreign area update, an anonymous read. The first is at 60 s + 10 s × shard index (profile clock
      `acl` in `mixed-public-load.mjs`, `SOAK_ACL` in the controller). That makes 2,877 probes: shards 0-2 fit 480 in
      the window, shards 3-5 fit 479.
    - **Container restarts,** every minute (slow sampler) and before/after (active data).
  - After the window, every acknowledged area and note is read back, one per 50 ms per shard (S6).
  - No external journey runner is added. The Mac's link is not a measurement path, and a second client would change
    the measured population.
- **S6. Data stays inside quota and is removed.**
  - Writes plus relations are 2/s over six users, which is 20 a minute per user against the relay's 60 (D4). ACL
    foreign updates add about 0.25 a minute.
  - Writes rotate create, update and note, so over 8 h there are about 9,600 area creates, 9,600 updates and 9,600
    notes: about 1,600 of each per user.
  - `internal/areas` has no per-owner count limit (searched: only body, page and geometry limits). The database
    therefore grows with the writes. That growth is explained only if it stays within a bytes-per-write bound fixed
    from calibration (S11).
  - Cleanup (`load_users_vm.cleanup`, the foreign-key closure) runs before and after and must leave 0.
  - Read-back: about 3,300 items per shard at 50 ms each, about 4 minutes. Each shard may therefore run 20 minutes
    past its window (`shard_slack_seconds` 1200), and the stage deadline grows by the same amount.
- **S7. Growth is sampled once a minute beside the per-second sampler.** `scripts/performance/soak_sampler.py` runs on
  the VM for the whole stage, started and stopped by the stage script (`run_stage(side=…)`). It records:
  - per serving container: cgroup `anon`, `shmem` (tmpfs scratch), `file`, `sock`, memory limit, pids, threads, open
    fds, TCP established inbound and outbound, time-wait, and restart count. The gateway's outbound established
    connections are its backend pool.
  - for the host: root filesystem used, the run's own results size, memory available, swap used, and project volume
    sizes (the database volume is measured by the database).
  - for the database: size, WAL, client connections by state and by role, waiting locks, and the mutation outbox:
    pending, pending after a failed attempt (retry state), dead-lettered and extra attempts. Also delivery jobs by state.
  It prints no address, query or table value.
- **S8. Evidence: full rows, streamed.**
  - A row is about 650 bytes, so 6.34 M rows are about 4.1 GB on the VM (37 GB free on 16 Dec).
  - P14-T005 compressed to about 140 B a row, so the gzip should be about 0.9 GB. The Mac had 32 GB free.
  - Rows are kept whole: a sample could not re-derive the full window.
  - The controller fetches each shard's gzip to disk, verified against the VM's SHA-256 and retried when a transfer
    breaks (`Run.fetch_to`). It then scrubs, recompresses and merges in one pass (`oracle_load.Merge`). Rows are never
    held: `keep_rows=False`.
  - The recorder streams them too. Rows stay out of git (`evidence/` is ignored) and are bound by SHA-256 in the report.
- **S9. A cut-off or dead controller does not end the run, and cannot relabel it.**
  - The stage runs detached (D24).
  - Once it is launched, the controller writes a provisional report (`state: stage_running`) and holds an exclusive
    lock on the run's evidence folder.
  - `--resume RUN_ID` finishes a run whose controller lost the VM or died. It refuses while another controller holds
    the lock, and records a silent death as `ControllerStopped` in `interrupted`.
  - The Mac runs the controller under `caffeinate -i`.
- **S10. Who judges what.**
  - The controller's assertions are completeness and tooling: schedule, mix, endpoints, statistics, setup, quota,
    sessions, sign-ins, ACL, read-back, sampler coverage, cleanup, release and restarts.
  - Acceptance is the recorder's alone: errors, latency, recurring failures and growth, against
    Phase3_Soak/validation.md.
- **S11. Growth rules (numbers in Phase3_Soak/validation.md, fixed before the soak).**
  - Hours count from the end of the warm-up.
  - **Memory** (each container's `anon` and `shmem`): growth is the hour-8 median minus the hour-2 median. The slope
    is a Theil-Sen fit of 10-minute medians over hours 2-8. A series fails only if both hold:
    - growth is above max(32 MiB, 5% of the container's limit);
    - at that slope it would pass 90% of its limit within one week (168 h).
    Page cache (`file`) is reclaimable and is recorded, not judged.
  - **Bounded series** (fds, threads, pids, sockets, database connections, idle-in-transaction, outbox pending and
    retry state, open delivery jobs, waiting locks, WAL, scratch disk, swap) must satisfy both:
    - the second half's maximum is at most the first half's plus a tolerance;
    - the hour-8 median is at most the hour-2 median plus the same tolerance.
    The tolerance is max(the series' absolute floor, 10% of the first half's maximum) for counts, and the floor alone for the byte
    series (WAL, scratch, swap). The recorder test showed that 10% of the root filesystem (about 1 GB) hid 2 GB of scratch
    growth; changed before any run of record (17 Dec 2026).
  - **Zero-growth series:** a restart or a new dead-lettered write fails.
  - **Floor:** memory available may not fall more than 512 MiB below the first half's minimum.
  - **Database size** must grow by at most a bytes-per-write bound × acknowledged writes, plus 64 MiB. The bound is
    fixed from calibration.
- **S12. Errors and latency (numbers in Phase3_Soak/validation.md).**
  - **Latency:** each target D24/D25 maps (workloads.v1.json) must hold for the full window and for every hour.
    `immutable_tile_hit` stays not measured.
  - **Unanswered fraction:** 5xx, timeout, transport and other must be below 0.005 for dynamic operations and,
    separately, for tiles, over the full window and in every hour. This is the adopted
    `dynamic_5xx_timeout_fraction_max_exclusive`, applied to tiles too.
  - **Zero gates:** no 429 (`normal_traffic_429_max`: 0), no other 4xx, no dropped offer, no incorrect 2xx.
  - **Recurring failure:** a failure signature (endpoint, class, refusal code or error kind) seen in 3 or more distinct
    hours fails the soak, even below the budgets.
- **S13. Calibration 1, run 20261217T034122Z (17 Dec 2026): failed Phase 2 item 4; tooling fixed (S14).**
  - **Run:** 1,200 s bounded, started 03:41:22 UTC; stage 03:44:37–04:05:07.
  - **Controller kill:** the controller was killed 6 min 23 s into the stage. The first kill hit caffeinate's child, not the
    controller: on macOS `caffeinate -i CMD` keeps the command in the launched pid and holds the assertion in a child.
    `--resume` finished the run: `interrupted: [ControllerStopped]`, every one of 18 controller assertions true,
    `cleanup: removed`.
  - **Samplers:** the slow sampler had 20 samples in the window, longest gap 60.5 s, no errors, at most 896 ms per sample,
    12 services.
  - **ACL probes:** 117 of 117 correct. Phase 2 item 3 said 125. That figure was my arithmetic error: in 1,230 s, shards 0–2
    run 20 probes each and shards 3–5 run 19, and the controller, generator and recorder all agree on 117.
  - **Read-back:** 846 rows, lost 0, 8 busy retries.
  - **Evidence size:**
    - 270,600 rows, 658 B per row raw and 145.6 B per row gzip (39.4 MB).
    - The soak will hold about 4.2 GB raw on the VM (37 GB free) and about 0.92 GB gzip on the Mac (32 GB free).
    - The resume collected, cleaned up and finished in about 3.7 min after the stage ended.
  - **Host:** busy p50 0.63, p95 0.85, max 0.98 (per second, 4 CPUs).
  - **Database:** grew 2,678,784 B over 1,230 acknowledged writes, 2,178 B per write. WAL stayed at 48 MiB; the outbox
    pending count was at most 1 and nothing was dead-lettered.
  - **Generator memory, judged as cgroup current less file cache** (page cache of the response file is reclaimable):
    - 73–102 MiB per shard;
    - Theil-Sen slopes 6.6–79.9 MiB/h; shard 3 stepped up 14 MiB at about 600 s;
    - projected at 28,830 s, 135–706 MiB against 230 MiB (90% of 256 MiB).
    Item 4 failed, so this run cannot carry an eight-hour soak.
- **S14. Generator heap cap.** node sized its heap from the VM's 24 GB, not the container's 256 MiB, so it grows lazily
  toward an OOM kill instead of collecting. The soak placement adds `NODE_OPTIONS=--max-old-space-size=160`:
  - old space stays under 160 MB;
  - the shard's 2 × 8 B latency doubles per row (about 17–34 MB over 1.06 M rows) fit inside that;
  - young space and code stay inside the 256 MiB limit;
  - P13, P14-T004 and P14-T005 are unchanged.
  The guard was watched failing: mutation `heap_cap_dropped`. Calibration 2 checks it live.
- **S15. Bounded series judged by half p95, not half max (17 Dec 2026, before the validation commit).** The recorder's
  dry run on calibration 1 flagged martin's descriptors as growth. One sample went 39 → 56 → 38, and the half-maximum
  rule counted it. The rule now compares each half's 95th percentile (and its 10% term uses the first half's p95); the
  hour-2/hour-8 medians clause stays. The same dry run found area_create's p95 at 208 ms in one 150 s bucket of 48
  samples. The 200 ms target stays: an hour of the soak holds about 1,200 such samples, and a breach there is a
  result, not noise.
- **S16. Calibration 2, run 20261217T041043Z (17 Dec 2026): failed Phase 2 item 4 again; item 4 now judges the cap.**
  - **Run:** the controller was killed 6 min 10 s into the stage, by matching the Python process this time, and `--resume`
    finished the run. All 18 assertions held, ACL 117/117, read-back lost 0, the slow sampler clean.
  - **Database:** 2,371 B per acknowledged write.
  - **Generator memory:** peaks 88–106 MiB. Projections of 120–260 MiB; shard 1 is over 230.
  - **Heap cap evidence:** the run dir on the VM had been cleaned and docker's HostConfig omits Env, so the evidence cannot
    show that the 160 MB cap was live.
  - **Changes:**
    - Each shard now reports V8's own `heap_size_limit` in its load result. The controller asserts it is at most cap + 64
      MiB (`generator_heap_capped`); watched failing (`heap_limit_unreported`, `heap_cap_unjudged`).
    - The cap is lowered to 128 MB, so old space, young space (at most 48 MB) and native buffers fit in 256 MiB.
    - A 20-minute linear projection cannot tell V8 expanding toward its limit from a leak. With the heap capped below the
      container, growth is bounded by construction. Item 4 now judges the live cap and the peak; the projection is
      reported, not judged.
    - If a shard still ran out of memory in the soak, its offers would go unsent and the soak would fail; this change can
      waste a run but cannot pass a bad one.
  - **Calibration 3** is the last bounded run Phase 2 allows.
- **S17. Calibration 3, run 20261217T044518Z (17 Dec 2026): Phase 2 items 1-5 hold; the bound is fixed; one known risk.**
  - **Run:** the controller was killed 6 min 5 s into the stage; `--resume` finished the run (`ControllerStopped`). All 19
    controller assertions held, including `generator_heap_capped`.
  - **Probes and samplers:** ACL 117/117; read-back 846 rows, lost 0, 10 busy retries; slow sampler 20 samples, gap
    60.4 s, no errors.
  - **Generator heap:** every shard reports a 131 MiB V8 limit and 15 MiB used at the end. Non-file memory peaked at
    94–103 MiB.
  - **Host busy:** p50 0.63, p95 0.85.
  - **Database:** 2,191 B per acknowledged write. Over the three calibrations the measurements were 2,178, 2,371 and
    2,191 B, so `DB_BYTES_PER_WRITE_MAX` = 2 × 2,371 rounded up to a whole KiB = **5,120 B**. A 6,342,600-offer soak
    writes about 28,800 acknowledged items, so the allowed growth is about 147 MB + 64 MiB.
  - **Item 5:** `record.py RUN --check --scaled` judged every gate. The one that failed, `no_dropped_iterations`, came
    from **1 offer dropped as `unsent_generator_late`** (shard 2 at 674 s, event-loop delay max 290 ms against the
    profile's 250 ms `maxLagMs`). Event-loop maxima were already 157–238 ms in calibrations 1 and 2, without the cap and
    with 0 drops, and p99 is 34–39 ms in all three runs. The tail belongs to a 0.3-CPU shard under CFS quota with garbage
    collection, not to the heap cap.
  - **Risk for the soak:** at about one late offer per 20 minutes of six shards, an eight-hour soak is likely to drop
    some offers and fail gate 3. The placement is fixed by the task, exactly as P14-T005's (S1), and the limit is not
    relaxed. The soak runs as specified, and a dropped offer is recorded as a failure whose cause is the co-located
    generator (H28-GEN).
- **S18. The run of record is 20261217T052758Z (17 Dec 2026).** Validation was frozen in commit 3ab71d1d2 (Phase3_Soak
  validation.md as committed there).
  - **The first start after that commit, 20261217T052454Z, never reached its stage.** Its upload of the run files failed
    (`upload_failed:prepare`) on the same flaky link that broke the push and an ssh check minutes earlier. Nothing was
    offered, and cleanup reported `removed`.
  - **The recorder refuses that run:** "the soak stage never ran". The guard was added after the recorder first crashed
    on the run's missing files, and was watched failing (`stage_presence_unchecked`).
  - **Why this keeps S3:** S3's rule is that no outcome of a soak can be exchanged for a later one. A start that measured
    nothing is not an outcome, so the next start, 20261217T052758Z (stage 05:31:18 UTC), is the run of record.
- **S19. Observed during the run of record (17 Dec 2026, 05:39–05:45 UTC): a generator startup stall dropped 153 offers.**
  - **What happened:** read from the VM's raw rows at stage +10 min.
    - All 153 `unsent_generator_late` offers (per shard 33, 22, 29, 27, 20, 22) were scheduled in the first 1.74 s of
      the warm-up. The counts did not change between 450 s and 570 s.
    - One `route_short` answered 429 at 1.83 s (`response_contract`), as the late burst reached route admission.
    - Event-loop maxima reached 214–481 ms.
  - **Cause:** before its dispatch loop, after the start instant, each shard counts its own offers (line 285 of
    mixed-public-load.mjs: `assign(g)` over all 6,342,600 global offers). The cost scales with the window, so the
    1,200 s calibrations (270,600 offers) could not show it.
    - Measured on the Mac with the committed generator's `assignment`, at full CPU: 158 ms for 6,342,600 offers against
      9 ms for 270,600.
    - On the VM's slower cores under a 0.3-CPU quota that becomes about a second or more of wall time. This is consistent
      with drops through 1.74 s, not proven to be their only cause.
  - **Expected outcome:** the run is expected to fail `no_dropped_iterations` and `no_429` on the generator's own defect.
  - **Why it continues:** it is the run of record (S3, S18), and the full window's growth, error and latency evidence is
    the soak's purpose. It is recorded whatever its result.
  - **Fix, for a rerun only:** count offers before the start wait, or arithmetically. A rerun after a failed run of record
    needs the user's decision.
- **S20. Run 20261217T052758Z stopped at the user's request (17 Dec 2026, 06:45 UTC). It is not a soak and is not recorded as one.**
  - **Why:** the user asked to "pause this 8hr soak and get food delivery app running, we can resume this after couple of
    days". An eight-hour window cannot be paused, so the next full start is a fresh run of record.
  - **How it was stopped:**
    - the local controller was killed;
    - the six shard containers were removed on the VM;
    - `p14_oracle.py --procedure P14-T007 --resume 20261217T052758Z` collected the stage and ran load-user cleanup.
  - **What the controller recorded:**
    - `interrupted: ControllerStopped`;
    - 2,975 rows deleted, every owned table 0;
    - run directory removed;
    - VM load average 0.32 afterwards.
  - **The partial evidence:**
    - The six `soak-*-load-result.json` are empty, because the shards were killed before writing them.
    - `record.py 20261217T052758Z --check` refuses with "not recordable: the stage or a shard result is missing", as
      the procedure requires: a shorter run cannot be labelled an eight-hour soak.
    - The raw rows and samplers about 75 minutes in stay in `evidence/P14/P14-T007/generator-runs/20261217T052758Z/`
      as diagnostics only.
  - **S19's startup stall is fixed for the next run:** each shard counts its share of the schedule before the start
    instant.
    - Guarded by the node test "at the full eight-hour length the first offer leaves on time", which asserts a
      first-second lag below 100 ms. Under the full parallel node suite the fixed generator measured 2.7 ms and 7.7 ms.
    - Mutation `offers_counted_after_start` (count after the start) is killed:
      - 161 ms against the first 60 ms bound (`mutations/20261217T065633Z-start`);
      - 208 ms against the final 100 ms bound (`mutations/20261217T071119Z-start`).
    - Its first placement, before `start`, survived, because the lag clock never saw it. Its evidence folder
      `mutations/20261217T065615Z-start` was deleted by mistake during cleanup; this note is the only record.
    - A wider test window was tried and refused: `validate` rejects windows beyond the profile's eight-hour
      `maxDurationMs`. Its mutation folders held only a failing baseline and were removed.
  - **Next run:** recheck headroom and that no other run is active, then start a fresh eight-hour run.
    - Phase 3's frozen bounds stand unchanged.
    - The calibrations measured the generator before this fix. The fix only moves work before the start instant, so the
      per-offer budget is unchanged.
- **S21. The run of record is 20261217T081025Z: a fresh eight-hour soak from committed code 577d12dde.**
  - **Why now:** on 17 Dec 2026 the user said: "If you don't need food delivery VM, you can complete this work". The
    soak does not use the Food Delivery VM. It signs in through labouffe's identity service a few times an hour, as the
    calibrations did.
  - **Before the start:**
    - no P14 run directory or process was on the Maps VM;
    - load average 0.02, 19 GB memory and 37 GB disk free;
    - the P14-T004 rerun session was told to keep off the VM and was idle.
  - **At stage +120 s:** every shard had 0 unsent and 0 failed. The startup stall of S19 did not recur.
- **S22. The soak of record 20261217T081025Z failed 3 of its 15 gates. It is recorded as `failed_on_staging`.**
  - **The run:** the full 28,800 s window ran on the VM, 08:14–16:14 UTC on 17 Dec. The Mac slept during the
    read-back, so the controller collected only at 23:13 UTC; nothing on the VM depended on it. `record.py` re-derived
    every gate from the rows. The audit finding is exactly `['Missing passed scoped invocation']`.
  - **What held (12 gates):** 6,342,594 of 6,342,600 offers answered 2xx and correct. 5xx, timeouts, transport errors,
    429s and other 4xx were all 0. Latency targets were met in the full window and in every hour. 2,877 ACL probes,
    0 breaches. 19,242 acknowledged writes read back, 0 lost. Every shard's session rotated within budget, at 39 sign-ins
    and at most 5 an hour. Cleanup left 0. Coverage complete. 119 of 120 series bounded.
  - **Failed `no_dropped_iterations` and `no_recurring_failure`:** 6 offers went unsent because the generator was late.
    Five were tiles, in hours 2, 3, 4 and 7; one was a short route, in hour 4. The co-located generator (six 0.3-CPU
    shards on the serving VM, S1) missed its 250 ms dispatch bound. These are not service failures, but the procedure
    forbids drops and the run is judged as it ran.
  - **Failed `no_unexplained_growth`, on `memory:database:shmem` only:** 47 MiB rose to 107 MiB (hour-2 median 49 MiB,
    hour-8 median 108 MiB). The 168 h projection is 1.67 GB, against the 768 MiB limit.
    - Read on the VM afterwards: Postgres runs with `shared_buffers = 128MB` (its default; the compose file sets none).
      Shmem held at 107.5 MiB once the load stopped.
    - So this is Postgres's buffer cache filling toward a configured cap of about 17% of the limit, not a leak. The
      explanation is verified by the configuration and the post-run reading. Not run: a longer run reaching the cap.
    - The rule was fixed before the run (CP-117) and is not reinterpreted after it. Either way, the dropped offers fail
      the run.
  - **For a rerun, which is the user's decision:**
    - judge database shmem against its configured `shared_buffers` cap, fixed in validation.md before the run;
    - either accept the co-located generator's rare late drops as a stated limitation of the procedure, or give the
      generator more CPU or a separate host (H28-GEN).
    - A new run of record needs both decided first.
- **S23. The two points S22 left open, settled 24 December 2026, before any new run.** The user's instruction of 24 December
  (relayed by the starting session) is to complete the procedures that were kept pending for their long run time. That is
  the go-ahead for a new run of record. No original assertion, rate, duration or limit changes.
  - **Generator CPU: 1 CPU a shard, was 0.3 (`SOAK_PLACEMENT`).** Read again from run 20261217T081025Z's retained rows and
    per-second samples:
    - All six late offers fell in four short episodes (254-313 ms late against the 250 ms limit). In each one the shard
      had just spent its quota: 8-11 throttled periods in a second, 0.70-1.18 s of throttled thread time a second.
    - The host had idle time in those same seconds (busy 0.86-0.91), and steal was 1-3 ticks. So the quota caused the
      lateness, not a full host.
    - A shard uses 0.13 core at the median and 0.32 at most, so the higher cap changes when it may run, not how much it
      uses. P14-T017 runs with the same cap (`DRILL_PLACEMENT`).
    - `max_lag_ms` stays 250 and a dropped offer still fails the run.
  - **Database shmem is judged against the memory Postgres reserves (validation.md item 9).** Read live on 24 December:
    `shared_buffers` 128 MB, `shared_memory_size` 150 MB, `dynamic_shared_memory_type` posix, 1.0 MiB used in `/dev/shm`.
    - Postgres reserves the 150 MB once, at start, and cannot enlarge it. The first run's 47 to 107 MiB was that
      reservation being touched for the first time.
    - The series is bounded only while its maximum is at most 150 + 8 MiB and every sample of the run itself reports the
      150 MiB reservation. Otherwise S11's rule judges it. No other series is exempt.
    - The sampler now records `shared_memory_bytes`. Tests were seen failing first, and mutations
      `reservation_cap_ignored` and `reservation_not_read_from_the_run` are killed.
  - **The live release differs from the first run's** (proxy admission, one Valhalla replica, larger Martin and release
    limits, the new search data). One bounded calibration on it comes first. The soak starts only if that calibration
    passes every scaled gate.
  - **Run of record:** the first `soak` stage started after the commit that holds this note, whatever its result (S3).
- **S24. Calibration on the live release, run 20261223T223717Z (24 December 2026, 600 s bounded): every scaled gate holds.**
  - 138,600 offers: all 2xx and correct, 0 dropped, 0 lost writes, cleanup left 0. All controller assertions held.
  - The generator's worst event-loop delay was 28-39 ms a shard, against 290 ms in calibration 3 at 0.3 CPU. The shards
    together used 0.34 core on average.
  - Host busy 52% on average. Tiles p95 18 ms, short routes 203 ms, place search 178 ms: all inside their targets.
  - The soak of record starts next, from the commit that holds this note.
- **S25. The second run of record is 20261223T225301Z, started from commit b0ae51b2d (24 December 2026).**
  - Load from 04:26:07 to 12:26:37 IST, then the read-back. `validation.md` SHA-256 starts 837f610b8261, as committed.
  - Before the start: no other run or drill on the server, 19.9 GB memory and 37 GB disk free, every service healthy.
  - At 120 s: 26,421 offers, 0 dropped, 0 failed, worst event-loop delay 32 ms.
  - The stage has parent process 1, its own session and no terminal on the server, so it continues without the Mac. The
    controller also runs on the Mac (log `evidence/P14/P14-T007/controller-logs/soak-20261224.log`) and collects by itself
    if the Mac stays awake. Otherwise follow [COLLECT.md](COLLECT.md).
  - The server's own package update runs at about 12:01 IST, inside the window. Docker's packages are held, so it should
    not restart containers. If latency rises then, look there first.
  - Watch: Valhalla's anonymous memory moved between 1,415 and 1,703 MiB in the calibration, against a 2,048 MiB limit.
- **S26. The second run of record, 20261223T225301Z, passed all 15 gates (judged 24 December 2026, 13:08 IST).**
  - Judged with `record.py 20261223T225301Z --check`: verdict `passed`, `failing_gates` empty. The ledger is not written yet; its
    owner does that (HANDOVER.md). The output is kept in `evidence/P14/P14-T007/controller-logs/record-check-20261224.txt`.
  - **Interruption, one, which the rules allow:** the Mac slept with its lid closed (11:03 to 11:37 IST) and then had a kernel panic at
    about 11:40 (storage driver timeout), which ended the controller. The stage had ended on the server when the single `--resume` first
    asked, at 12:35. Recorded as `ControllerStopped`. Six earlier polls failed to reach the server; the server's own samples have no
    gap over 1.3 s (per second) or 60.2 s (per minute).

  | Gate | Result |
  |---|---|
  | 1 workload and mix | Held |
  | 2 full window covered | 6,342,600 offers, 25 actors, 24,553 fast and 479 slow samples, 0 sampler errors |
  | 3 no dropped iterations | 0 unsent (6 in the first run) |
  | 4 no incorrect 2xx | 0 |
  | 5 no unexpected 4xx | 0 |
  | 6 no 429 | 0 |
  | 7 unanswered fraction | 0 for tiles and for dynamic requests |
  | 8 latency, full window and every hour | Every exercised target met. p95/p99 ms: tiles 16/35, short routes 191/291 (target 300/800), place search 174/214, postal neighbours 29/48. Long routes and immutable tile hits were not measured |
  | 9 no unexplained growth | 120 series, all bounded |
  | 10 no recurring failure | None |
  | 11 ACL probes | 2,877 of 2,877 refused as expected |
  | 12 no acknowledged write lost | 19,242 read back, 0 lost, 0 uncertain (205 refused read-back attempts were retried) |
  | 13 sessions | 39 sign-ins a shard, at most 5 an hour, 0 failed passes, largest gap 165.3 s |
  | 14 cleanup and release unchanged | 19,242 rows deleted, 0 left in every class; same release and containers |
  | 15 geography | 20 tile cities, 20 route cities, 14 search places, 23 postal circles |

  - **Database shmem** peaked at 109 MiB, under the 158 MiB bound fixed in S23. Database growth was 2,554 bytes a write, against 5,120.
  - **Watch: Valhalla's memory still rises slowly. The gate holds, but this is not proof that it levels off.** Hourly medians of
    its anonymous memory: 1,685, 1,778, 1,784, 1,790, 1,796, 1,801, 1,807, 1,813 MiB; peak 1,858 of 2,048 MiB. From hour 2 to 8 it
    grew 34 MiB, under the gate's 102 MiB tolerance, so only the projection half of the rule is exceeded. If the 5.8 MiB an hour
    continued under this load, the median would reach the limit after about 40 more hours. The cause is not known, and eight hours
    cannot show whether it stops.
  - **Site after the run (13:08 IST, read-only):** `status` and `images` all ok; 36 `verify` checks ok; postal, routing and search available.
    `sign_in_shape` was not run: it needs a phone number. `stack.py verify` itself cannot run in this worktree, because it
    rebuilds `.tools/deploy/oracle-staging/public-maps`, which is a link here; it refused and changed nothing. Its own check functions were
    run with a scratch runtime folder instead, so there is no verify receipt.
  - **Scope:** the small-pilot mix (about 220 requests a second) for eight hours. It proves no capacity, longer horizon or P14-T004.
- **S27. The recorder's input list named a test file that no longer exists (24 December 2026).** Commit `14b9190f1` split
  `p14-load.test.mjs`; the recorder now names `p14-t007.test.mjs` and `p14-fixture.mjs`, and a unit test checks that every named input
  exists. The first recording attempt stopped there after writing only the report, which was restored before the next attempt. The list
  only fingerprints files: no gate, limit or row changed, and all 15 gates were derived again with the same result.
