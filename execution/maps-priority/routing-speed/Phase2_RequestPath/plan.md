# Phase 2 — request path in `internal/routinggraph` and `internal/countryrouting`

## Problem (from source)
- `Lease.Check` (verify + `/status` + canary `/route`) runs before every engine operation; one directions request runs
  it before the route and before each path inspection, and again on every source-policy retry.
- `Pool.verify` for the country pool is `countryrouting.Graph.stable`, an `Lstat` of every pinned tile and directory,
  and it also runs after every engine response (`profileCallMedia`).
- The country pool has one engine slot and route/trace operations refuse rather than wait.

## Design
1. **One readiness proof per directions request.** `directionsConfigured` runs `Check` once, then a bounded loop of
   attempts (no recursion) that reuse it. Path inspection inside that request skips its own `Check`; long legs still
   use the country chunking (chunking and checking become separate parameters of `inspectProfilePath`). Other entry
   points (`RouteProfileCandidate`, analyses) keep their own `Check`.
2. **Bounded-staleness file verification.** `countryrouting.Graph.stable` keeps the full `Lstat` sweep but a passed
   sweep is reused for at most `stableReuse` = 1 s (monotonic clock); a failed sweep is never cached; concurrent callers
   share one sweep (mutex). The graph is a read-only mount replaced only by a deploy, so a replacement is detected within
   1 s instead of on the next call. Every engine response is still followed by `verify`.
3. **Bounded engine concurrency.** Country pool slots = `CountryEngineSlots` = 2 (matches Valhalla threads, Phase 1);
   `MaxConnsPerHost` = slots. Route and trace operations wait for a slot at most `slotWait` = 250 ms, then return
   `ErrBusy` (429 `ROUTING_BUSY`) as today. `QueueSnapshot` reports waiting operations as well as pending checks.
   Regional and fixture pools keep one slot.
4. **Telemetry.** One structured line per country directions request: `operation=country_directions`, stage, attempts,
   denied edge count, slot wait, elapsed, `error_kind` — no coordinates or way ids (TELEMETRY.md).

## Unchanged guarantees
Graph identity checks, canary, source-policy per edge, retry limit (3) and avoid limit (64), deadlines, response limits
and error mapping.
