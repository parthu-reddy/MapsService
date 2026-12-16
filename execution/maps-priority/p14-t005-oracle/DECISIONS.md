# P14-T005 decisions

- **D1 — Placement.** The generator runs on the VM in capped containers on the stack's ingress network, as in P13-T011
  (D1, D3, D7 there). The traffic is split into shards that follow one shared schedule (CP-112), so each shard stays
  inside the gateway's 100 public requests/s per client. User choice, 14 Dec 2026.
- **D2 — Writes are saved areas and area notes.** The release-set directions that staging serves never return a
  `save_selection` (`internal/nationalrelease/routes.go`), so saved routes cannot be created from them. The 1 write/s
  share is area creates/updates and area notes. Saved routes stay off, and are recorded as not exercised.
- **D3 — Bounded spatial is `POST /api/v1/spatial/relations`** over the load user's own saved areas. This follows
  ADR 0005 and 02-ARCHITECTURE ("Ad hoc relation `POST /spatial/relations`"). The public `/api/v1/routes/*` analyses
  allow only 60 per minute per client, and the ADR does not name them.
- **D4 — Per-user quota.** The identity relay allows 60 writes per minute per actor, and relations count as writes.
  The 2 writes/s are therefore spread over enough seeded users that each stays below 40 a minute.
- **D5 — Sessions last 15 minutes.** A 30-minute run therefore re-signs-in each load user before expiry, and the sign-in
  traffic is reported as its own population. The gateway allows 30 sign-in tokens per client per hour, and each sign-in
  takes 2.
- **D6 — Coverage is built on the VM, in the pinned PostGIS image.** The laptop cannot pull the pinned image (the
  registry refuses its login, 14 Dec 2026), and the source is already on the VM. `area_coverage.py build` runs a
  throwaway, network-less container (2 CPUs, 8 GB) of the image the staging database runs, so the cells are cut by the
  same GEOS (3.14.1) that later reads them. The build proves in that container that the cells' union equals the
  boundaries' union and that cells do not overlap; `check` proves the VM's loaded cells are those exact bytes. The VM
  check therefore does not recompute the 3.3 M-point union on the serving database.
- **D7 — Quadtree cells from a 64° root.** "Grid cells, split in four over 10,000 points" is implemented as a quadtree
  rooted at 64–128 E, 0–64 N, always split down to 1°, then while a cell has more than 10,000 points. Every cut is a
  dyadic line and every overlay uses the 1e-9° fixed-precision model, so neighbours share identical seam vertices.
  Result: 425 cells, 357,142 points, max 9,865 per cell (build 20261214T015451Z, 116 s).
- **D8 — No GiST index; frozen cells are filtered in Go.** Plan text said "using the GiST index". There is none on
  `spatial.postal_coverage`, and adding one needs a migration that the staging database's checksum history would
  refuse if edited in place. Instead the validator freezes each cell's region, SHA-256 and bounds at startup; a
  validation sends only the cells whose bounds meet the geometry's, read by primary key, re-hashes them and tests
  `ST_Covers`. A changed or missing frozen cell answers 503 `COVERAGE_UNAVAILABLE`, never "outside". Startup reads all
  425 cells in 118 ms (budget 750 ms, measured by `area_coverage.py check`).
- **D9 — No union step per validation.** GEOS's relate treats the collection of candidate cells as their union: the
  planted defect that removed `ST_UnaryUnion` survived the seam tests, so the step was redundant work and was deleted.
  The seam test now guards that behaviour (planted defect: use only the first candidate cell).
- **D10 — Areas are turned on through staging's compose.env.** `compose.production.json` is shared with the local
  identity stack, whose edge has no areas pair; the compose file keeps passing `MAPS_PRIVATE_AREAS_CONFIG` through, and
  `stack.environment` sets it to `/run/maps/areas-config.json` for staging only. `private_features_check.py`
  (`areas_config`) fails a deploy whose edge lacks it.
- **D11 — PIN sample points are interior points.** `check` tests national_services_check.py's 36-PIN sample with each
  PIN's interior point (`interior_point`), not its centroid: a centroid can lie outside its own PIN.
- **D12 — Native area suites run on the VM.** CI runs no native PostGIS suites, and only the VM can pull the pinned
  image. `scripts/areageometry/native_oracle.py` builds the linux/arm64 test binary locally and runs
  `TestNativeAreas` and `TestNativeAreaGeometry` against a throwaway pinned-PostGIS container on an internal network,
  removing everything on exit.
- **D13 — Six load users, customers 481–486.** The load users are the Food Delivery DummyData generator's seeded
  customers (`generate_users_dummy_data.py`: customer i has phone `800000` + i padded to 4 digits, i = 1..500). Six
  users take 2 writes/s at 20 writes a minute each: half of D4's 40, a third of the relay's 60. They come from the top of
  the range, away from the low numbers people use by hand (Phase 10's live check used another). The numbers are derived
  on the VM and never stored or printed (`load_users_vm.phone`).
- **D14 — Sign-in runs on the VM, through Caddy on loopback.** `load_users_vm.py` uses the same loopback HTTPS path as
  P13's generator; the Dev OTP lookup goes to `https://labouffe.in`. Sessions live only on the VM, in
  `/opt/maps/p14-t005/load-users/sessions.json` (0600 in a 0700 folder), for Phase 3's generator. The loopback is one
  gateway client, so `sign-in` reuses a valid session, refreshes one near its idle expiry through
  `/maps-session/activity`, and refuses a 15th sign-in in an hour (2 of the 30 tokens spare).
- **D15 — Sessions report the idle expiry.** Measured 14 Dec 2026: right after login `/session` reports
  `expires_at` 300 s ahead (the 5-minute idle clock, not the 15-minute absolute one), and domain requests do not move
  it. Phase 3 must call `/maps-session/activity` (CSRF and exact Origin) at least every 3 minutes per user, and sign in
  again before the 15-minute absolute expiry (`sign_in_due`, margin 120 s).
- **D16 — Cleanup covers the foreign-key closure, checked on every run.** Cleanup deletes, children first, from every
  table that reaches `spatial.resource_authorities` through foreign keys, bound to resources whose owner is a load
  user. Before deleting it reads that closure from `pg_constraint` and refuses on any difference (`schema_drift`). The
  first live smoke found `spatial.delivery_jobs` that way; it is now in the list (14 tables).
- **D17 — The browser's relations check is a module.** CP-095 needs the browser's own validator on live answers, and
  the relations page check was inline in `RelationsPanel.tsx`. It moved, unchanged, to `apps/web/src/map/relations.ts`
  (`checkAnalysis`), which the panel and `scripts/performance/web_private_check.mjs` both import.
- **D18 — Timeouts and warm-up.** P14's generator times each request out at 5000 ms (P13 keeps 2000 ms), so a slow
  answer is measured as slow rather than cut at P13's bound. The first 30 s are warm-up: offered, sent and checked, but
  left out of the per-endpoint statistics. The duration cap is the same 1860 s for both profiles.
- **D19 — Six shards, one user each, one schedule.** One generator (`mixed-public-load.mjs`, profile `p14-t005`) and
  one start instant. Offer g goes at g/220 s. A public offer goes to shard g mod 6. Signed-in offers (area_read, write,
  relation) rotate users 481–486 and go to the shard that owns the user (user index mod 6), so one container holds
  each user's session and live revisions. Each shard is a capped container on the ingress network (0.3 CPU, 256 MiB,
  96 pids) and so its own gateway client for the sign-in budget (D5). `oracle_load.py` holds the code shared with P13
  (placement, sampler, merge, per-endpoint statistics, the stage runner). P13 runs through the same code path.
- **D20 — The session keeper runs in each shard.** `p14_keeper.py` runs beside node in the shard container. Every 15 s
  it calls `load_users_vm.sign_in_all`, with the clock shifted two intervals ahead. Activity therefore lands at most
  175 s after the last refresh (150 s, plus up to one interval to the next pass, plus two answers of up to 5 s each;
  D15). A new sign-in comes before the absolute expiry. One interval ahead measured 185.3 s on staging, when
  `/session` and `/activity` each took about 4 s under load (run 20261214T062717Z). Sessions go to a 1 MiB
  tmpfs `/state` owned by uid 65534, which node re-reads by mtime. Subjects are mounted read-only per shard, at 0400.
  Keeper rows carry only endpoint, status and elapsed time, and they are reported as their own `session` population.
- **D21 — Inputs are seeded and taken from a readiness capture.** Seed 20261214, 20 cities. Tiles: zooms 13 and 14,
  span 1 around each centre (360 tiles). Postal: 60 PINs from `pin_sample` with interior points. Routes: the four
  corpus car cases plus two seeded urban pairs per city, kept when readiness routes them under 50 km (at least 20).
  Search: corpus text, nearest POI, reverse. A paced readiness pass on the VM records each case's fixed answer (tile
  sha256, postal sha256, route distance, search id) and the single tile and dynamic release. The generator then
  checks every live answer against it with the browser's validators (CP-095). The run is refused if the capture is
  inconsistent. Finding: the first `--record-answers` capture got a 504 on a cold POI search (the rerun got 200).
  Phase 4 must watch `search_poi` tail latency.
- **D22 — What the first live generator runs found (14 Dec 2026).** Four bounded 150 s runs:
  - **20261214T060456Z:** setup failed and named nothing; the controller stopped at the first missing file and lost
    every keeper log.
  - **20261214T061432Z:** the failure now named itself: setup `area_create` got 429 `AREA_BUSY`. The saved-area
    handler admits two requests at a time (`internal/areas/saved_http.go`), and six shards create their fixed areas
    together. The generator's 2 MiB body cap (P13's) also cut 327 correct z13 tiles; the largest seen was
    2,068,218 bytes.
  - **20261214T062717Z:** setup was correct on all six shards (two waited out `AREA_BUSY`), the mix and write quota
    held, and cleanup left 0. Every completed 2xx answer passed its validator. At 220/s the stack saturated: about
    half the offers went unsent at the 64-in-flight cap, with 3,753 map 500s, 3,179 map timeouts and a keeper refresh
    gap of 185.3 s.

  Decisions:
  - Each profile freezes its body cap: P13 2 MiB, P14 8 MiB. Readiness records each tile's size and refuses a capture
    with a tile over the cap.
  - Setup, which is not measured load, waits out 429 with `Retry-After` before the start instant. It reports each
    refused attempt in `setup_retries`. Measured offers never retry: a 429 there counts in its endpoint's 429 class.
  - The keeper looks two intervals ahead (D20). Run 20261214T063711Z confirmed it: refresh gaps were 170.7–172.8 s
    on all six shards. Setup was correct, cleanup left 0 and no 2xx answer failed its check. Only the three capacity
    assertions failed: all offered work correct, every endpoint answered correctly, per-endpoint statistics.
  - Phase 4 must explain the map 500s and timeouts, and should decide whether the 200 logical tiles/s target is meant
    for tiles this heavy. Here they are z13/14 city centres with a mean of 478 KB, about 96 MB/s at the full rate.
    The workload file declares no tile size.
- **D23 — The tile population: what a browser asks for (15 Dec 2026).** The workload file says logical tiles,
  browser requests, cache hits and origin reads are separate populations, and its tile target asks for a declared
  corpus with bytes reported. D21's set and the generator broke that in two ways:
  - **No `Accept-Encoding`.** The generator's staging transport sent none, so every tile crossed Caddy's TLS decoded,
    and since `fd54ca049` the tile service had to gunzip Martin's stored gzip just for it. Browsers always send gzip.
    The P14 profile now sends `Accept-Encoding: gzip` on tiles (check type `gzip_sha256`). A reply must be labelled
    gzip, is decoded under the 8 MiB body cap, and must equal readiness's capture of the decoded tile. Rows keep wire
    `bytes` and add `decoded_bytes`. P13's profile stays frozen on `sha256`; each profile refuses the other's tile check.
  - **Only z13/14 centres.** The set is now the tiles a browser loads viewing each of the 20 cities at zooms 10–14: a
    4x3 viewport of 512 px tiles around the centre, every zoom weighted alike (1,200 tiles). Measured from the pinned
    national MBTiles (`.tools/national/india-basemap/20261028T143938.192467Z/basemap.mbtiles`), the gzip mean per zoom
    over these viewports is z10 56 KB, z11 40 KB, z12 155 KB, z13 244 KB, z14 110 KB. Zooms below 10 are left out:
    their tiles are 0.2–1.3 MB gzip each (z0 883 KB), which is a basemap size question of its own, not this workload's.
  - The origin still receives all 200 logical tiles/s: no edge or cache hit ratio is assumed, because staging's test
    path has no cache in it.
  - Bounded run **20261215T101708Z** (120 s, staging at pins `4fcd34abb`) passed: 33,500 offers, all sent, all
    correct, cleanup 0. Map p50 7 ms, p95 73 ms, p99 139 ms; wire mean 121 KB, decoded 363 KB. Host idle 19–44%;
    Caddy about 0.16 core and 16% of 160 MiB (it was about 0.8 core and 80% in run 20261215T100557Z); the gateway
    0.55–0.88 core. Both changes went in together, so this run does not split their effects.
  - Tests: generator 8/8 (new: gzip read, wire vs decoded bytes, uncompressed and mislabelled replies, decoded tile over
    the cap; P14 refuses an uncompressed tile check), controller 17/17; six new planted defects killed
    (`tests/performance/mutations/p14_phase4.json`, 8/8 with the earlier two).
- **D24 — Stages run detached; a cut-off controller resumes (15 Dec 2026).** Rated run **20261215T104510Z** lost the
  controller 11 minutes in: the Mac's network dropped ("Network is unreachable"), so the stage's ssh session, the
  cleanup and the run directory's removal all failed. The VM side ran on to the end. Now:
  - `oracle_load.run_stage` uploads the stage script and starts it with `setsid -f … < /dev/null`, then
    `wait_stage` polls every 30 s for `results/<stage>-samples.txt.gz` (the script's last step), counting polls that
    cannot reach the VM until the stage deadline (length + start lead + 600 s). `collect_stage` fetches and merges, and
    reads the start instant from the shard config on the VM. The summary records `controller_lost_polls`.
  - `p14_oracle.py --resume RUN_ID` finishes a run whose only error is a lost connection during its stage
    (`resumable`): wait, collect, keeper facts, cleanup, active data, assertions. The lost connection stays in the report
    as `interrupted`. Such a run's directory is kept (`cleanup: kept_for_resume`) instead of removed.
  - Rated run 20261215T104510Z, launched before this change and finished with `--resume`, **passed all 15
    assertions**. 402,600 offers (366,000 tiles), all sent and correct, 25 actors. Setup correct, write quota held,
    keeper refresh gaps 164.7–165.5 s, cleanup left 0 before and after, release and containers unchanged. Host busy
    mean 62%, max 95%. Per endpoint (p95 / p99 ms): map 65.8 / 126.3; postal_code 41.5 / 94.8; postal_neighbours
    47.6 / 89.0; postal_point 74.7 / 133.4; route_short 178.7 / 265.3; search_text 110.8 / 182.2; search_reverse
    81.4 / 124.6; search_poi 293.9 / 387.6; area and note reads and writes at most 118.0 / 190.7.
  - Against `workloads.v1.json`: postal_neighbours (120/250), area_metadata (200/500), short_route (300/800),
    forward_geocode (400) and reverse_geocode (250) are met. Tiles meet dynamic_public_mvt's 100/250 at the staging
    ingress but not immutable_tile_hit's 25/75, which is defined at the edge for a warmed immutable tile; staging has
    no edge cache in this path, so that target is not measured here. The generator was throttled at its 0.3-CPU cap
    (mean 377 ms/s across shards, max 7.9 s/s) without falling behind its 250 ms dispatch limit.
  - Tests: 32 controller tests (new: wait rides out lost connections to its deadline; the launch is detached and the
    stage ends on the file wait looks for; only a run cut off during its stage is resumable). Five planted defects
    killed (`tests/performance/mutations/p14_phase4.json`).
- **D25 — How `record.py` judges the rated run (15 Dec 2026).** Written after run 20261215T104510Z, before recording it.
  - **Budgets.** Each endpoint is judged against the `workloads.v1.json` target D24 names: map → dynamic_public_mvt;
    postal_neighbours; the six area/note reads and writes → area_metadata; route_short → short_route; search_text and
    search_poi → forward_geocode; search_reverse → reverse_geocode. A target is met only when every endpoint mapped to it
    is within both its p95 and (where set) its p99. postal_code, postal_point and relation have no adopted latency target
    and are recorded without a verdict. immutable_tile_hit is `not_measured` (edge target, no edge on this path). Targets
    the workload does not reach (long routes, matrices, browser targets) are `not_exercised`. The error budget
    `dynamic_5xx_timeout_fraction_max_exclusive` (0.005) is judged too, over every non-tile row. The recorder refuses
    when its verdicts differ from these statements; a budget that fails would be recorded as failed, not hidden.
  - **Geography.** Rows carry no case id, so the recorder rebuilds each public row's case from the schedule (the
    generator's `assignment`: case `k mod n`) and checks that the case's endpoint is the row's. Minimums, set at
    recording time after the run, not before it: tiles from all 20 cities; postal from every circle in the pinned
    source (23); routes from at least 10 cities (half of the 20; readiness rejected 20 of the 44 candidates with
    `ROUTE_ACCESS_REJECTED` or `NO_NEARBY_ROAD`, leaving 24 in 15 cities); search from at least 10 places, where a place
    is a corpus point more than 25 km from every earlier place (14).
  - **`engineering_only`.** P14 reports carry no such field; the rated/bounded stage plays that part. The recorder
    refuses any stage other than `rated` with 1800 s, and any report that sets `engineering_only`.
  - **Interruption.** Only D24's resumed shape (one `RemoteError` during the `rated` stage) is accepted.
  - Seen in passing: shards 1–5 each logged one Node `TimeoutNegativeWarning` (a timer given -6 ms, clamped to 1 ms).
    Neither schedule wait in `mixed-public-load.mjs` can pass a negative delay, so its source is not traced. No offer
    went unsent, so none passed the 250 ms lag limit; left as is.
