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

## Needs the user

- **U1. Autoscaling.** The deployment has none, so "vary load around threshold … scaling stabilises within policy" has
  nothing to test. Options:
  1. (recommended) adopt a small bounded scaling policy for `edge`/`valhalla` (min 1, max 2, hysteresis and cooldown) as
     part of the deployment. It is agent work with no cost, and the drill then exercises it;
  2. keep manual scaling: P14-T020 stays `incomplete` on that variant;
  3. a managed autoscaler or a second host (paid): nothing is provisioned without an explicit yes.
- **U2. Food Delivery VM use.** As in P14-T005/T007, private requests are validated by labouffe identity on the Food
  Delivery VM. Standing instruction: ask before each use.
