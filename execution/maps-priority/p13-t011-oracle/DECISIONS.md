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
