# GW-05 Performance and capacity acceptance

Revision 5. This is the complete GW-05 performance acceptance contract, applied
to current identity, gateway and Maps composition. The original requirement IDs
and original procedure criteria remain unchanged.

## Required outcome

Protected Maps work must meet the adopted endpoint latency and correctness
budgets with the actual Java identity/gateway path included. Identity failure
and overload stay bounded while declared public traffic remains independent.
The original rated workload and full-duration gates retain their scope.

## Adopted targets and unresolved allocations

The current workload contract provides these engineering targets. They remain
unrated until actual measurements pass on the declared environment.

| Operation | p95 | p99 | Measurement boundary and scope |
| --- | --- | --- | --- |
| Immutable tile hit | 25 ms | 75 ms | Warm local/edge serving boundary; not full browser navigation |
| Dynamic public MVT | 100 ms | 250 ms | Same-region ingress including dependencies |
| Postal neighbours | 120 ms | 250 ms | Ingress including DB/cache; bounded summary payload |
| Area/metadata | 200 ms | 500 ms | Ingress including authentication, DB and outbox commit |
| Short route | 300 ms | 800 ms | Ingress including routing engine; declared route under 50 km |
| Long route | 800 ms | 2,000 ms | Ingress; stratified long-route corpus |
| Matrix 10×10 | 1,000 ms | Not adopted | Separate quota and declared engine request |
| Matrix 25×25 | 3,000 ms | Not adopted | Exposure remains dependent on P02 proof |
| Forward geocode | 400 ms | Not adopted | Frozen query corpus with separate relevance results |
| Reverse geocode | 250 ms | Not adopted | Frozen coordinate corpus and explicit coverage |
| First usable viewport | 5,000 ms | Not adopted | Browser navigation; additional p75 target 3,000 ms |
| Neighbour highlight | 100 ms | Not adopted | Browser update after the complete response arrives |

These are the small-pilot engineering targets at their existing boundaries.
Do not turn an edge/server target into a network-inclusive browser promise.
Warm-cache assumptions, declared payloads and source stretch targets remain in
workloads.v1.json; cold distributions must be retained and any still-unfrozen
cold bounds agreed before rated acceptance. A missing p99 target is not permission
to invent a passed threshold; report the observed distribution.

Additional adopted targets are two route alternatives p95 1,200 ms, route
metadata enrichment incremental p95 100 ms and mobile frame p95 33 ms. Desktop
16.7 ms frame time is an aspiration. The viewport profile is 10 Mbps down,
2 Mbps up, 80 ms RTT and 4× CPU slowdown. Include Java login/session UI, startup
requests, session/resource polling and private edits in affected browser timing,
long-task, layout/frame and memory observations at both hosting prefixes.

The proposed two-second validation timeout limits failure duration. It is not
the successful validation latency allocation. The Java and Maps owners must
record the allowed added identity latency and successful validation p95/p99
before accepting the combined performance result. Choose those values from
paired measurements and the existing endpoint budget.

A latency-target change needs an explicit decision in the original workload
contract. A timeout increase cannot silently relax the endpoint target.

## Step-by-step acceptance

1. Freeze exact Java/Go/browser artifacts, effective configuration, data,
   topology, operation mixture, active users and browser-tab count.
2. Measure component behavior and the full client-visible request with actual
   current authentication and resource permission checks.
3. Report queue, connection acquisition, service, Redis/DB and projection timing
   while preserving end-to-end p50/p95/p99/max.
4. Include periodic browser session/resource checks, login/refresh and the
   observed validation multiplier in total identity demand.
5. Exercise cold/warm traffic, broad users, hotspot users, grant churn and
   explicit failures with representative protected reads and writes.
6. Verify bounded overload, cancellation, revocation and recovery while public
   endpoints retain their independent contract.
7. Run each original smoke/rated/stress/soak/cache/scaling/interference gate when
   its actual prerequisites are ready. Preserve failures and dropped work.
8. Accept only the exact declared configuration and measured scope. Changed
   inputs require the impacted current result.

## Workload and resource scope

The recorded source smoke is 500 requests/second for 60 seconds with
425 tile, 50 postal, 20 route and five authenticated-write operations per second.
This total does not include unmeasured browser polling or other identity traffic.

The already-adopted small-pilot tier is 20 dynamic operations/second, 200
logical tiles/second and 25 concurrent interactive sessions. Its dynamic mix is
30% postal (6/s), 25% routes (5/s), 20% search/geocode/POI (4/s), 15% area/metadata
reads (3/s), 5% authenticated writes (1/s) and 5% bounded advanced work (1/s).
Freeze which reads/advanced operations require identity. Logical tiles, browser
HTTP requests, archive ranges and origin/cache reads are separate populations.
Actual visible tabs and passive polls add demand; 25 sessions does not necessarily
mean 25 tabs. Other tiers need their own declared rates and environment.

The later target is four CPU cores, 24 GB RAM and 200 GB disk for the declared
deployment. Shared Java heap/non-heap, Maps, databases, cache, engines, logs and
build/rollback storage all consume that envelope. It remains an unrated target.

## Correctness under performance load

- Current revoke/disable cannot be bypassed with a stale positive identity cache.
- Uncertain write retries retain original actor/body/key/precondition and yield
  one acknowledged mutation.
- Queue, thread, connection, buffer and telemetry growth stay within agreed caps.
- Canceled work releases owned capacity and cannot reopen obsolete browser state.
  Cancellation cannot undo an already committed write; preserve its receipt and
  report the lost-response uncertainty.
- Per-user/client quotas remain effective across connections and route variants.
- Public immutable routes do not acquire identity-validation calls accidentally.
- Identity recovery uses fresh current state and preserves scope boundaries.

## Evidence needed from the Java agent

Return identity validation p50/p95/p99/max, sustainable completed throughput,
queue/pool bounds, per-request dependency calls, CPU, heap/non-heap, GC, thread
and connection observations. State actual failures and stale-acceptance bounds.

Return measurements for ordinary reads/writes, poll bursts, login/refresh,
cold keys/certificates, rotation, outage, dependency recovery and replica loss.
A report must state its workload, environment, input identities and limits.

[Detailed implementation](../Implementation/PERFORMANCE-AND-CAPACITY.md) ·
[Existing requirement](README.md) ·
[Adopted workload contract](../../../../../../config/contracts/workloads.v1.json) ·
[Deployment target](../../../../../../config/operator/production-workload.v1.json)

## Error, correctness and full-capacity gates

The source smoke requires zero 5xx, with attempted/achieved mix and dropped work
visible. The adopted dynamic unexpected-5xx/timeout fraction must be strictly
below 0.005. Report 4xx, 429, denial, timeout, cancellation and dropped/unsent
populations separately so fast refusals cannot manufacture a latency pass.
Correctness/ACL errors and lost acknowledged writes must remain zero.
Build-isolation additionally requires zero normal-traffic 429, at most 20% p95
increase and every absolute endpoint target; excess stress may be explicitly
shed under its own declared acceptance window.

The nine unfinished capacity procedures retain their full preconditions:

| Original | Required scope retained |
| --- | --- |
| P14-T004 | Open-arrival 500-rps exact mixed 60-second smoke |
| P14-T005 | 30-minute adopted rated workload after recorded warmup, distinct actors and representative release |
| P14-T006 | Step stress, bounded saturation and return to the adopted baseline within frozen recovery budget |
| P14-T007 | Full eight-hour soak with rotating valid actors and periodic correctness probes |
| P14-T017 | Cache loss and synchronized hotspot refill during rated traffic |
| P14-T018 | Measured production-sized build/ingestion plus serving and builder exhaustion |
| P14-T020 | Multi-instance warm-compatible scaling, instance loss and oscillation |
| P14-T021 | Measured capacity, storage/egress/cost, actual budget and failure reserve |
| P14-T023 | Real passing version A, relevant tuning to B, rejection of stale A and current impacted B evidence |

Read the complete [OG28 original procedures](../../../../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md).
P13-T011 timing remains in its existing deferred issue queue. Existing scoped
browser measurement is not proof that every browser target was met. Monthly
availability objectives (99.95% app, 99.9% dynamic) and recovery objectives
(15-minute RPO, four-hour RTO) remain separate; short integration/load runs cannot
certify them. These targets retain their original acceptance status until verified.
