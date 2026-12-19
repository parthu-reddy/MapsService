# P14-T017 decisions

Written 17 December 2026 before any P14-T017 run, with no contact with the staging VM. Each fact below was read in the
source named beside it.

- **K1. What "the cache" is on staging, and how it fails.**
  - Deployed caches (deploy/compose.production.json, compose.cloudflare.json): Cloudflare's edge cache, Martin's tile
    cache (configured `cache_size_mb: 0`, so off), the host's page cache, and PostgreSQL shared_buffers in both clusters
    (maps PostGIS 18.7; Nominatim PG16, shared_buffers 512 MB, max_connections 40). Private reads answer
    `private, no-store` and are never cached.
  - The postal Valkey cache with its singleflight refill (`internal/postal/cache.go`) is **not deployed**: spatial has no
    `MAPS_POSTAL_DSN_FILE`. Postal answers come from the release service's in-memory index. The drill therefore cannot
    exercise that refill and says so; it is not a blocker (the procedure needs a cache that can fail, not that one).
  - The generator connects to the proxy on the ingress network and bypasses Cloudflare, so every origin read is already
    an edge miss (as in P14-T005).
  - **The failure:** `sync; echo 3 > /proc/sys/vm/drop_caches` at 15 s before each burst
    (2 s was too short: dropping 18 GB took 6.6 s in calibration 1). It evicts every tile, MBTiles
    page, Valhalla tile, Nominatim and PostGIS data page from the page cache. It is reversible by itself (the cache
    refills from disk) and needs no restore. shared_buffers are not evicted: that would need DDL (an extension) or a
    database restart, which the procedure does not ask for and which would break the active release. Stated as a limit.
- **K2. Fallback limits, frozen as they are in code** (the "refill strategy" is admission, not a cache feature):
  - gateway: 100 public / 30 private rps per client, totals 1,000 / 100, a 512-connection backend pool;
  - spatial pools (`database.SpatialPoolConfig`): MaxConns 2, statement_timeout 750 ms, lock_timeout 250 ms; private
    areas use two such pools; the saved-area worker has 2 slots → 429 AREA_BUSY, Retry-After 1;
  - Java relay admission 64 slots; read handler 5 s → 503 AREA_UNAVAILABLE / 504;
  - Nominatim: 40 connections. These are the limits the drill must not breach (gate 4).
- **K3. Three drills in one 1,500 s run, during rated traffic.** At 20%, 7/15 and 11/15 of the measured window (330 s,
  730 s and 1,130 s after the shared start). Each drill: drop (K1), then at the instant every shard fires 20 requests
  of each hot public key at once: one map tile, one postal, one search, one route (each kind's first case). No private
  read is in the burst (K10). 6 shards × 80 = 480 synchronised misses per drill on top of the 220/s rated traffic.
- **K4. The retry flood.** A burst request refused 429 or 503 is re-sent at once, ignoring Retry-After, up to 3 times.
  That is the worst client: up to 1,920 requests per drill.
- **K5. Explicit shed** is a 429 or 503 carrying a finite refusal code. Anything else that is not a correct 200 is an
  unexplained failure.
- **K6. Database collapse** is judged from one reading a second from 20 s before to 120 s after each burst
  (`cache_drill.py`, one `psql` session kept open per database: a `docker exec` per reading timed out on the cold disk): every reading
  succeeds, client connections stay below max_connections − 3 (the superuser reserve), and neither database container
  restarts.
- **K7. Private/public mixing.** Public burst answers must set no cookie and never say `private` (a private burst read,
  if one is ever re-enabled, must answer `private, no-store`). The ACL probes (one per 10 s per shard, P14-T006's clock) must never answer 2xx, and at least
  half of each impact window's probes get their expected refusal. After the run, an anonymous request for a private
  area through Cloudflare answers 401 and is never a cache HIT, and the hot public tile still matches its capture.
- **K8. Impact and steady windows.** The 120 s after each burst is its impact window: answers correct, unexplained
  below 0.005 per population (tiles, dynamic). The rest of each interval and the pre-drill reference are steady:
  no incorrect 2xx, under 0.005 of rated offers not answered 200 **whatever the refusal says** (tightened after
  calibration 1, where a third of rated tiles were still refused by name and the first wording would have passed), and every endpoint's p95 within its workloads.v1.json target (≥ 20 samples).
- **K11. Martin holds the basemap (F1).** `mem_limit` 256m → 4096m: archive 3,347,722,240 bytes + 256 MiB for Martin itself
  (73 MB measured). Limits then total 13 GB of the VM's 24 GB. `stack.py deploy` refuses, before changing the host, a
  basemap that does not fit (`operate.basemap_refusal`). The drill's shards get 1 CPU each (K3's burst on 0.3 CPU held
  rated offers back 340–500 ms).
- **K12. What calibration 2 corrected (run 20261218T151213Z).** No pass limit changed. The impact window starts at the cache
  drop, not at the burst 15 s later. Page cache is `Cached` − `Shmem`: shared memory cannot be dropped. A session check
  refused by name whose next check passed is a shed request, not a lost session. The slow sampler runs every 60 s.
- **K13. What run 20261218T163717Z changed (failed: gate 5).** After the second drop 14 of 2,700 dynamic requests had no
  answer (0.0052; the limit is < 0.005). All were short routes: Valhalla read its evicted graph from disk, and a country
  route could hold a slot for 18 s while the client gave up at 5 s. A country route whose stops span under 50 km now ends
  after 4 s with GRAPH_UNAVAILABLE, as every other directions handler does. No gate changed.
- **K9. Safety.** P14-T006's stress guard runs beside the drill (stops the generator if memory falls below 2,048 MiB or
  disk below 5,120 MiB, or a serving container restarts). Every fault here is self-reversing; cleanup must leave 0.
- **K10. Identity load — decided by the user on 18 December 2026: no private burst.** `area_get` is 0 in
  `DRILL_BURST`, the `p14-t017` generator profile and `record.py`. The rated traffic keeps its signed-in operations
  (about 4/s, as P14-T005), and gate 7 keeps its ACL-probe, public-answer and Cloudflare parts. The question that was
  put to the user: Every signed-in request validates its session against the
  labouffe identity service on the Food Delivery VM (`JavaAdapter.currentRelay` → `client.validate`). The private part
  of each burst (120 area reads plus up to 360 retries) sends that many validations within about a second. The rated
  traffic already does this at about 4/s, as P14-T005 did. Memory rule: the Food Delivery VM is never loaded without the
  user's OK for that use.
