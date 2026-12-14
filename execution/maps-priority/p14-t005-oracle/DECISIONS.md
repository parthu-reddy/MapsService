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
