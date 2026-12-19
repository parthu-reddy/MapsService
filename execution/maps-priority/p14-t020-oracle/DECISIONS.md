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
