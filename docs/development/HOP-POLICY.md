# Per-hop deadline, retry and circuit policy

Adopted 26 November 2026 for P15-T021. Each row was read in the source named
beside it; `internal/platform/hop` holds the retry and breaker constants.

The rules that apply to every hop:

- **Every hop has a deadline.** No call waits on an unbounded socket.
- **Retries are rare and bounded.** A request is retried at most once, after a
  jittered pause, and only when two things hold:
  - it provably never reached the upstream (the connection was refused, the dial
    timed out, or the name did not resolve);
  - its body can be replayed.

  A request that may have reached the upstream is never retried by the edge.
  Clients retry writes with their `Idempotency-Key`. The server stores the first
  answer and replays it, so a retried write never commits twice.
- **Breakers count only transport failures.** These are a refused connection, a
  timeout or a reset. A routing attempt also ends 250 ms before the caller's
  deadline (`Policy.Reserve`, re-read every 250 ms because an upload's moving
  deadline is brought forward). An attempt the upstream never answered fails
  with `hop.ErrDeadline` and counts. Any HTTP answer is the upstream speaking: `503 ROUTING_BUSY`,
  for example, is backpressure and passes through to the client.
- **Overload fails fast.** Every hop has a bulkhead. When it is full the request
  is answered at once: a bounded 503, or 429 with `Retry-After`. It never waits in
  an unbounded queue.
- **Authority never falls back.** A request that carries a session cookie and
  cannot reach Java Identity fails 503 `AUTHORITY_UNAVAILABLE`. It is never treated
  as anonymous, never served from a cached positive decision, and never given a
  wider scope.

| Hop | Deadline | Retry | Breaker | Bulkhead | Source |
|---|---|---|---|---|---|
| gateway → edge | connect 300 ms, mTLS handshake 500 ms, response 3 s (analyses: `PROCESSING_TIMEOUT` 3–22 s from the end of the body) | none: the gateway never retries | none: the edge's listener closes while it is unready or draining, and reactor-netty then tries the next resolved replica | pool 64 connections, acquire 500 ms | ApiGateway `application-maps.yml`, `MapsGatewayConfiguration.java` |
| edge request | operation deadline 3 s from the request (or from the end of its upload) | — | — | 64 admitted requests per edge, fail-fast `ErrOverloaded` | `internal/identity/java_relay.go` (`admitted`, `javaOperationLimit`) |
| edge → PostGIS | connect 300 ms; `statement_timeout` 750 ms per pool, 5 s inside authority transactions; `lock_timeout` 250 ms / 3 s; bounded by the request's operation deadline | none in the request path (a retried transaction could repeat an ambiguous commit) | fail-fast: a lost database fails each new connection in 300 ms, and a delayed one ends at the request deadline | 2 connections per role pool; waiting acquirers are bounded by the admitted-request bulkhead and the deadline | `internal/platform/database/spatial.go`, `internal/access/access.go` |
| edge → routing engine | connect 300 ms, response header 25 s as a backstop (the gateway's deadline governs) | at most one retry, after 25–75 ms jitter, for a replayable request that never reached the engine | 5 consecutive transport failures open it for a jittered 1–2 s, then one probe; while open the edge answers 503 `ROUTING_UNAVAILABLE` with `Retry-After: 2` without dialling | 32 idle connections; the heavy-operation budget and the admitted-request bulkhead bound concurrency | `internal/edge/heavy.go`, `hop.RoutingEngine` |
| edge → Java Identity | connect 300 ms, total 2 s per call | none | 5 consecutive transport failures open it for a jittered 1–2 s, then one probe; while open, resolution fails with 503 `AUTHORITY_UNAVAILABLE` | 16 calls in flight, fail-fast `ErrOverloaded` | `internal/identity/java_client.go`, `hop.JavaIdentity` |
| edge → services door (Food Delivery's gateway, for services and chats) | connect 300 ms, mTLS handshake 1 s; the request's operation deadline (3 s; 17 s for a file, because the door gives it 15 s) less a reserve of 250 ms | at most one retry, after 25–75 ms jitter, only when the request never reached the door; a booking that may have arrived is never sent twice | 5 consecutive transport failures open it for a jittered 1–2 s, then one probe; while open, 503 `SERVICES_UNAVAILABLE` | 32 connections, 28 calls at once; 4 files at once and one for each account; one more is refused with 503 | `internal/marketplace/door.go`, `internal/marketplace/relay.go`, `internal/platform/hop/policies.go` (`ServicesDoor`) |
| edge → services door (the list of our own places) | every 30 s from one edge at a time; each page has its own deadline | the next round asks again | shared with the row above | one question at a time | `internal/businessplaces/keeper.go` |
| outbox worker → PostGIS | each dispatch transaction | jittered backoff `[d/2, d]` with `d = min(1 s·2^(n−1), 60 s)`, at most 8 attempts, then a visible dead letter | — | batches of 50, one tick per second | `internal/access/mutation.go`, `internal/outbox/worker.go` |

## Telemetry

The edge logs three structured events:

- `hop_breaker` on each breaker transition. Its stage is `open`, `half_open` or
  `closed`, and `error_kind` is `circuit_open`, `circuit_probe` or `none`.
- `hop_retry` for each retry it sends.
- `upstream_deadline` as the `error_kind` of an attempt cut off by the reserve.
- `circuit_open` as the `error_kind` of every dependency failure the breaker
  refused. The routing hop reports this through `httpapi.DependencyFailure`, and
  the identity hop through `javaCause`.

No event carries a payload, a credential or a raw upstream error text.

## Why the routing hop has a reserve

The P15-T021 drill found this on 26 November 2026; the first failure is kept in
`execution/maps-priority/nine-resilience/logs/partition-4-routing-breaker-not-opened.log`.

1. A silent partition (`docker network disconnect`) leaves the edge's pooled
   keep-alive connections to the routing service open but unanswered.
2. The gateway's 3 s response timeout raced the edge's equal operation
   deadline. Each hung call therefore ended as the caller's own cancellation,
   which the breaker treats as neutral.
3. Only calls that had to dial a new connection failed and counted. So in one
   run neither edge's breaker opened, and in the next run only one edge's did,
   while every hung request waited out its whole deadline.

The reserve makes the hop's own deadline fire first. A caller's own
cancellation stays neutral.

## The gateway's 500 ms handshake bound

In heavy-5 (26 November 2026) one request in a 16-way burst at host load 11.6 got
502 `UPSTREAM_UNAVAILABLE` from `SslHandshakeTimeoutException`. That is this
policy working as intended:

- the hop failed fast;
- the answer was attributed and bounded;
- the client may retry, idempotently for a write.

The bound is unchanged. Raising it would only make a saturated host hold
connections longer.
