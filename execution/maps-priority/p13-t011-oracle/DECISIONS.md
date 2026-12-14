# Decisions taken while the user was away (13 December 2026)

The user asked for best decisions while away for two hours, with each decision noted. None widens a source, identity,
operator or production gate.

- **D1 — Oracle placement for P13-T011.** Keep every v8 workload, latency, interference and correctness number; replace
  only the local 7-CPU fixture placement with the VM's: deployed staging stack as serving, candidate container
  1 CPU / 768 MiB / 256 MiB scratch, generator container 0.5 CPU / 256 MiB. The VM has 4 CPUs, so serving, candidate
  and generator share cores (no cpuset pinning); this is what the original "explicit quotas separate from serving
  pools" asks for, enforced by cgroup quotas rather than disjoint cores. Not a capacity rating.
- **D2 — Expected answers.** The local fixture had independently known tile bytes and route. On staging the expected
  tile hashes and route are captured once on the VM at readiness and every later answer must equal them; any change
  during the run is a failure.

## D3 — 25 actors are five clients, not one (13 December 2026)

**Observed:** bounded run 20261213T052140Z. All load came from one host-network generator, so the gateway saw one client.
About half of all map requests were answered 429 (12,288 of 24,000 in baseline). The source is the Maps gateway's
per-client public budget (`MAPS_GATEWAY_PUBLIC_CLIENT_RPS`, default 100/s, ApiGateway `application-maps.yml`).

**Decision:** keep the limiter unchanged. It is the production protection against one client, and the frozen workload is
25 actors, not one client at 205/s. Split the workload into 5 shards of 5 actors at 41/s (exactly one 1-route + 40-map
cycle per second). Each shard runs in its own capped container (0.2 CPU, 128 MiB) on the stack's `ingress` network.
Caddy sees each shard as a separate peer and forwards its address, so the gateway budgets each shard separately. The
shards together offer the frozen 205/s from 25 actors, within 512 in flight in total. Stage percentiles are computed from every shard's
response rows together, using the generator's nearest rank. On retained real data this matched the generator's own p95/p99 exactly.

**Not done, and why:**
- Raising the staging limit would weaken a security control.
- Bypassing the gateway or Caddy would not measure the serving path.
- Spoofing `CF-Connecting-IP` is impossible by design: Caddy trusts only Cloudflare ranges.

**Open for the user:** whether 100 requests/s per client is the intended public budget once Cloudflare caching is in front.
This is not a P13-T011 blocker.

## D4 — direction set ids are content ids (13 December 2026)

**Observed:** route answers whose route ids, coverage and gate were all identical carried a different top-level `id` on
every request. The national and regional producers hashed the whole set, including each route's `computed_at_utc`.
The ordinary directions handler already hashed only route ids, coverage, source release and gate.

**Decision (production-correctness):** add one `routing.SetID`, used by all three producers. An AST guard in
`internal/routing/set_id_test.go` fails any `DirectionSet` producer that does not use it. P13-T011's expected-answer
check (D2) then compares the whole answer, including the set id, with no extra normalization.

## Open observations (not decided, recorded for the user)

- **O1 — a place search answered 504 in the first full check after a deploy.** National check 20261213T050714Z
  (osm 9097126317) ran about 6 minutes after the deploy. The same pair (place_search + release_headers) failed once on
  2026-12-06, also right after a deploy. Both reruns passed. The release service logged no failure in that minute, and
  the check goes through Cloudflare, so the 504's origin (Cloudflare, gateway or search) is unknown. Next step: record
  the response's `Server`/`CF-Ray` and the gateway's request id in the check on any 5xx, so the first recurrence names its hop.

## D5 — Valhalla's tile cache is per thread, never synchronized (13 December 2026)

**Observed:** bounded run 20261213T061511Z. Once 25 actors sent concurrent routes, `valhalla_service` 3.9.3 aborted
with `double free or corruption (out)` 40 times in 10 minutes. Every route after readiness answered 503, and the aborts
stopped when the load ended. The routing-speed fix had turned on `global_synchronized_cache` with 2 worker threads;
the single-client latency checks never ran routes concurrently, so they could not show it.

**Decision (required for production):** the cache stays unsynchronized, the build recipe's own setting. Each of the 2
threads gets 512 MiB, keeping 1 GiB in total inside the 2 GiB limit, and both slots stay. Shipped as 71b47632c. That
the synchronized cache causes the abort is a hypothesis. The next run under the same load decides it: zero engine
restarts confirms it; any restart reopens it.

**Lesson:** a latency check with one client is not a concurrency check. P13-T011's load is the first gate that sends
concurrent routes to the engine.

## D6 — generator warm-up per stage; the candidate runs at the lowest priority (13 December 2026)

**Observed:** bounded run 20261213T065928Z (after D5). Valhalla did not restart once, and every request after readiness
was correct. Two kinds of slowness remained:
- The first 10 s of every stage was slow, baseline included, with no build running: route p95 410–490 ms, map p99
  258–809 ms in that 10 s slice. The readiness timeouts fell in its seconds 0–16. Each stage starts five fresh
  generator processes that open new TLS connections.
- Healthy and exhausted route p95 stayed at about 180–260 ms for the whole window, against about 120–158 ms in
  baseline, although the builds ran only 12.5 s and 6.6 s. The cause is unknown.

**Decision:**
- Each stage runs 10 s longer and measures latency after that warm-up. Warm-up requests are still counted and must
  all be correct.
- The candidate runs with `--cpu-shares 2 --blkio-weight 10` on top of its quotas, so serving always gets CPU and disk
  first. This is the right isolation for a background build in production; the quotas alone left contention to the
  scheduler.

**Still open:** the slower routes through the whole healthy and exhausted windows. If they recur after D6, the
per-slice timing and the release service's `country_directions` durations for those windows come next.

**Result after D6 (bounded run 20261213T072055Z):**
- Every stage was fully correct: zero failures, readiness included.
- Zero container restarts, and every absolute budget passed.
- Only interference failed: route p95 210 ms healthy and 199 ms exhausted, against 139 ms in baseline.
- The release service's own `country_directions` durations show the same rise: p50 about 130–150 ms against about
  98 ms in baseline and about 85 ms in recovery, lasting minutes after a build of about 13 s had finished. The slowdown
  is in the engine path, not the generator; its cause is unknown.
- Candidates to test, in order: host memory pressure or page-cache eviction of graph tiles when the candidate image
  starts (measure `free` and the valhalla container's major faults across a window), then CPU steal on the shared VM
  (`/proc/stat` steal before and after).

## D7 — shards share one schedule from one start instant (13 December 2026)

**Observed:** bounded run 20261213T091106Z, with the new per-second resource sampler beside every stage
(`resources` in report.json, raw `<stage>-samples.txt.gz`):
- The candidate does not explain the slowdown. Recovery, with no candidate at all, had route p95 208 ms and readiness
  235 ms, against 138 ms in baseline; exhausted, with its candidate, had 160 ms.
- No resource moved with latency: zero CFS throttling for every serving container, steal under 1% on average, host
  about 45% busy on 4 CPUs, no major faults, the release service's 361 MiB access index fully resident with no refaults.
  Valhalla used 0.33 cores in every stage.
- The release service's own `country_directions` durations follow the client's numbers within about 5 ms, so the time
  is spent in the release service and the engine. Each route holds one of 2 engine slots for its readiness check
  (`/status` and a canary route), then makes 4 attempts (`attempts=4 avoided_edges=21`: 3 retries avoiding denied
  edges), each a `/route` call and path traces.
- The cause is the generator's arrival pattern. Since D3, each of the 5 shards ran its own clock, so each shard's one
  route per second sat at a random phase fixed for the whole stage. Latency follows how closely those phases cluster:
  in readiness all 5 fell within about 60 ms and every shard's route p50 was 182–200 ms; in healthy the one isolated
  shard had 86 ms and the 4 clustered shards 116–145 ms; in run 20261213T072055Z recovery, with every gap at least
  45 ms, all shards had 82–97 ms. Colliding routes queue for the 2 engine slots.

**Decision:** the frozen policy is one generator offering 205/s, which spaces routes evenly 200 ms apart. The shards
now partition exactly that schedule: shard k sends global offers k, k+5, k+10, … at g/205 s from one start instant
(`shard.startAtEpochMs`, read from the VM's clock and set 20 s ahead), with kind, tile and actor taken from the global
offer number. A generator test checks the 5 shards' offers equal the single generator's, routes 200 ms apart, and a
missed start fails visibly (`shard_start_missed`). The candidate start and the sampler windows are timed from the same
instant. This restores the frozen workload; it does not ease any budget.

**Production finding (O2; addressed by D10):** route latency is sensitive to concurrent routes because every request
spends engine-slot time on a readiness canary and rediscovers the same denied edges over 3 retries. With random
public arrivals, collisions will happen. Caching the readiness proof briefly (as the graph `stable` check already
does) and reusing denied edges found for the same request shape would cut engine calls per route; both need their own
design and tests. The per-request canary is the larger and simpler win.

**Result after D7 (bounded run 20261213T092829Z):** every stage fully correct, zero restarts, every absolute budget and
both interference bounds pass. Route p95: baseline 108.2, healthy 117.0 (+8%), exhausted 110.4 (+2%), recovery
107.4 ms. Map p95: 8.0, 8.7 (+9%), 9.3 (+16%), 7.6 ms. Per-shard route medians 81–85 ms in every stage. Only the
bounded baseline's duration and rate fail, as expected. Candidates as before (healthy built in 12.7 s; exhausted
refused ENGINE_CHECKPOINT_FAILED, 0 scratch left, exits 1 1, nothing sealed). The full rated run is next (Phase 2).

**Full run 20261213T094311Z (first attempt):** stopped at baseline. The generator refused all 5 baseline shards
(`workload_or_evidence_unavailable`): its duration cap was exactly 1800 s, and D6 makes the baseline stage 1810 s. The
cross-language test missed it because it overrode the duration with 1 ms. Fixed: the cap is 1800 s plus at most 60 s of
warm-up, and the test now gives the generator every stage at the length the controller runs it (planting the old cap
refuses the 5 baseline shards). Nothing else changed before the rerun.

**Full run 20261213T094627Z (after the cap fix):** 23 of 25 assertions pass, with no errors and cleanup removed:
- Every stage is fully correct (371 050 baseline offers over 1800.0 s, all 25 actors, rows equal offers in every stage).
- Every absolute budget passes, the healthy candidate built in 12.4 s, and the exhausted one was refused visibly with
  nothing sealed.
- Active data is unchanged, and no serving container restarted.
- Both interference bounds fail on route p95: healthy 138.0 and exhausted 137.3 ms against 107.9 ms baseline (+28%).
  Map is within bound (9.1 and 9.3 against 8.1 ms).

The candidate is not the cause:
- Baseline was flat for all 30 minutes (route p50/p95 per minute 82–84/103–110 ms).
- From the healthy stage on, routes ran at about 107/133 ms, recovery included (133.3 ms with no candidate).
- Valhalla's CPU stepped from 0.335 to about 0.41 cores at the start of the healthy stage's load, before its
  candidate started. Routes sent in that stage's seconds 2–14, before any candidate existed, had p50 118 and p95 157 ms,
  against 84 and 112 ms in the same seconds of baseline.
- The state then held through exhausted and recovery.
- Release, gateway and proxy CPU did not move, and there was no throttling or steal.
- In the two shorter runs (091106Z, 092829Z) Valhalla stayed at 0.33 cores in every stage.

**Open (O3):** after the 30-minute baseline, Valhalla entered a state costing about 25% more CPU per route, and it
persisted. Its cause is unknown. Candidates to test: the engine's per-thread tile cache or allocator state after
sustained load (D5 changed the cache), and the minutes between stages (the controller fetches and compresses about
371 000 rows on the VM). The interference assertion cannot pass while serving latency shifts without a candidate.
It is not eased.

## D8 — Valhalla's cache budget counts both readers per thread; freed search memory stays in the process (13 December 2026)

**Observed** (probe `scripts/performance/valhalla_state.py`, evidence under `evidence/P13/P13-T011/valhalla-state/`):
- The costly state persisted after about 40 minutes idle: 78.6–91.2 ms of Valhalla CPU and 6,367 page faults per short
  route.
- `perf` attributed the top 10% of Valhalla's time to the kernel's `ptep_clear_flush`, reached through write faults
  (`do_wp_page → wp_page_copy`) from `EdgeStatus::GetPtr` and `SetDestination`. Every route was faulting in about
  25 MiB of fresh zero pages.
- After a plain restart: 64 ms and about 55–95 faults per route.
- Valhalla's source (3.5.1 and master): every search allocates its per-tile edge-status arrays fresh and frees them at
  the end. With `clear_reserved_memory` it also frees and reallocates its label vectors. Whether that memory comes back
  from the heap or as fresh kernel pages depends on glibc's trim and dynamic mmap thresholds, which follow heap history.
  That matches a state that switched once and persisted.
- A long national route (Delhi → Bengaluru, 2.9 s, refused for access after 3 attempts) took Valhalla from 480 MiB to
  1.68 GiB. A second (Mumbai → Kolkata) peaked it at 1.91 GiB of its 2 GiB limit.
- valhalla_service gives every worker thread a graph reader in its loki stage and its thor stage, each with its own
  cache. D5's 2 × 512 MiB was really 4 × 512 MiB = 2 GiB. **D5's memory test was wrong**: it counted one cache per
  thread.

**Decision:**
- `ServingCacheBytes` (and the Python deriver) is 256 MiB per reader, with `ReadersPerEngineThread = 2`, so 4 caches
  take 1 GiB. The deploy test now requires slots × readers × cache + 1 GiB ≤ the engine limit; planting 512 MiB fails it.
- Valhalla runs with `GLIBC_TUNABLES=glibc.malloc.trim_threshold=134217728:glibc.malloc.mmap_threshold=33554432`.
  Fixed thresholds stop the dynamic adjustment, keep each search's arrays (all under 32 MiB) on the heap, and keep up
  to 128 MiB of freed top memory per arena for reuse. A deploy test pins the value; removing it fails.
- `clear_reserved_memory` stays on: the 100,000-label cap bounds memory, and with the tunables the reallocation reuses
  heap memory.
- New serving document sha256 `85171d9e…`, in the testdata and `config/deploy/national-services.json`.

**Verify after the ship:**
- The probe shows the tunables in the live process, and faults per route stay low after long routes.
- Then the full rated run.

**After D8 shipped** (pins 30a590f43, deploy 20261213T120159Z): `valhalla_state.py` showed the tunables live and the
cache at 256 MiB. After the same two long routes, peak memory was 1.58 GiB (was 1.91), with no OOM kill, and Valhalla
settled at 50–73 faults and about 65 ms of CPU per short route.

**Full run 20261213T120407Z:** 24 of 25 assertions pass.
- Interference passes: route p95 healthy 114.6 and exhausted 110.8 against 109.1 ms baseline (+5%, +2%); map 9.1 and
  9.7 against 8.8 ms (+3%, +10%).
- Valhalla used 0.33 cores in every stage. The 1800 s baseline offered 371 050 requests, every one correct.
- Candidates behaved as required, active data is unchanged, and nothing restarted.
- **Readiness failed:** 780 of 8 200 requests, all in the first 14 s (707 map timeouts, 36 map 500s, 7 map 502s,
  19 route timeouts), then none. The run started about 5 minutes after the deploy recreated every container. In those
  seconds the Java gateway used 0.96 cores against its 1-CPU cap and was throttled 1.36 s per second. With one CPU the
  JVM picked the Serial GC and 2 JIT compiler threads, which competed with requests for that CPU during warm-up.
- This is a production defect, not a harness artefact. The first public traffic after every deploy meets a cold
  gateway. It is the likely cause of O1, the single 504 in the first check after a deploy.

## D9 — the gateway gets 2 CPUs (13 December 2026)

**Decision:** the gateway's compose `cpus` goes from 1 to 2. It is a limit, not a reservation. The second CPU gives the
JIT compiler and GC threads room to run while requests are served. `tests/deploy/test_operate.py` GatewayCapacity requires at least 2
(planting 1 fails it). Not chosen:
- A post-deploy warm-up request burst: real traffic would still meet a cold JVM after any restart.
- `-XX:TieredStopAtLevel=1`: it lowers steady-state speed.

**Verify:** ship, then start the full run within minutes of the deploy, as this one did. Readiness must pass cold.

**Correction (after the ship, pins cbba0d6b9):** the statement that 2 CPUs would make the JVM pick G1 was wrong. The
live gateway shows `cpu.max 200000 100000` and still `UseSerialGC = true`, `CICompilerCount = 2`. The JVM's
server-class rule also needs about 1792 MiB of memory, and the gateway has 896 MiB. The change still removes the
throttling seen in run 20261213T120407Z, which is what the full run started minutes after this deploy tests.

**Full run 20261213T140345Z — all 25 assertions pass** (pins cbba0d6b9, deploy 20261213T140304Z, started about
3 minutes after the gateway was recreated):
- Readiness: 8 200 requests, all correct. During its warm-up the gateway used up to 1.62 cores (mean 1.14,
  throttled 19 ms/s against 1 361 ms/s at the 1-CPU cap), so D9 is confirmed cold.
- Baseline: 1800.0 s, 371 050 offers (≥ 369 000), 25 actors, every row correct. Route p95/p99 107.4/119.8 ms, map
  7.8/11.4 ms.
- Interference: healthy route 113.1 (+5%) and map 8.7 (+12%); exhausted route 110.4 (+3%) and map 8.2 (+5%). Bound
  +20%.
- Recovery: route 105.9 ms, map 7.4 ms.
- Candidates: healthy built in 12.7 s within quota. Exhausted refused ENGINE_CHECKPOINT_FAILED with 0 scratch left,
  exits 1 1, the `--resume` retry rejected, and nothing sealed.
- Active release and every user table unchanged; no serving container restarted; cleanup removed everything.

Scope: Oracle staging at the frozen v8 workload and budgets, with the VM placement (D1) and shards (D3, D7). Not a
production capacity rating (`capacity_rated` false).

## D10 — O2: share the readiness proof briefly; repeated routes skip known retries (13 December 2026)

Measured from the release log on Oracle (10,901 country routes since the 14:01 deploy): every route took 4
attempts with 21 avoided edges. Each one also ran its own readiness check, a canary route through Valhalla. So one
user route cost 5 searches and 4 path traces: a canary, then 3 searches that Valhalla answered over source-denied ways,
then the allowed one.

Changes (`internal/routinggraph`):

- **Readiness:** a country pool answers checks from one successful proof for `CheckReuse` = 1 s from when that check
  started. Concurrent callers share one check. A failed check is never reused. Every engine response is still
  verified against the pinned graph (`profileCallMedia`).
- **Source-denied retries:** a country pool remembers where a request's retries ended (`source_avoid_memo.go`:
  avoided edges and retry count, at most 1,024 requests). The key is the exact request: graph, points, profile,
  vehicle, ferry exclusion and alternatives. A repeat sends the same search as the last retry, once. Every returned
  edge is still checked against the source policy. Refusals and engine failures are not remembered. Requests with
  routing controls are never remembered.
- **Logging:** `country_directions` logs `readiness_reused` and `avoid_reused`.

Tests: `TestCountryReadinessProofIsSharedBriefly`, `TestRepeatedCountryRouteStartsFromKnownAvoid`,
`TestRememberedAvoidKeepsTheRetryContract`, `TestAvoidMemoIsBounded`. Nine planted defects each went red:
- inclusive window
- reused failure
- no single flight
- a waiter ignoring its context
- alternatives kept on a remembered start
- ferries dropped from the key
- memo aliasing
- an off-by-one bound
- remembered failures

Not fixed here: the first time any route is asked for, it still pays its retries. The lasting fix is to build the
original-source access policy into the Valhalla graph, so Valhalla never returns denied ways. That needs a national
graph rebuild.

**After D10 shipped** (pins `abc7d2f9c`, deploy `20261213T155225Z`, 70/70). The probe (`valhalla_state.py`, 60 routes
at 5/s, the same probe and settings as after D8) gave:

| | after D8 (settled) | after D10 (settled) |
|---|---|---|
| Valhalla CPU per route | 65.0 ms | 17.7 ms (−73%) |
| Route p50 / p95 | 126.5 / 147.2 ms | 72.5 / 95.5 ms |
| Page faults per route | 50–73 | 49–50 |

No failures and no restart. The release log over the 180 probe routes:
- 1 route took 4 attempts (the first ask).
- 179 took 1 attempt from the remembered state (`avoid_reused=true`), with the same 21 avoided edges.
- 150 reused a readiness proof; 30 ran a fresh check, about one per second.

Evidence: `evidence/P13/P13-T011/valhalla-state/20261213T1552*.json` and the two settle probes after it.

**Bounded rated load after D10** (run `20261213T184517Z`, `p13_oracle.py --baseline-seconds 300`, engineering-only;
the full harness, workload and budgets with a 300 s baseline instead of 1800 s). Exit 2: the only failing assertions are
`baseline_duration` and `baseline_rate`, which a shortened baseline always fails. Everything else passed:
- no failed requests;
- both interference bounds held;
- active data was unchanged;
- cleanup was `removed`.

Route latency compared with the passing acceptance run `20261213T140345Z` (before D10):

| Stage | route p95 / p99 before | after D10 |
|---|---|---|
| readiness | 132.0 / 157.5 ms | 60.0 / 71.4 ms |
| baseline | 107.4 / 119.8 ms | 50.7 / 59.3 ms |
| healthy candidate | 113.1 / 133.0 ms | 49.6 / 63.7 ms |
| exhausted candidate | 110.4 / 126.2 ms | 50.2 / 60.1 ms |
| recovery | 105.9 / 120.9 ms | 49.8 / 60.0 ms |

Map tile p95 is unchanged (6–13 ms). The acceptance record stays on run `20261213T140345Z`, because this run is not an
acceptance run.
