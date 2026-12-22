# P14-T006 decisions

Written 17 December 2026, before any P14-T006 run and with no contact with the staging VM (the P14-T007 soak occupied
it). Each limit below was read in the source named beside it.

- **T1. Baseline: the adopted rated workload, as P14-T005 passed it.**
  - Workload `config/operator/production-workload.v1.json` (small_pilot): 200 logical tiles/s plus 20 dynamic
    operations/s, 25 actors.
  - The mix is postal 6, routes 5, search 4, area reads 3, writes 1 and relations 1 per second.
  - P14-T005 passed this mix for 30 minutes on staging (run 20261215T104510Z) at about 62% host busy. It is the
    "baseline rated workload" the precondition names.
  - The workload file adopts no step-stress multiplier and no recovery budget (its `benchmark_protocol` lists
    `step_stress` and `recovery` without numbers). T2 and T9 fix them here.
- **T2. One stepped open-arrival schedule.** The procedure says "increase open arrival rate to saturation, hold briefly
  and return to baseline". After the 30 s warm-up:

  | Step | Seconds | Multiplier | Offers/s | Offers |
  |---|---|---|---|---|
  | warm-up | 30 | 1 | 220 | 6,600 |
  | baseline | 300 | 1 | 220 | 66,000 |
  | step 1.5x | 120 | 1.5 | 330 | 39,600 |
  | step 2x | 120 | 2 | 440 | 52,800 |
  | hold 2.5x | 180 | 2.5 | 550 | 99,000 |
  | recovery | 600 | 1 | 220 | 132,000 |

  - In all: 1,350 s and 396,000 offers. `--seconds 1320` is the measured length.
  - **Why the mix stays fixed:** every step offers the same cycle (so the same mix) at a multiple of the rate. Offer g's
    instant is piecewise: in step i, `start_i + (g − first_i) × 1000 / (220 × m_i)`. The shards still partition one
    schedule from one start instant (CP-112). The generator (`schedule()`), the controller (`offer_schedule()`) and the
    recorder each compute it, and a test compares them.
  - **Why 2.5x is saturation:**
    - P14-T005 ran this mix at 220/s with the host about 62% busy.
    - P14-T004's first bounded run (E14) offered 500/s, 425 of them tiles. The host was 94% busy, the services answered
      about 320/s at p50 near 1.3 s, and 3,552 offers waited on the generator's in-flight cap.
    - The 2.5x hold offers 550/s, 500 of them tiles. That is more than the load that saturated the host in E14.
    - The recorder also checks that saturation was reached (validation gate 3). A run that did not saturate fails; it
      cannot pass for a stress test.
  - **Why the holds are these lengths:**
    - 300 s of baseline give a reference measured on the same day and the same release.
    - The 1.5x and 2x steps are 120 s each, and the "brief" hold is 180 s: two to three minutes at each level is
      enough for queues to fill and pools to reach their limits.
    - The 600 s of recovery hold the 120 s budget (T9) plus 480 s of judged steady state.
  - **Bounded runs:** a `bounded` stage keeps the multipliers. Its step lengths are scaled to its `--seconds`, each at
    least 1 s, and the last step takes the rounding (`p14_oracle.step_plan`). Only `--seconds 1320` runs stage `stress`,
    and the generator refuses a `stress` stage whose lengths differ from its frozen profile.
- **T3. Ten shards, ten users: P14-T004's population.**
  - Placement: shards 0–9, each a capped container (0.3 CPU, 256 MiB, 96 pids) on the stack's ingress network and its
    own client of Caddy and of the gateway. Users: seeded Dev customers 481–490, one per shard (P14-T004 E5).
  - **Gateway budgets** (ApiGateway `19826b6`, `MapsGatewayFilter`; P14-T004 E4): 100 public and 30 private requests/s
    per client, in fixed one-second windows, within totals of 1,000 and 100.
    - At the 2.5x hold the public offers are 537.5/s, or 53.75/s per shard, about half the per-client limit even with
      250 ms of lag.
    - Private offers are 12.5/s in all, 1.25/s per shard.
    - With six shards, as P14-T005 had, the hold would put 89.6 public/s on each client. One late window would cross
      100, and the gateway would refuse correct work for the generator's sake, not the service's.
  - **Write quota:** at the hold, writes plus relations are 5/s over ten users, 30 a minute each. The ACL probes' foreign
    updates add 1.5 a minute. That stays under `load_users.PER_USER_WRITE_LIMIT_PER_MINUTE` (40) and the relay's 60 per
    calendar minute (`internal/identity/java_store.go` `AdmitActor`). Six users would make 50 a minute at the hold.
- **T4. Frozen safe limits of the test environment** (the precondition). Staging is driven past saturation on purpose,
  so these limits are enforced while the run is live, not only judged afterwards:
  - **Offered load:** at most 550/s, and only for the 180 s hold. That is 1.1x the 500/s P14-T004 already offered this
    VM; E14 recorded no restart, no OOM kill and no data loss.
  - **Generator caps:** 10 shards × 0.3 CPU (3.0 CPU in all), 256 MiB and 96 pids each; 64 requests in flight per
    shard (T5); a 5 s request timeout. No offer is ever retried.
  - **Gateway budgets and write quota:** per-client limits are never crossed by design (T3).
  - **A VM-side guard, `scripts/performance/stress_guard.py`,** runs beside the samplers for the whole stage. It reads
    MemAvailable and root-filesystem free space every second, and each serving container's restart count, OOM flag and
    state every 5 s. When any limit is crossed, it kills every generator container carrying the run's label and writes
    a `tripped` line. The limits:
    - MemAvailable below **2,048 MiB** (of 24 GB);
    - root free space below **5,120 MiB**;
    - any serving container restarted, OOM-killed, stopped or gone.
  - **A tripped guard fails the run** (`safety_limits_held`). It is recorded as `failed_on_staging`, with the limits
    crossed named and the evidence up to the trip, and is never rerun as if it had not happened.
- **T5. In-flight cap 64 per shard: the stack's limits meet the saturation, not the generator's.**
  - The gateway's backend pool holds 512 connections per backend host, with a 500 ms acquire timeout and a 3 s response
    timeout (ApiGateway `19826b6`, `application-maps.yml`).
  - P14-T004 kept the generator at 480 in flight, below that pool, so that the generator could not force a pool wait in a
    smoke. For a stress test that would hide the pool's behaviour. Ten shards of 64 make 640, above the pool.
  - **How the cap reads at saturation (Little's law):** at 550/s, 640 in flight is reached only when answers take more
    than about 1.16 s.
    - A stack that refuses explicitly (429 `ROUTING_BUSY` and `AREA_BUSY` with their admission slots, 429
      `ADMISSION_EXCEEDED`, `RATE_LIMITED`, `QUOTA_EXCEEDED`, 503 with a code) answers quickly, and stays under it.
    - A stack that queues fills it. The generator then records `unsent_capacity`, which fails gate 4 as work the stack
      held instead of refusing.
  - `unsent_generator_late` also fails gate 4, but it names the generator, not the stack (T12).
- **T6. Writes are read back.** After the window, each shard reads back every acknowledged area and note of its user,
  one every 100 ms (P14-T004 E8, `readbackPaceMs` 100).
  - Over the run, writes are 1,800 offers (600 creates, 600 updates, 600 notes) plus 40 setup items: about 125 reads a
    shard, about 13 s.
  - A busy refusal during read-back waits as `Retry-After` says (at most 60 a shard, E13). The default 300 s shard slack
    covers it.
  - "No acknowledged write lost" means:
    - every acknowledged area is at its acknowledged revision, or above it when an update ended unanswered;
    - every acknowledged note is at revision 1;
    - every user's area A, which only foreign PUT probes target, is at revision 1.
- **T7. Private responses are probed in every step.** P14-T004's four ACL probe kinds, in rotation, one every 10 s per
  shard. The first is at 5 s + 1 s × shard index, so there are 1,345 probes in the 1,350 s (135 for shards 0–4, 134 for shards 5–9; per step 25, 300, 120, 120, 180 and 600). The probe kinds:
  - a foreign area read, a foreign note read and a foreign area update, each expected 404 `NOT_FOUND`;
  - an anonymous read, expected 401.

  How they are judged:
  - **A breach under any load fails.** A probe answered 2xx has mixed a private response; the controller asserts there
    are none.
  - **Saturation can refuse probes.** A probe refused at saturation (429/503 with a code) or unanswered assesses nothing.
    It waits out `Retry-After` at most 4 times (E13) and is then counted as not assessed.
  - **Every step must still be assessed:** at least half of each step's probes must get their expected answer, so no step
    goes unprobed.
  - **Every signed-in read is checked too:** an area or note read must return the owner's id at the acknowledged
    revision. A 2xx that fails that check is an incorrect 2xx (gate 10).
  - **Limitation:** an area list is checked for shape and non-emptiness, not for membership. Creates still in flight have
    no id yet, so a strict "only my ids" rule would fail correct answers. Foreign data in a list is therefore detected
    only through the id-specific reads and the probes. The recorder states this.
- **T8. Samplers.**
  - The per-second sampler (`oracle_load.SAMPLER`) records host CPU and memory and per-container CPU, throttling and
    memory.
  - The slow sampler (`soak_sampler.py`) runs every **10 s** instead of the soak's 60 s. It records connections
    (established in and out, time-wait), fds, threads, pids, cgroup memory, restarts, database connections by state,
    waiting locks and the mutation outbox, so queues and connection limits can be followed across each step.
  - **20 December:** the sampler was made cheaper, because it was adding to the tail it measures. It had run during about
    9% of the baseline but 25-37% of the map requests over 100 ms in the four full runs. A sample used about 500 ms of CPU
    (measured on the VM without load), mostly Docker's container list and a new `docker exec psql` each time. It now finds
    containers by cgroup and keeps one psql session open: about 100 ms, the same fields, the same 10 s. Runs before this
    date carry the old cost, so compare their tails with later runs with care.
- **T9. Recovery budget: 120 s.**
  - After the hold returns to 1x, the stack has 120 s to recover. The rest of the recovery step (480 s, eight 60 s
    buckets) must then hold the adopted baseline (validation gates 8 and 9).
  - Why 120 s: requests time out at 5 s and the gateway's response timeout is 3 s, so work queued at the hold ends
    within seconds. TCP time-wait lingers 60 s. 120 s covers both twice over.
  - The recorder also reports the measured time to recover, as a number beside the verdict.
- **T10. Who judges what (as P14-T007 S10).**
  - **The controller** asserts completeness and tooling:
    - schedule, mix, endpoints, setup and sessions;
    - sign-ins, mean write rate, ACL completeness with no breach, and the read-back;
    - sampler coverage, the guard, cleanup, release and restarts.
  - **The recorder** (`record.py`) alone judges acceptance, re-deriving every gate of Phase3_StepStress/validation.md
    from the raw rows and samples.
- **T11. The run of record.**
  - `p14_oracle.py --procedure P14-T006 --seconds 1320` runs stage `stress`. Any other length runs `bounded`, which is
    engineering evidence only and never recorded (`record.py` refuses it; `--check --scaled` dry-runs it).
  - The first `stress` run started after Phase3_StepStress/validation.md is committed is the run of record, whatever its
    result. A second is allowed only if the first produced no complete result for a reason outside the service (the
    controller lost and could not be resumed, or the VM unreachable), as P14-T007 S3/S18. Both are then reported.
  - A tripped guard is a result (T4), not such a reason.
- **T12. Known risk, stated before any run: the generator shares the VM it saturates.**
  - As in P14-T005 and P14-T007 S1, the generator runs on the staging VM. No separate generator host exists ("I don't
    have 'OCI VM' for now", 16 Dec 2026; H28-GEN), and the Mac's link carries about 30 offers/s (P14-T004 E15).
  - At the hold each shard sends 55 offers/s. At P14-T005's 3.8 ms of CPU per request that is about 0.21 of its 0.3-CPU
    quota.
  - On a saturated host the shards may then fall behind and drop offers as `unsent_generator_late` (P14-T007 S17 saw one
    such drop in 20 minutes at 1x).
  - Such drops fail gate 4. The recorder names the generator as their cause: they are not counted as the stack's
    backpressure, and the limit is not relaxed. Every limitation the recorder writes states the co-location.
  - **Not decided here:** P14-T004 E17 ran the generator once from the Food Delivery VM, for P14-T004 only. That
    permission does not extend to this procedure, so that VM is not used.

## After calibration 1 (run 20261218T002145Z, 18 Dec 2026)

Calibration 1 failed:
- controller assertions `every_endpoint_answered` and `per_endpoint_statistics`;
- recorder gates `backpressure_explicit`, `baseline_within_adopted_targets`, `latency_recovered_within_budget`,
  `no_incorrect_2xx`, `no_offer_dropped` and `resources_recovered`.

T13–T15 fix measurement or classification, and T16 fixes the check output. T17 answers a question and changes nothing.
No bound in Phase3_StepStress/validation.md changes. Each fix has a test that failed before it and a planted defect that
the test kills.

- **T13. A write whose answer never arrived whole is uncertain (generator, every profile).**
  - **Evidence:**
    - Users 481, 485 and 489 each had one `area_update` time out with no status, at 116, 118 and 148 s.
    - All six `area_get` rows that failed their response check (status 200, steps 4–5) belong to those three users,
      after those updates. User 489's three failures returned the same body.
    - User 481's next update of that area, at 220 s, sent the old etag and got 412.
    - Read-back reported `uncertain: 3`, `lost: 0`: the server had committed all three updates.
  - **Before:** the generator marked an update uncertain only with no status or a 5xx, not a 2xx whose body timed out.
    It kept reading and updating that area at the revision and etag it had before.
  - **Now:**
    - `uncertainAfter` also marks a 2xx that was not read whole and checked.
    - `updatable` never updates an uncertain area again.
    - `areaReadOk` accepts a newer revision of an uncertain area, as read-back does, with the etag naming the revision
      returned.
  - **Tests and defects:**
    - The node test "an update whose 200 body never arrives" reproduces the 412 when either old line is restored.
    - The helper test covers each status.
    - Five planted defects are killed.
  - Pitfall CP-121.
- **T14. Unsent signed-in offers are counted per kind, not judged as endpoints (controller).**
  - **Evidence:** the stage's endpoints held `area_read` (266 offered, all unsent) and `write` (92, all unsent). A
    signed-in offer picks its endpoint only when it is sent, so an unsent one carries its kind.
  - **Now:** `UNSENT_LABELS` (`area_read`, `write`) are left out of `every_endpoint_answered` and
    `per_endpoint_statistics`. Each label must hold unsent rows only, or `every_endpoint_answered` fails.
  - `relation` is its own endpoint: its 88 unsent rows stay on it, beside 296 sent.
  - P14-T004's class counts still read every row, labels included.
  - The recorder's per-endpoint rows and the controller's report keep the labels, so the unsent count per kind stays
    visible.
- **T15. A 2xx whose body did not arrive within 5 s is a timeout (T006 recorder only).**
  - **Evidence:** 400 rows had status 200 and `error_kind: timeout`, all at the 1.5x to 2.5x steps: map 397,
    area_list 1, postal_neighbours 1, search_poi 1. `outcome()` counted each as `incorrect_2xx`, but no answer was
    ever judged.
  - **Now:** `answer_class` makes such a row a `timeout`. Its outcome is unexplained, so it counts against the error
    fraction of gates 5, 6 and 8 rather than being hidden. The per-endpoint and total counts use the answer class.
  - **Unchanged:**
    - each endpoint's `classes` keep the wire class, which the controller's counts are compared against;
    - `RATED.status_class` is untouched, since P14-T005's re-derivation depends on it.
  - **On calibration 1:** 2xx goes from 64,215 to 63,815 and timeouts from 2,473 to 2,873. `no_incorrect_2xx` still
    fails on the six T13 reads; the generator fix keeps them out of later runs.
- **T16. The baseline was over its targets, not empty (check output only).**
  - **Evidence:** `summary_of` printed no `baseline_latency`, so the field looked empty. Re-derived from the rows, all 12
    mapped endpoints were measured. Three missed their targets at 1x:
    - map: p95 121.5 ms against 100, and p99 259 ms against 250;
    - postal_neighbours: p99 285 ms against 250;
    - search_poi: p95 445 ms against 400.
  - **Comparison:** P14-T005's rated run had map p95 65.8 ms and the P14-T007 soak 70.5 ms, at the same rate with six
    shards. Host busy was 73% at this baseline and 66% over the soak.
  - **Why this run may differ:** the calibration's baseline is 60 s straight after the warm-up, and this procedure runs
    ten shards. Neither is shown to be the cause.
  - It stays a finding. The check summary now prints the values every latency and correctness gate judged:
    `baseline_latency` and `recovered_latency`, each with its target and verdict, and `incorrect_2xx` by endpoint
    (pitfall CP-122).
- **T17. The in-flight cap does not stop the procedure reaching service saturation; it is not raised.**
  - **The cap:** 64 per shard, 640 in all. It binds once a shard's mean latency exceeds 64 ÷ its rate: 1.94 s at 1.5x
    (33 offers/s a shard) and 1.16 s at the hold (55/s).

    | step | offered/s | correct/s | unsent | timeouts | mean latency | host busy | service CPU |
    |---|---|---|---|---|---|---|---|
    | baseline | 220 | 220 | 0 | 0 | 30 ms | 73.2% | 2.61 |
    | 1.5x | 330 | 310 | 275 | 79 | 1,481 ms | 98.8% | 3.65 |
    | 2x | 440 | 238 | 4,283 | 415 | 2,558 ms | 90.0% | 3.27 |
    | 2.5x hold | 550 | 124 | 13,194 | 1,979 | 3,371 ms | 73.3% | 2.59 |

    Service CPU is in CPUs and includes the ten generator shards.
  - **Saturation came before the cap bound:** the host was 98.8% busy at 1.5x, and latency there was already 50 times
    the baseline's.
  - **The hold collapsed:** correct answers fell to 124/s, below the baseline's 220/s. Host busy fell back to 73%, with
    iowait at 4.2% and steal at 3.0%, and the services used less CPU than at 1.5x.
  - **The equal busy figures are a coincidence:** the baseline's 73% is the normal 1x load (the soak's was 66% with six
    shards), and the hold's 73% is the collapse.
  - **The generators were not the limit:** each used about 0.1 CPU (30 CPU-s in 297 s), with an event-loop utilisation
    of 0.17.
  - **Why the cap stays:** raising it would queue more requests behind a collapsed stack, beyond the gateway's
    512-connection pool (T3), and turn unsent offers into timeouts. Goodput would not rise, and the risk to the VM the
    generator shares would. The unsent offers follow from the stack answering slowly instead of refusing early: only 29
    named 429s in the whole run. Gate 4 (`no_offer_dropped`) and gate 5 (`backpressure_explicit`) keep them as findings.

Pitfalls applied: CP-095, CP-110, CP-112, CP-113, CP-114, CP-115, CP-117, CP-118, CP-119, CP-121, CP-122.
- **T18. The step-stress run of record 20261218T010130Z failed 4 of its 15 gates. It is recorded as `failed_on_staging`.**
  - **Run:** 1,320 s from main e75d43754, started 01:01 UTC on 18 Dec 2026. 396,000 offers in ten shards:
    1x, 1.5x, 2x, a 2.5x hold, then 600 s back at 1x.
    - The guard stayed armed on 13 services, never tripped, and stopped cleanly.
    - Cleanup deleted 896 rows and left 0.
  - **Held (11 gates):** the 1x baseline met every adopted target, saturation was reached in the hold, limits stayed
    bounded, and there were no incorrect 2xx. ACL: 1,345 probes, 0 breaches. Read-back: 880 rows, 0 lost (17
    uncertain). Sessions within budget, coverage complete, geography met.
  - **Failed (4 gates), all behaviour of the stack under overload:**
    - `backpressure_explicit`: overload shows up as 16,913 timeouts against 125 named 429s;
    - `no_offer_dropped`: 87,685 offers were refused at the generator's in-flight cap, because answers slowed instead
      of being refused early. None was `unsent_generator_late`;
    - `latency_recovered_within_budget`: answers returned to normal 420 s into the recovery, against a 120 s budget, and
      some endpoints were still slow (area_list p95 162 ms, against an allowed 152);
    - `resources_recovered`: by the end, the gateway's outbound connections (45 at baseline, 442 under stress, 333
      late) and the public service's inbound connections and fds had not returned to baseline.
  - **Controller assertion `soak_samples_complete` was false.** That is the controller's own count, not the verdict.
    It demands `seconds // 10 - 1` = 131 ten-second samples, while the sampler's period drifts to about 10.2 s and took
    129 (max gap 10.5 s). The recorder counts 132 in its window and judges coverage complete. Follow-up: the controller
    should judge the gap and its own window edges, as the recorder does.
  - **Audit:** the receipt gives exactly `['Missing passed scoped invocation']`.

## Load shedding after the run of record (18 Dec 2026)

- **T19. The overload collapse has three causes in the stack. Each is fixed, and no bound in validation.md changes.**
  - **Proxy memory (the collapse):**
    - From 1.5x onwards Caddy held about 650 connections and reached its 160 MiB limit: 167 MiB current, 127 MiB anon
      plus up to 54 MiB of socket buffers.
    - The kernel swapped it (host swap 9 → 60 MiB). Its major faults went from about 0/s at baseline to 52, 205 and
      264/s at 1.5x, 2x and the hold, and back to 0 in recovery. Caddy logged about 5,500 responses aborted mid-body
      after 5–10 s.
    - Completed answers of every endpoint waited 1.3–2 s for headers, the cheap postal lookups as well. Goodput fell to
      124/s while the host sat 18% idle. No other container exceeded its limit.
    - Fix: the proxy gets a 384 MiB limit and `GOMEMLIMIT=256MiB` (pitfall CP-123).
  - **No admission on the tile path (91% of the mix):**
    - `public` had no in-flight bound. Its Martin client allowed 16 connections and a 4 s timeout, so excess tiles
      queued instead of being refused. 16,913 timeouts were met by only 125 named 429s, all from other endpoints.
    - Fix: 32 active Martin reads, 32 queued for at most 200 ms, then 503 `TILE_BUSY` with `Retry-After: 1`. The Martin
      pool now equals the active bound, and a 10 s summary record is logged (TELEMETRY.md).
  - **Gateway pool never shrank (resources_recovered):**
    - Spring Cloud Gateway 5.1.0 leases FIFO with no idle limit, so 1x traffic kept all 333 connections busy in late
      recovery. This also kept public's inbound connections (294) and fds, and release's (26), inflated.
    - Fix: ApiGateway `19f5a391`, PR #11: LIFO leasing, a 5 s idle limit and a 2 s eviction pass.
  - **Tests:** each change has a test that failed when its defect was planted:
    - public admission: 14/14 killed;
    - proxy limits: 3/3;
    - gateway pool: 3/3.
  - **Evidence:** evidence/P14/P14-T006/mutations/load-shedding-*.
  - **What these fixes do not do:** they bound and name overload; they do not raise capacity. The host was 98.8% busy
    at 1.5x. Whether the gates now hold is decided only by the rerun.

## Rerun after load shedding (18 Dec 2026)

- **T20. The rerun `20261218T045916Z` fails 4 of 15 gates. `resources_recovered` now holds; the overload is still not shed fast.**
  - **Deployed:** main `451d62bc1` (pins from publish-images run 50225030632), gateway `sha256:bd74c983…` from ApiGateway
    `19f5a391`, public `sha256:bf4d70ca…`. The running digests, the 384 MiB proxy limit and `GOMEMLIMIT=256MiB` were read
    on the VM before the runs.
  - **Calibrations (scaled, `--check --scaled`):**
    - `20261218T043850Z` ran 2 minutes after the gateway started. It failed 5 gates, with the baseline over target.
      Gateway CPU fell from 0.98 to 0.56 over the run, which is JIT warm-up.
    - `20261218T044928Z` ran with the JVM warm. Baseline host busy was back to 72% and gateway CPU to 0.48, so the
      5 s idle limit costs no measurable CPU.
  - **Command:** `caffeinate -dims python3 scripts/performance/p14_oracle.py --procedure P14-T006 --seconds 1320`. Preflight:
    0 P14 containers, 20 GB MemAvailable, 37 GB disk free. The controller exited `assertion_failed`, with cleanup ok.
  - **`record.py 20261218T045916Z --check`** (output kept as `record-check.json` in the run folder, sha256 `7ef53fda…`)
    gives verdict failed. Failing gates: backpressure_explicit, baseline_within_adopted_targets,
    latency_recovered_within_budget, no_offer_dropped.
  - **Against the run of record `20261218T010130Z`:**

    | | Run of record | Rerun |
    |---|---|---|
    | Goodput at the hold | 0.296 | 0.51 |
    | Host busy at the hold | 79% (collapse) | 99% |
    | Timeouts | 16,913 | 5,928 |
    | Unsent offers | 87,685 | 64,548 |
    | Explicit refusals (429 + 503) | 129 | 1,521 |
    | Unexplained fraction, tiles at the hold | 9.8% | 2.6% |
    | resources_recovered | failed | passed |

    The proxy took no major faults, and the gateway, public and release connections returned to baseline.
  - **New failure, baseline_within_adopted_targets:** search_poi baseline p95 was 405 ms, where the run of record had
    398 ms and passed. The host was 71% busy at baseline in both runs, so this is at the target edge, not a measured
    regression.
  - **What still fails, from the warm calibration's rows:**
    - Refusals arrive late. Median time to headers was about 1.2 s for TILE_BUSY, ROUTING_BUSY and AREA_BUSY alike, up
      to 4.3 s. Successful tiles had a median of 1,385 ms at the hold, against 7 ms at 1x.
    - Each service refuses within its own 200 ms wait. The remaining queueing is therefore in front of it: the proxy,
      edge and gateway, on a host that is 99% CPU-busy at the hold.
    - Admission inside the backends cannot make a refusal fast while that front path is starved.
    - The next lever is a bounded in-flight cap at the front door that refuses before TLS-heavy work queues. It must
      stay above the 384 in flight that P14-T005 needs. The alternative is more CPU.
  - **Not recorded in the ledger:** `record.py 20261218T045916Z` stops with `already recorded`. The P14-T006 ledger row
    already holds `failed_on_staging` from the run of record, and the recorder admits one verdict per scenario.
    - The ledger and `step-stress-recovery.json` are unchanged.
    - Recording a rerun needs a decision on the recorder's one-run rule. It must not be done by editing recorded bytes.

## Front-door admission (18 Dec 2026)

- **T21. Overload is refused at the proxy, before the gateway, with tiles 96+96 and api 48+48 at a 100 ms wait.** The plan is
  `front-door-admission/`.
  - **Code:**
    - `proxy/` is a separate Go module: Caddy at `31f9f0cb99` (pseudo-version `v2.11.8-0.20261106223313-31f9f0cb9949`),
      x/crypto v0.60.0 and x/net v0.64.0, with no go-jose/v3.
    - The handler `http.handlers.maps_admission` refuses with 503 `PROXY_TILE_BUSY` or `PROXY_API_BUSY`.
    - `deploy/Dockerfile.proxy` builds `proxy/cmd/caddy` from the verified module graph instead of the git checkout. The
      build asserts that the module is linked and that every pinned version is present.
  - **Bounds:**
    - They come from the 1x peaks swept from the response rows: P14-T005 had 48 tiles and 8 dynamic requests in flight,
      and P14-T006 had 57 and 9.
    - README.md first said 8 for P14-T006's dynamic peak. That was wrong: the warm-up peaked at 9, and the baseline
      window at 8.
    - At the rerun's hold capacity of 256 tiles a second, the longest a tile waits in the cap is (96 + 96) / 256 + 0.1 ≈
      0.85 s.
  - **Guards seen failing:**
    - module mutants: 14/14 killed (`evidence/P14/P14-T006/mutations/front-door-proxy-20261218`);
    - Caddyfile mutants: 5/5 (`front-door-caddyfile-20261218`);
    - the registry guard, against the old Dockerfile;
    - the in-image adapt check, against stock Caddy, which refuses the configuration.
  - **Constraint:** the Caddyfile and the proxy image ship together. Rolling back only the proxy image would leave a
    Caddyfile that the old image refuses (CP-124).
  - **CI:** `scripts/dev/ci.py` gains the `proxy-module` stage (`go -C proxy test -race`).

## Rerun with the front door (18 Dec 2026)

- **T22. Run `20261218T074538Z` fails 2 of 15 gates. Both are 1x latency a few milliseconds over target; overload is now
  refused fast and by name, and resources recover.**
  - **Deployed:** main `1cf2d70f2`:
    - pins from publish-images run 50245832667 on `38ac3529b`;
    - caddy `sha256:1fde238e…`, with `http.handlers.maps_admission` read back in the running proxy along with both
      Caddyfile blocks;
    - foundation-checks run 50241192603.
  - **Repo visibility:** public for the publish only, with the user's yes; private again, read back.
  - **Calibrations:**
    - `20261218T072523Z` ran on a stack that had fully restarted 10 minutes before. Every service had restarted with
      empty caches, so the warm-up gave 803 `PROXY_TILE_BUSY` and 8 `UPSTREAM_TIMEOUT`, and the 1x baseline was slow
      (host 81% busy). It failed 5 gates.
    - `20261218T073532Z` ran warm and failed 3 gates: baseline, latency_recovered and resources_recovered.
    - Both outputs are kept in their run folders (`record-check-scaled.json`, `front-door-check.json`).
  - **Run of record:** `caffeinate -dims python3 scripts/performance/p14_oracle.py --procedure P14-T006 --seconds 1320`.
    - Preflight: 0 P14 containers, 20 GB MemAvailable, 37 GB disk free.
    - `record.py 20261218T074538Z --check` gives verdict failed (`record-check.json`, sha256 `c7996d98…`). Failing gates:
      baseline_within_adopted_targets and latency_recovered_within_budget.

    | | T18 run of record `010130Z` | T20 rerun `045916Z` | T22 front door `074538Z` |
    |---|---|---|---|
    | Failing gates | 4 | 4 | 2 |
    | Timeouts | 16,913 | 5,928 | 0 |
    | Unsent offers | 87,685 | 64,548 | 0 |
    | Explicit refusals | 129 | 1,521 | 77,812 |
    | Unexplained at the hold, tiles / dynamic | 8,844 / 823 | 2,335 / 194 | 0 / 3 |
    | backpressure_explicit | fail | fail | pass |
    | no_offer_dropped | fail | fail | pass |
    | resources_recovered | fail | pass | pass |

  - **Refusal latency:** `PROXY_TILE_BUSY` headers p95 was 158, 179 and 199 ms at 1.5x, 2x and 2.5x
    (`front-door-check.json`). T20 had a median of about 1.2 s.
  - **What still fails:**
    - **Baseline (1x, before any overload):** the map p95 was 101.7 ms against the 100 ms target. T18 had 99 ms and
      passed. The host was 72% busy at 1x in every run.
    - **Recovery:** the map p95 was 111.6 ms and search_poi 427 ms, against targets of 100 ms and about 400 ms. 7 of
      10 buckets after the 120 s budget missed on map. relative_latency passes, so recovery returns to baseline.
    - What is left is the stack's 1x latency, at the edge of its targets on this host. Admission costs microseconds per
      request and is not part of it. Shedding cannot fix it; only faster serving or more CPU can.
  - **Internal checkpoint (`check_run.py`) misses, recorded as measured:**
    - 26 recovery refusals, all in the first second after the hold. These are the hold's admitted backlog, and the
      frozen gate allows them inside the 120 s budget.
    - A client-side tile in-flight peak of 274 at the hold, against a 256 margin. Client-side counts include answers
      still being read.
    - The checkpoint's margins were set before any front-door data and are left unchanged.
  - **Not in the ledger:** `record.py RUN` still refuses with `already recorded` (T20). The P14-T006 ledger row keeps
    T18's verdict until the user decides the one-verdict rule.

## Reruns may be recorded (18 Dec 2026)

- **T23. On the user's decision, a newer run's verdict supersedes a failed one. A passed verdict stays final.**
  - **record.py:**
    - `prior_attempt` admits a rerun only over `failed_on_staging`, and only for a newer run id.
    - `archive_superseded` copies the replaced `manifest.json` and `step-stress-recovery.json` unchanged to
      `evidence/P14/P14-T006/superseded/<run>/`, and checks the report against the hash its receipt recorded.
    - The ledger row keeps every earlier attempt with both hashes. The checklist and validation status name the new
      verdict and the run it superseded.
    - STATE.json keeps its `previous_state` chain.
  - **Tests:** the `Reruns` tests in `tests/performance/test_p14_t006_record.py`. Planted defects: 6/6 killed
    (`tests/performance/mutations/p14_t006_reruns.json`, `evidence/P14/P14-T006/mutations/record-reruns-20261218`).
  - **Recorded:** `record.py 20261218T074538Z` gives failed, with baseline_within_adopted_targets and
    latency_recovered_within_budget failing (T22), and supersedes `20261218T010130Z`.
    - The archived copies equal the bytes committed at HEAD (sha256 checked).
    - Ledger counts are unchanged (current_passed 485, new_passed 146, remaining 22).
- **T23 addendum (relayed user decision, "Record newest"):** a rerun is recordable only when its serving inputs differ
  from the recorded run's.
  - **Check:** `serving_changes` compares `deploy/compose.production.json`, `deploy/Caddyfile.cloudflare` and the nine
    `deploy/pins/*.env` hashes that both receipts carry, and refuses an identical rerun. The Caddyfile joins the receipt's
    inputs from now on.
  - **Tests:** planted defects, 9/9 killed (`evidence/P14/P14-T006/mutations/record-reruns-serving-20261218`).
  - **Recorded rerun:** `20261218T074538Z` satisfies the check. Compose and eight pins (app, caddy, gateway, nominatim,
    postgis, public, release, valhalla) differ from `20261218T010130Z`'s receipt. The ledger attempt carries that list
    as `superseded_because`.
  - **Other recorders with the same rule:** P13-T011, P14-T004, P14-T005 and P14-T007 each still admit one verdict
    (`grep -l "already recorded" execution/maps-priority/*/record.py`). This change
    is kept to P14-T006. The pattern (prior_attempt, serving_changes, archive_superseded) applies to each of them.

## Scale-down fault (20 Dec 2026)

- **T24. A replica being removed must not fail a request.** Calibrations `20261220T104500Z` and `20261220T105432Z` were not recordable: the release
  context failed during the autoscaler's Valhalla scale-down. `valhalla_service` answers 503 while it drains (`drain_seconds` 28) and compose kills
  it after 10 s. `routinggraph`'s engine client now repeats a request that met a 503 or a connection failure at the engine's other addresses, each
  on a new connection. With one address the first answer stands. Engine requests only compute, so repeating one is safe.
  - **Before the fix:** `scripts/deploy/scale_down_check.py` got 503 for 64 of 153 release context requests.
  - **After:** not yet run; it needs the new images on staging.
  - **Superseded 21 Dec 2026:** Valhalla is fixed at one replica and the autoscaler is removed (P14-T020 DECISIONS, "One engine
    replica"). No replica is removed while serving, so the retry, the 30 s connection rotation and `scale_down_check.py` are deleted. The
    engine client is a plain client on the pool's transport (`internal/routinggraph/engine.go`).

## Rerun on one engine replica (21 Dec 2026)

- **T25. Run `20261221T073448Z` fails 4 of 15 gates and is recorded as failed.** It supersedes `20261220T134347Z`, whose receipt is kept
  unchanged under `evidence/P14/P14-T006/superseded/`. No gate or target changed.
  - **Baseline:** search_poi p95 401.3 ms against 400 (21 of 400 requests over, 20 allowed). Every other endpoint meets its target; map is 96 ms.
  - **Recovery:** six of the eight judged buckets pass. Bucket 2 fails on map, route_short, search_poi and area_list, bucket 8 on search_poi and
    area_update. The whole recovered window and the comparison with the baseline hold.
  - **Dropped offer:** 1 of 396,000. A tile offer in the hold came due 260.9 ms late against the generator's 250 ms limit, so it was never sent.
    The host was 99.9% busy and the generator shares it (T12).
  - **Sessions:** three keeper passes (shards 0, 5 and 7) met a 503 on `/maps-session/session` in the hold; each next pass succeeded. Session
    requests share the proxy's api slots with routes and search. The keeper did not log the refusal code, so that the proxy sent the 503s
    is consistent with the rows, not proven.
- **Open question for the user: the recovery gate's per-minute rule (gate 8).** Nothing is changed until the user decides.
  - **The rule:** in each of the eight 60 s buckets, every endpoint with at least 20 requests must meet its p95 and p99 target.
  - **Same rule on the baseline, before any overload:** it fails in 15 of 20 one-minute buckets over four runs: `20261220T134347Z` 4 of 5,
    `20261221T003557Z` 5 of 5, `20261221T010755Z` 3 of 5, `20261221T073448Z` 3 of 5. So a failed bucket does not show that recovery failed.
  - **Why:** the samples are few. area_update has 20 requests a minute, so two slow ones fail the minute. Resampling this run's own 1x
    search_poi requests, a minute of 80 misses 400 ms 32% of the time.
  - **Option:** keep the adopted targets over the whole recovered window, and judge each minute on refusals, errors and a clear slowdown
    from the baseline. It would apply to later runs only; no recorded verdict would change.
  - **Without a change:** the gate stands as it is, and passing it needs latency well under the targets, not just at them.
- **T26 (user, 22 December 2026). Gate 8 judges recovery latency over the whole recovered window, not minute by minute.** This closes the open question
  under T25.
  - **Unchanged:** the targets; no refusal and an unexplained fraction under 0.005 in each of the eight buckets; the whole window's p95 and p99 per
    endpoint; the comparison with the baseline.
  - **Changed:** a bucket's latency is reported (`passed`, `failed_endpoints`, time to recover) and no longer decides the gate.
  - **Why:** the per-minute rule also failed 15 of 20 minutes of ordinary traffic before any overload (T25), so it did not show whether recovery failed.
  - **What it can hide:** one slow minute among seven good ones, up to what the whole window's p95 and p99 allow.
  - **From when:** `validation.md` was changed at 01:54:48 UTC, before the next full run started. Earlier runs keep their verdicts, and a run made
    under the old text is refused by its hash.
  - **The stricter alternative**, keeping the rule and making map tiles faster, is being planned separately in `docs/implementation-plan/MapTileLatency/`.
- **T27. Run `20261222T015537Z` passes all gates and is recorded as passed.** It supersedes `20261221T073448Z`, whose receipt is kept unchanged under
  `evidence/P14/P14-T006/superseded/`.
  - **Serving change under test:** `42eae8e91` (session admission class, 15-row nearby-places query), images pinned in `8a80d00bf`.
  - **It passes under T26.** Under the per-minute rule that T26 replaced it would have failed: map p95 was 102, 101 and 112 ms in buckets 2, 4 and 6.
  - **Margin:** map p95 is 92.0 ms at baseline and 92.7 ms over the recovered window, against 100. search_poi is 286 and 297 ms, against 400.
  - **Sessions and offers:** no keeper pass failed and no offer was dropped. Nothing was changed for the dropped offer of T25, so one clean run does not
    show that it cannot happen again.
  - **Warm services only.** The stack had taken a full run and the 264 s bounded run `20261222T014502Z` just before. The first full run after the
    deploy, `20261222T011433Z`, failed three gates and is not in the ledger: baseline (map 272 ms in its first minute), latency_recovered (per-minute
    rule) and resources_recovered (`nominatim:fds`, 218 rising to the 784 that earlier runs start near). Latency just after a deploy is not shown to
    meet the targets.
  - **Controller exit 2** is `soak_samples_complete` alone (130 samples of 131), which is not a gate and was false in the five earlier full runs.

## The generator checks stored tile bytes (22 December 2026, MapTileLatency Phase 2)

- **T28. A tile is correct only as the stored gzip bytes readiness captured.** Readiness asks for each tile with
  `Accept-Encoding: gzip`, requires a gzip answer, decompresses it once, and keeps the compressed hash, the decoded hash
  and the decoded size. The generator compares the compressed hash of each answer and decompresses nothing.
  - **As strict as before, and stricter in one way.** The same bytes always decode to the same tile. Different bytes that
    decode the same are now wrong; none appeared in 170,934 answers from two earlier runs (the plan's README, C1).
  - **Decoded sizes** are in the report (`readiness.tile_decoded_bytes`, in case order), not in the rows.
- **T29. Runs before and after this change are not directly comparable.** The generator is part of the measured setup and
  shares the VM's four CPUs with the service. Every run up to now, including the run of record, used the decompressing
  check. A latency or CPU difference against them includes the generator's own saving.
  - The baseline for that comparison is MapTileLatency Phase 1's run, made with the old generator. This change is not
    merged before that run is recorded.
  - **Measured** (run `20261222T072624Z` against `20261222T062317Z`, same containers, identical tiles): the generator uses 0.39 cores instead of 0.93 at
    1x and the recovered-window map p95 is 15.5 ms instead of 79.0. Earlier map latencies were mostly the test's own cost.

## First run straight after a deploy with the cheaper generator (22 December 2026)

- **T30. Tiles no longer need minutes to warm up; the first ten seconds and search do.** Run `20261222T093741Z` started its controller
  3 s after deploy `20261222T093158Z` finished, with no calibration run. It is not a run of record: the ledger row stays on its passed run.
  - **Tiles:** p95 is 22.2 ms over the baseline and 16.3 ms over the recovered window. No 1x minute after the 30 s warm-up is over 25 ms.
    In the cold run before the generator change (`20261222T011433Z`) the first baseline minute was 272 ms.
  - **Failed gate `backpressure_explicit`:** 13 of 600 searches and other dynamic requests of the warm-up answered 504
    `UPSTREAM_TIMEOUT` (`search_poi` 10, `search_text` 3), all in the first 10 s of load. The proxy also refused 340 tiles there, by name.
  - **Failed gate `resources_recovered`:** `nominatim:fds` only, baseline 573, late median 724, tolerance 58. The same gate failed in
    the earlier cold run; nominatim opens files as searches reach new data.
