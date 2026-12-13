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
