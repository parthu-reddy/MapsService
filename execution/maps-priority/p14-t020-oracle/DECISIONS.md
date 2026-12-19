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
