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
  - In P14-T007's calibrations a slow sample cost at most 896 ms. Every 10 s that is under a tenth of a core, and it is
    the same on every step.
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

Pitfalls applied: CP-095, CP-110, CP-112, CP-113, CP-114, CP-115, CP-117, CP-118, CP-119.
