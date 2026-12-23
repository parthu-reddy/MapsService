# P14-T004 decisions

Written 16 December 2026, before any P14-T004 run. Every limit below was read in the pinned source named beside it.

- **E1. One controller, two procedures.** `scripts/performance/p14_oracle.py` gets a procedure table:
  - `P14-T005`: the adopted small_pilot mix. Unchanged: 6 shards, users 481–486, a 30 s warm-up and stages
    `bounded`/`rated`.
  - `P14-T004`: the source smoke mix, read from `production-workload.v1.json` `validation.source_500_rps_smoke`.
  `--procedure` picks one. Both share readiness, the keeper, the stage runner, cleanup and resume. The generator
  (`mixed-public-load.mjs`) gets a frozen `p14-t004` profile beside `p14-t005`. There is no second controller or
  generator.
- **E2. Mix and schedule.** 425 map, 50 postal, 20 route and 5 write offers per second: one 500-slot cycle
  (`oracle_load.cycle`), with offer g sent at g/500 s from one start instant (CP-112). 60 s gives exactly 30,000 offers:
  25,500 tiles, 3,000 postal, 1,200 routes and 300 writes. Inside each kind, the cases are the same as P14-T005's:
  - tiles: D23's z10–14 browser viewports of 20 cities, read with gzip;
  - postal: three endpoints over D21's 60-PIN sample;
  - routes: D21's corpus and seeded urban candidates that readiness routed;
  - writes: area create, area update and area note, in rotation (D2).
  No search, area reads or relations are in this mix.
- **E3. No warm-up.** The source says 500 rps for 60 seconds. Every one of the 30,000 offers counts for the errors,
  the zero-5xx condition and latency. Cold connections and caches are part of the smoke as the source defines it. The
  generator's `maxDurationMs` for `p14-t004` is 60,000.
- **E4. Ten shards.** Read in ApiGateway `19826b6` (`MapsGatewayFilter`, `MapsGatewayProperties`, `application-maps.yml`):
  - The gateway counts each client in **fixed one-second windows**: 100 public and 30 private requests/s per client,
    within totals of 1000 public and 100 private.
  - 495 public offers/s over 6 shards would be 82.5/s each. The generator may send up to 250 ms late (`maxLagMs`), so
    one window could take about 103 and the gateway would answer 429 to correct work.
  - Ten shards send 49.5 public/s each, half the limit. Writes are 0.5/s per shard, against the private 30/s.
  - The public total of 495/s is under 1000.
- **E5. Ten load users, one per shard.** Seeded Dev customers 481–490 (D13's rule, the next four numbers).
  - The relay's write quota is 60 per actor per **calendar minute** (`internal/identity/java_store.go` `AdmitActor`,
    `date_trunc('minute', …)`, `identityQuota` write = 60).
  - 5 writes/s over 10 users is 30 a minute each. Setup adds 4 before the start, and the ACL probes' cross-user
    updates add 3 more (E7), so at most 37 fall in one calendar minute. That stays below D4's 40 and `load_users.PER_USER_WRITE_LIMIT_PER_MINUTE`.
  - With six users it would be 50 a minute plus setup, too close to 60.
  - Each shard owns one user and holds its session (D19/D20 unchanged). P14-T005 keeps its six users: its profile
    takes the first six.
- **E6. In-flight cap 48 per shard.** All tiles go through the gateway to the public backend, whose pool holds at most
  512 connections (`application-maps.yml`, ApiGateway `19826b6`). 10 × 48 = 480 stays inside it, so the generator
  cannot itself force a pool wait. At 500/s with T005's p99 near 150 ms, normal in-flight work is about 75.
- **E7. Sampled ACL correctness is probed under load, in each shard, as its own population.**
  - After setup, each shard writes its user's fixed area A, its etag and its note id to `/results/acl-<index>.json`.
    At the start instant it reads every peer's file.
  - Inside the 60 s window, each shard sends 10 probes, one every 6 s starting at 2 s plus 0.4 s × shard index, so 100
    in all. (First written as 0.5 s; corrected before any run: at 0.5 s shard 9's tenth probe would fall at 60.5 s,
    outside the window, giving 99. The code, the recorder and Phase 4 validation item 12 use 0.4 s.) They rotate:
    - `acl_area_get_foreign`: GET a peer's area with this user's session. Expected 404 `NOT_FOUND`.
    - `acl_note_get_foreign`: GET a peer's note. Expected 404 `NOT_FOUND`.
    - `acl_area_put_foreign`: PUT a peer's area with the peer's etag, this user's session, CSRF and an idempotency key.
      Expected 404 `NOT_FOUND`.
    - `acl_area_get_anonymous`: GET this user's own area A with no cookie. Expected 401.
  - The peer of probe j is user (index + 1 + j mod 9) mod 10, never itself.
  - The expected answers were read in source: `internal/areas/saved_http.go` and `internal/metadata/http.go` map
    `access.ErrNotFound`/`ErrDenied` to 404 `NOT_FOUND` and `ErrUnauthenticated` to 401 `AUTHENTICATION_REQUIRED`.
  - Probes are not in the 500/s mix, and their rows never enter the mix's counts.
- **E8. Lost acknowledged writes are read back.**
  - After the window, once every offer has ended, each shard GETs every area and note its user holds, paced at 10/s:
    - an acknowledged area must be at its acknowledged revision. A higher revision is allowed only when an update to it
      ended without an answer, and is counted `uncommitted_answer_unknown`.
    - an acknowledged note must be at revision 1;
    - every area A, which only the foreign PUT probes target, must still be at revision 1.
  - The answers are `readback` rows.
- **E9. Each row carries its case index** (`case`, which is k mod n for public kinds). This is the P14-T005
  Phase 4 lesson. The recorder checks the index against the schedule and uses it for geography.
- **E10. Generator caps start at P14-T005's: 0.3 CPU, 256 MiB and 96 pids per shard** (ten shards cap at 3.0 CPU).
  Phase 3 may change only the placement: CPU, memory, pids and in-flight. Acceptance does not change. Phase 3 records
  every change as a decision.
- **E11. Can the host carry it? Estimated, not verified.** This scales P14-T005's measured per-role cores (run
  20261215T104510Z, 220/s) to this mix:
  - gateway about 1.0 core, public 0.4, proxy 0.35, Martin 0.2, Valhalla 0.8 (four times the routes), release 0.4,
    database and edge 0.15. Services come to about 3.3 cores.
  - The generator, at T005's 3.8 ms CPU per request, would take about 1.9 cores. It shares the VM (user choice, 14 Dec).
  - That is about 5.2 cores of demand on a 4-CPU host. Expect saturation, longer queues, and possibly 429
    `ROUTING_BUSY` (2 engine slots with a 250 ms wait, `internal/routinggraph/pool.go`) or 429 `AREA_BUSY` (2 handler
    slots).
  - The smoke measures what happens. The estimate decides nothing.
- **E12. The run of record is the first `smoke` stage.** `p14_oracle.py --procedure P14-T004 --seconds 60` runs
  stage `smoke`. Any other length runs `bounded`, which is engineering only.
  - The first smoke run after Phase4_Smoke/validation.md is committed is the run of record, whatever its result.
  - A second smoke run is allowed only if the first produced no complete result for a reason outside the service
    (controller lost and not resumable, VM unreachable). Both runs are then reported.
  - A failed smoke is recorded as failed.
- **E13. Probes and read-back wait out a busy refusal (Phase 3, bounded run 20261216T033230Z).** That run's data was
  re-derived with the recorder scaled to 20 s.
  - Three of the 30 ACL probes and one read-back GET were answered 429 `AREA_BUSY` by the saved-area handler's two
    admission slots. After the window, all ten shards read back at once.
  - A busy refusal says nothing about ACL or about a lost write, but each of them failed its gate as unassessed. That
    is a tooling defect, not a service result.
  - Each now waits as `Retry-After` says and asks again: a probe only while the 60 s window allows, at most 4
    refusals; the read-back at most 60 refusals a shard. Refused attempts are counted on the probe row and the
    read-back block, and reported.
  - A probe or read-back whose final answer is not the expected one still fails item 12 or 13 as fixed:
    validation.md is unchanged. This changes the tool, not the thresholds. Phase 3's "placement changes only" did not
    foresee a tooling defect, and its validation says a wrong tool must be fixed.
- **E14. Bounded run 1's other findings change no placement.**
  - In its 20 s, the host was 94% busy on average.
  - The services answered about 320/s at p50 near 1.3 s on every endpoint, tiles included.
  - The generator was not the limit: dispatch lag p95 31 ms against the 250 ms bound, event-loop utilisation 0.34,
    and throttling 4% of its cap time.
  - By Little's law 500/s × 1.3 s is about 650 requests in flight. That exceeds the 480 cap (E6), which stays under
    the gateway's 512-connection pool, so 3,552 offers were dropped as `unsent_capacity`. Raising the cap would only
    move the queue into the gateway pool. More generator CPU would take CPU from the services that are already
    saturated.
  - So the caps stay. As E11 estimated, the co-located 4-CPU host does not carry 500/s, and the smoke will measure
    and record that.
- **E15. The generator moves to this Mac (user, 16 December 2026; `docs/development/INPUT-DECISIONS.md`).** It
  supersedes the co-location of E1/E10/E11 for the next P14-T004 run. The shards run as node processes on the Mac
  against the public origin through the temporary H28-LOAD rule, and the services stay on Oracle. The first run of
  record (`20261216T035907Z`, failed) stays recorded. A new run is a new placement, not a retry of E12's run, and its
  limitations name the internet path and the boundary difference. Step one is measuring the Mac-to-VM path against the
  mix's need.
  - **Path measured first, and it cannot carry the mix (16 December 2026).** `scripts/performance/path_probe.py` timed
    downloads from the VM over the existing ssh path (uncompressed, VM to Mac, the direction responses travel):
    - 1 stream, 3 × 100 MB: 4.2, 4.6 and 14.4 Mbps (`evidence/P14/P14-T004/path-probe/20261216T054444Z-path.json`);
    - 4 streams, 3 × 4 × 25 MB: median 18.0 Mbps, best 26.9 Mbps (`…/20261216T055149Z-path.json`);
    - TCP connect RTT, median 78–99 ms.
    The mix needs about 448 Mbps of response bodies alone: the smoke's raw rows give a mean tile of 129.6 KB of gzip
    wire bytes × 425/s = 440.5 Mbps, plus postal 5.2, routes 2.2 and writes ≈ 0. The best sample is about 17 times
    short, enough for about 30 offers/s. The rule was therefore not requested and the controller was not adapted.
    A Mac-hosted generator could only run a much smaller mix, which would not be P14-T004. The next step is the
    user's: a same-region OCI generator VM, or a faster link for the Mac.
- **E16. No separate generator host is available for now (user, 16 December 2026).** Asked whether to rerun from a
  new OCI VM in the same region, the user answered: "I don't have 'OCI VM' for now." A same-region generator host is
  the open input (OG28 HumanResponsibility H28-GEN) that blocks a passing rerun. The run of record
  `20261216T035907Z` stays failed, the ledger stays at 485/507, and no further P14-T004 load run is started.
- **E17. One rerun with the generator on the Food Delivery VM (user, 16-17 December 2026).** The user allowed it for
  this one P14-T004 rerun only. Food Delivery containers that Maps does not use may be stopped for the run window and
  started again afterwards. In this session, on 17 Dec, the user answered "Yes, allow it" to SSH access to that VM.
  - Path, measured first with `path_probe.py --via` (a private forwarded agent; the key stays on the Mac), from the
    food VM to the Maps VM in the same region (ap-hyderabad-1):
    - 1 stream, 3 × 300 MB: 1,191-1,388 Mbps (`evidence/P14/P14-T004/path-probe/20261217T012326Z-path.json`);
    - 4 streams, 3 × 4 × 150 MB: 2,407-2,632 Mbps (`…/20261217T012333Z-path.json`).
    That is about five times the mix's ~448 Mbps.
  - The food VM before any change: 4 cores, load average about 3.0, 6 GB available, node and Docker installed. Its
    port 443 to the Maps VM is closed until the temporary rule exists.
- **E20. Trial with the cheaper generator, still on the Maps VM (user, 22 December 2026: "Yes, do all three").** Run
  `20261222T100549Z`, 50 s, stage `bounded`, so it is not a result of record and the failed row stays.
  - All 25,000 offers were sent (the run of record dropped 9,275 of 30,000). 20,380 answered 2xx, about 408/s. No answer was
    wrong and no acknowledged write was lost.
  - **Fails `source_zero_5xx`:** the proxy refused 4,070 tiles (503 `PROXY_TILE_BUSY`) and 8 API requests (503
    `PROXY_API_BUSY`). Routing refused 542 of 1,000 routes (429 `ROUTING_BUSY`). The proxy limits came on 18 December, after the run of record.
  - **Cause:** the VM's four CPUs were 99.5% busy in the window. The generator used 0.96 cores (1.53 before), the services about
    2.7: gateway 0.84, valhalla 0.55, release 0.41, public 0.32, proxy 0.30, martin 0.16.
  - Raising the proxy limits would only lengthen the queue, and answering 429 instead of 503 would only hide the refusals.
  - **Inferred, not measured:** serving all 500/s would need roughly 3.3 cores or more, so with the generator elsewhere it might
    fit, with little room. The routing refusals may remain, since they come from two engine slots. A generator on another host is
    still the open input (H28-GEN, E17). E18 and E19 are on the unmerged branch `p14-t004-food`.
- **E21. Measured again on the live release: it cannot pass, so no second run of record was made (24 December 2026).** Run
  `20261223T223230Z`, 30 s, stage `bounded`, generator on the Maps VM. It is an engineering reading. The failed row stays.
  - All 15,000 offers were sent, none dropped. 6,166 answered 2xx, about 206/s. No answer was wrong, no acknowledged
    write was lost, and cleanup left 0 rows.
  - **Fails `source_zero_5xx` and the 0.005 fraction:** the proxy refused 8,515 requests with 503: 8,166 of 12,750 tiles
    (`PROXY_TILE_BUSY`) and 349 API requests (`PROXY_API_BUSY`). Routing refused 317 of 600 routes (429
    `ROUTING_BUSY`). Some ACL probes met the same refusals, so `acl_sample_correct` failed too.
  - **Cause:** the four CPUs were 99.3% busy. Mean cores: gateway 1.09, generator 0.88, valhalla 0.69, release 0.37,
    proxy 0.25, public 0.17, martin 0.08.
  - It answered less than E20's trial (206/s against 408/s). A shorter window with no warm-up and a gateway restarted four
    hours earlier could explain that (inferred, not tested). Neither run is near 500/s.
  - **What it waits for:** a generator on another host (H28-GEN), which would free about 0.9 core. By E20's estimate the
    services alone need 3.3 cores or more, so either a larger VM or less gateway CPU per tile is probably needed as well.
    No change that was ready tonight fixes this. The search-index warm-up (`5b166d595`) does not touch this mix, which has no search.
