# P14-T020 decisions (18 December 2026, before any run)

Read in source: `deploy/compose.production.json`, `internal/platform/server/server.go`, `cmd/maps-edge/recovery.go`,
ApiGateway `19826b6e` `application-maps.yml`, `scripts/performance/mixed-public-load.mjs`.

- **K1. Replicable services:** `edge` and `valhalla` (scale-plan.json). The reasons the others are fixed are recorded there.
- **K2. Terminate one:** `docker kill -s KILL` of the running replica that served most in the last minute (CP-067).
- **K3. Warm readiness:** the added edge replica is first started with its identity network disconnected. It must never
  listen or complete a request until the network returns.
- **K4. Compatible:** every replica has the image, compose config hash and mounts of the original. A replica with a
  *different* graph is not planted: compose cannot create one from this service definition, and no second graph is on
  the VM. That negative case is a stated limit.
- **K5. Retry/idempotency:** the generator sends every unanswered write (no status or 5xx) again with the same key
  after 5 s, and every fifth answered write. Each replay must return the one committed result, and the read-back must
  show the expected revision.
- **K6. Load:** P14-T005's mix (220 offers/s) for 900 s after 30 s warm-up, with ACL probes every 10 s per shard.
- **K7. Containers change:** the controller's `serving_never_restarted` and `soak_samples_complete` are expected false.
  Gates g10 and g11 judge the restored baseline.

- **K8. Scaling policy (user, 18 December 2026: "Yes, add it").** `scripts/deploy/autoscale.py`, run by
  `maps-autoscale.service`, scales `edge` and `valhalla` between 1 and 2 (`config/deploy/scaling-policy.json`): CPU
  demand above `up_above` for 30 s adds a replica, below `down_below` for 90 s removes one, 60 s cooldown, no growth
  under 4 GiB available, a lost replica is restored, a held rollout lock defers. It costs nothing and claims no capacity.
- **K9. Thresholds (set 19 Dec from rehearsal 20261219T023358Z: edge d = 0.0511, valhalla d = 0.1125).** Method: No per-service CPU figure was ever recorded, so the values in the file are
  placeholders. The rehearsal records each replica's CPU; `record.py <RUN> --demand` prints the demand `d` at the rated
  load and `up_above = 0.87 d`, `down_below = 0.62 d`. They put 1x above, 0.5x below and 0.75x between the thresholds.
- **K10. Policy run load:** 0.5x, 1x, 0.75x, 0.5x, 1x, 0.5x of the rated 220 offers/s for 1,200 s. Never above the
  rated load: 500 offers/s failed (P14-T004) and saturation between is not measured.

## Needs the user

- **U2. Food Delivery VM use.** As in P14-T005/T007, private requests are validated by labouffe identity on the Food
  Delivery VM. Standing instruction: ask before each use (once per run).

## Rehearsal findings (19 Dec)
- Run 20261219T022300Z (failed, kept): the safety guard kept one container per service, so the killed replica read as
  `serving_stopped:edge` and the generators were killed. Fixed (`stress_guard.fold`).
- Run 20261219T023358Z: every action ran; traffic reached both added replicas (edge 6 MB, Valhalla 5.8 MB received).
  Its `listening` flag was wrong everywhere: the edge logs that line as plain text, not JSON, so gate g2 would have passed
  vacuously. Fixed and tested before the run of record. The edge serves only private (area/identity) requests; tiles
  and search do not pass through it, so its request count is small by design.

## Result (19 Dec 2026): P14-T020 failed; recorded in evidence/P14/P14-T020/scale-failure-drill.json
Drill run 20261219T025934Z (900 s) and policy run 20261219T034600Z (1,200 s) on staging. Failed gates: g3, p1, p3, p4.
Held: g1 (every action on time), g2 (the unready edge replica ran 18 samples, never listened, served nothing), g4, g5-g11,
p2 (changes at least 60 s apart, 1-2 replicas) and p-invariants (errors, ACL, acknowledged and replayed writes, cleanup).

- **F1 (service, not tooling): an added Valhalla replica gets no traffic while the original lives.** It received 614 bytes
  (health checks) over 120 s, then 5.8 MB only after the original was killed. `internal/routinggraph/pool.go` and
  `regional.go` give each Valhalla host one keep-alive connection (`MaxConnsPerHost = 1`), and under constant load it
  never closes, so new replicas are never dialled. Scaling Valhalla out therefore adds no capacity. Fix needs a code change
  in routinggraph (rotate or re-resolve connections), a new image and a deploy: not done.
- **F2 (policy): edge CPU is not proportional to load.** The edge serves only private (area/identity) requests, about
  15 per second, and its 0.5-CPU demand is a near-constant floor (about 0.05). The policy scaled edge up at 318 s and never
  down; staging ended with two edge replicas (p1, p4). Valhalla followed the load exactly: up 323 s, down 713 s, up 924 s,
  down 1155 s, each in its window, 60 s apart. Edge needs a load-proportional signal (requests from its own log) or no
  policy.
- **F3: `in_flight_write_replay` was not exercised.** No write was unanswered when the replica was killed, so that variant is
  still unexecuted; a pass needs one.
- **After the runs:** staging was put back by hand to one edge and one Valhalla, all services healthy, and
  `maps-autoscale.service` was stopped so it cannot add replicas during other load runs. The next deploy starts it again.
- Harness defects found and fixed on the way (each tested): the guard misread a killed replica as a stopped service; the
  edge listener line was matched as JSON; the policy procedure left `{compose}` unfilled and lost a run's data.

## F1 fix (19 Dec 2026, not yet shipped or verified on staging)
`internal/routinggraph/rotate.go`: every pool reaches its engine through `engineClient`, whose transport marks one request
`Connection: close` after `ConnectionMaxAge` (30 s), so the next request dials again and resolves the service name anew.
Unit tests (`rotate_test.go`) show one connection reused inside the age, one new connection after it, and both pools built
with it; each was watched failing without the fix. **Not verified:** that Docker's DNS answer for two Valhalla replicas
actually sends a fresh dial to the second one. Only a drill after the new image is on staging shows that (gate g3, p3).

## F1 fix verified on staging; edge scale-out still fails (drill 20261219T053751Z, 19 Dec 2026)
The routinggraph fix shipped (pins commit 45c49ae40). In the rerun drill the added Valhalla replica received traffic while
the original lived: 254 KB by 20 s after it was added, 860 KB at 120 s, against 614 bytes in the first drill. Valhalla's
part of g3 now holds.
**g3 still fails on the edge:** the added edge replica completed 0 requests before the original was killed, then 45 after.
The edge receives its requests from the Java ApiGateway, which keeps its connections to one edge replica (this is the
ApiGateway "pools keep-alive to one edge replica" behaviour noted in the nine-resilience decisions). Fixing it is a change
in ApiGateway on `codex/maps-production-integration` (AGENTS.md), separate from this repository. Not done. The policy run
was not repeated on the new image: edge would still not scale down (F2) and still gets no traffic from the gateway.
The recorded verdict in evidence/P14/P14-T020/ remains the first drill plus policy run; this later drill is retained
unrecorded. Staging restored again; `maps-autoscale.service` stopped (a deploy restarts it).

## Decisions of 19 Dec 2026 (user: "take necessary decisions")
- **Gateway:** ApiGateway 6cbe61c (`codex/maps-production-integration`, PR #12) sets `pool.max-life-time: 30s`; the pin in
  `deploy/java-integration.json` now names it. Verified by its own test; not yet on staging.
- **Policy scales Valhalla only.** Edge is `min = max = 1` in `config/deploy/scaling-policy.json`: its CPU is a floor, not a
  load signal (F2). The policy run's judging follows the policy file: only scalable services must follow the steps, and an
  edge replica added by the policy fails p2 and p3. The drill still replicates edge by hand.
- **`maps-autoscale.service` stays installed and enabled** (Valhalla only), so a deploy starts it; it was stopped on staging
  after the runs and the next deploy restarts it. Valhalla scaling out is harmless to other load runs: an added replica
  only receives traffic.
- **P14-T021 (19 Dec 2026, final): recorded passed, conditionally.** The user decided to cap egress at the 10 TB a month free
  allowance and to follow Oracle's pay-as-you-go free limits, and stated the compute limit is 4 CPUs and 24 GB. The envelope
  holds at USD 0 only while egress stays within 10 TB a month, which is 15.2% of the rated load sustained; the cap is an
  operating limit that nothing enforces. Oracle's page, read twice, says 2 OCPUs and 12 GB, not 4 and 24; the tenancy's real
  entitlement was unconfirmed then; the operator later confirmed 4 CPUs and 24 GB from their Oracle console (relayed by the P14-T007 session). Earlier text, kept for the history:
- **P14-T021 was NOT passed (corrected 19 Dec 2026, before the cap decision).** An earlier line here said "recorded passed" on the operator's answers
  (host USD 0, egress USD 0 per TB, budget USD 0), which assumed the free allowance covers the egress. Oracle's own page
  (docs.oracle.com, Always Free Resources) gives Always Free 10 TB of outbound data a month; the rated load run nonstop is
  65.7 TB, so 55.7 TB is above the allowance and the USD 0 price does not hold for it. The envelope now models the
  allowance, the price above it is open, and the verdict is `blocked` (g6, g7). Oracle's overage price was not readable.

## Result of 19 Dec 2026, after both gateway fixes
- Gateway `6cbe61c` (connection life 30 s) was not enough: drill 20261219T073906Z left the added edge replica unused until the
  kill (g3 failed, g9 had one 502 replay). Cause: Netty cached Docker's 600 s DNS answer. `b769c66` caps the cache at 2 s.
- **Drill 20261219T084450Z (gateway `b769c66`): every gate passes.** The added edge replica completed 599 requests before the
  original was killed, the unready replica got none for 18 samples, no replay was wrong.
- **Policy run 20261219T075900Z (edge fixed at one, Valhalla 1 to 2): p1 to p4 and the shared invariants pass.** Valhalla
  followed the load: up 1797667545, down 1797667960, up 1797668146, down 1797668391 (epoch seconds), each 60 s or more apart.
- **Recorded verdict: `incomplete`** (`evidence/P14/P14-T020/scale-failure-drill.json`). The one missing piece is
  `in_flight_write_replay`: no write was unanswered at the moment of the kill in either drill. This needs a write in flight
  at the kill, which a rate of about one write a second does not reliably give. Next step if wanted: raise the write share
  only in a window around the kill, then rerun the drill (about 20 minutes) and record again.
- The scaling policy unit stays enabled for Valhalla only.

## Phase 4: exercising `in_flight_write_replay` (20 Dec 2026, before any Phase 4 run)
Drill `20261219T084450Z` passed g1–g11 and policy run `20261219T075900Z` passed p1–p4 and its shared invariants,
leaving `in_flight_write_replay` as the only missing variant because ~1 write/s (24–38 ms median) rarely overlaps the
kill, and `edge_kill` started 2.4 s late in `20261219T084450Z` after a sample ran past 360 s (followed by a ~1 s victim
lookup + kill). Inspection also confirmed the 702 read-back rows vs 642 deleted rows in `20261219T084450Z` equalled the
60 replayed `note_create`s pushing the same id into `u.notes` twice (24 setup + 312 area creates + 306 note creates = 642).

- **A. Deterministic edge kill (`scale_drill.py`).** `edge_kill` moves from 360 s to 362 s. The victim is chosen at
  about 355 s and stored by full container id in `memory`; no new replica sample starts from 355 s until `edge_kill`
  finishes, and the pre-355 s sleep is capped to wake at 355 s. At 362.000 s only `docker kill --signal KILL <id>` runs
  (failing if the victim is no longer running), followed by `docker inspect` for `State.FinishedAt`. The `edge_kill` line
  records `kill_started_ms` and `killed_at_ms` (epoch ms, RFC3339Nano truncated to ms). `valhalla_kill` is unchanged.
- **B. Kill-window volley (`mixed-public-load.mjs`, `p14-t020` only).** Three extra writes per shard (2 `note_create`,
  1 `area_create`, 18 total) are spread evenly across all 6 shards from 361,900 to 362,200 ms using shard index offsets
  (`slot = w * shards + index`), keeping peak private traffic (~23/s with ~5/s baseline) inside the gateway's 30/s
  per-client limit and clear of ACL probes (none between 361.0 and 364.9 s). It reuses `signedOp`/`createArea`,
  `exchange`, `replayWrite` and `op.release`, replays only unanswered volley writes without advancing the regular
  every-fifth replay count, stays out of the streamed rows and mix, and returns `result.volley.rows`. Every row in
  `result.replays.rows` now records the original write's `sent_ms` and `ended_ms`, with volley replays marked
  `volley: true` so g9 covers them. `result.created` reports the count of distinct area and note ids created (including
  setup). Short `bounded` and `owned-test` runs only fire the volley when their window reaches it, and may pass a
  smaller `volley` start instant. `p14-t020-policy` is unchanged.
- **C. Phase 4 validation (`Phase4_InFlightWrite/validation.md`).** Copies drill g1–g11 and adds g12 and the
  in-flight window rule, fixed and committed before any Phase 4 run. Only `P14-T020` points here; `P14-T020P` and
  `20261219T075900Z` stay tied to the unmodified `Phase3_Drill/validation.md`
  (`8ed3aed1a8b7e506bef6f85310eb78a7a632d4460a49d2721cba290d12426f32`).
- **D. Recorder (`record.py`).** Each run is checked against its own validation file. Adds
  `g12_no_duplicate_resource` (`cleanup_after.cleanup.deleted == sum(result.created)` over the 6 shards) and narrows
  `in_flight_write_replay` so it counts as executed only when at least one replayed write was unanswered, had
  `sent_ms <= killed_at_ms - 20` and `ended_ms >= kill_started_ms`, and replayed correctly; otherwise it stays in
  `missing`. `derived` records `kill_started_ms`, `killed_at_ms`, `in_flight_writes` and `volley` status counts.

## Result of 20 Dec 2026: passed (drill 20261220T041333Z, policy run 20261219T075900Z)
- The kill ran at 362.000 s and the edge process ended 55 ms later. Two volley area creations got a 502. One, sent 36 ms before the
  end, meets the rule; the other, sent 18 ms before, misses the 20 ms margin and is not counted. Both replays were correct.
- **They were really in progress.** The gateway logged two area writes as `PrematureCloseException` (37 and 62 ms) and two connection
  errors to the killed edge, all within 42 ms of its end (`evidence/P14/P14-T020/gateway-at-kill.json`, read before the next deploy).
- **No duplicate:** 24 setup + 618 mix + 18 volley creations = 660 = resources deleted by the cleanup.
- 197 tile requests were refused as busy, all in the first 4 s of load; the earlier drill had 200 in the same place.
- **The policy run is reused.** Its images are older, but the policy, autoscaler and `internal/routinggraph` did not change between the builds.

## One engine replica; the replica policy is removed (user, 21 December 2026: option A)
The pass of 20 December is withdrawn. P14-T020 is open again; the ledger, STATE.json and OG28 say so.
- **Why one replica.** The release service is Valhalla's only client (`scripts/deploy/national_services.py`
  `release_config`). Its country pool lets `CountryEngineSlots` (2) operations reach the engine at once
  (`internal/routinggraph/regional.go`), and one replica runs that many worker threads (`command` in
  `deploy/compose.production.json`). A second replica only splits the same operations and brings its own cold tile caches
  (4 x 256 MiB). P14-T006 with the same inputs showed this. With two replicas (20261221T003557Z) `route_short` p95 was
  31 ms worse (+4 to +53) than with one (20261221T010755Z), and medians were equal. Map p95 differed by +3 ms (-10 to
  +14). The policy added the second replica at 1x by design (K9: `up_above = 0.87 d`), so every rated-load run carried it.
- **What is fixed.** Valhalla has `deploy.replicas: 1` in compose. `national_services.engine_replicas()` computes
  ceil(slots / threads). `tests/deploy/test_national_services.py` requires both to be equal, and `stack.py configure`
  checks it as `engine_replicas_derived`. Raising `CountryEngineSlots` past the threads makes the test fail, so that
  change has to deal with the count.
- **What is removed.** The following are gone:
  - `scripts/deploy/autoscale.py`, `config/deploy/scaling-policy.json` and `maps-autoscale.service`.
  - Procedure `P14-T020P` and profile `p14-t020-policy`.
  - `record.py --demand` and the policy gates p1–p4.
  - The drill's observe mode, its policy-unit stop and start, and its Valhalla add, kill and restore.
  - `scale_down_check.py`, which existed for Valhalla scale-down.
  - `internal/routinggraph/rotate.go`, which closed engine connections every 30 s so an added replica got traffic and
    retried on another replica. It is replaced by `engine.go`, a plain client with the pool's own transport.
  - Phase2_Calibration.
- **On the VM.** `stack.py up` stops, disables and deletes a leftover `maps-autoscale.service` before any container
  changes. `deploy` and `reboot-check` report `no_replica_policy_unit`, and every
  status check requires the derived number of Valhalla containers (`engine_replicas`). The configure step replaces the deploy tree
  wholesale, which removes the shipped `autoscale.py` and `scaling-policy.json`.
- **K1, K8 to K10 no longer apply.** Edge is still drilled by hand, from one to two replicas and back. Valhalla is sampled
  only, so a stray second replica fails g10.
- **Oscillation is not applicable (user, 21 December 2026).** With one engine replica there is no scaling threshold to vary
  load around. `record.py` `oscillation()` derives this from three counts that must each be 1: slots over threads in the code,
  `deploy.replicas` in compose, and the distinct Valhalla containers sampled in the run. Any other count puts the variant
  back in `variants_not_executed`, so the verdict is `incomplete`. `record_staging_result.py` repeats the check before a pass.
- **Verdict.** P14-T020 stays open until a Phase5_OneEngineReplica drill passes on the deployed change. It did: see the next section.

## Result of 21 Dec 2026: passed (drill 20261221T064846Z, commit 48766d715)
- All of g1–g12 hold. `autoscale_oscillation` is not applicable: derived 1, compose 1, sampled in the run 1.
- **The kill.** It ran at 1797836269463 ms and the edge ended 68 ms later. Two of 18 volley creations got a 502. One, sent 31 ms before the
  end, meets the in-progress rule and its replay was correct.
- **Replays:** 188, none wrong. **No duplicate:** 660 created, 660 deleted. **ACL probes:** 557, no breach.
- **Traffic:** no incorrect 2xx. Unexplained answers: 15 of 18,600 dynamic operations and 1 of 186,000 map requests, inside the budget (g5).
- The withdrawn receipt of 20 December is kept byte for byte in `evidence/P14/P14-T020/superseded/20261220T041333Z`, and the
  ledger row lists it under `attempts`.
