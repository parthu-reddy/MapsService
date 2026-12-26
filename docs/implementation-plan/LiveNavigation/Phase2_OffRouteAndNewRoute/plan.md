# Phase 2: off route and new route

**Goal:** leave the route and get a new one by itself, going the way the car is going.

## The server learns the direction

Without a direction, the engine may start the new route on the wrong side of the road or with a U-turn. Valhalla takes a `heading` for a stop and uses a
tolerance of 60° by default ([reference](https://valhalla.github.io/valhalla/api/route/api-reference/)).

- The directions request gets an optional `heading` (whole degrees, 0 to 359) for the **first stop only**. Any other place is refused.
- It must reach the engine on every path: the JSON request and the protobuf one used when a private road is avoided (`sourceAvoidRequest`,
  `controlledRequest`), and the search from the nearest open road (`openRoads`). A path that forgets it would silently turn the car round.
- It becomes part of the key that remembers avoided roads (`avoidKey`) and is not written to a log.
- The contracts, `directions.ts` and the Go request change together. No old shape is kept.
- The page sends it only above 3 m/s. The engine takes it as a wish: with no road that way it uses another (32 of 32 requests got a route, also with 400°, so our
  server refuses what is not 0 to 359). A route can still fail because of the direction, so after "no route" or a private road the next request leaves it out.

## When the page asks

The rules are in `apps/web/src/navigate/reroute.ts`, and all their numbers in `REROUTE` at its top.

- After the trip has been `off_route` for **4 seconds**, not before. In the replay a false "off the route" is nearly always over after 2 s. Coming back cancels the request.
- One route only (`alternatives: false`), from your position to the stops not yet reached, with the same way of travel and ferry choice.
- **At most one request in 15 seconds,** also after an answer and after a press. After a failure 15, then 30 seconds. The third failure in a row stops it, and
  **Try again** appears. "Busy" counts as a failure. A longer `Retry-After` of the service is kept.
- Nothing is asked while the position is worse than 50 m or older than 3 s, while standing still, without a connection, or with the page hidden. A trip that began beside its
  route asks only when more than 100 m away.
- The old route stays on the map, greyed, until the new one is there. The new one is dropped if you are more than 60 m from its first 500 m.
- **A map version that changed during the trip ends the asking.** The first plan wanted to read the capabilities again. That cannot help: the live page is pinned to one
  version, and only a reload gives another. The page says so, and the old route still works.
- A request ends after 12 s, and with End, arrival, a hidden page or a lost connection. It is never sent later with an old position.
- Without a connection the old route and turns still work, because they are in the page. The page says that a new route comes when it is online again.
- A new route is shown and read out once: "New route.", then its first turn.

## What it costs the server

Counted by `scripts/navigate/replay.mjs` over 200 made-up drives a row, 26 December 2026:

| Trip | Requests |
| --- | --- |
| One wrong turn | 1, at most 9 s after being 60 m away |
| Ten minutes on other streets, new routes go on in the car's direction | 21 (median), 25 at most |
| Ten minutes of ignoring routes that want to turn round | 38, the most there can be is 40 |
| Ten minutes with a service that is always busy | 3 |

- **Phones on one mobile network can share a limit,** because the gateway counts by network address. Four requests a minute from each phone leaves room for many.
- **For the engine:** two requests at a time. If a driver leaves the route once in ten minutes, 100 drivers ask for one route every 6 seconds. That is an estimate, not a measurement.
- **The bad case** is a route that touches private roads: one request can search up to four times, and more from the nearest open road, within 4 s.
- **Directions for others come first.** If "busy" answers rise after this phase, lengthen the 15 seconds before adding engine capacity.

## The logs on the way

| Where | What it writes for one directions request | How it was checked |
| --- | --- | --- |
| Page | Operation, stage, run, time, a cause from a fixed list. At the end of a trip the seconds in each phase and the number of routes asked for | `trip-privacy.test.mjs` looks for the digits of every position |
| Front proxy | Nothing: `Caddyfile.cloudflare` has no `log` | Read |
| Java gateway | Path; for a lost backend the route, cause class and time. No body | Read, at the commit in `deploy/java-integration.json` |
| Go release service | Counts, times, causes | Read; `TestTheDirectionsLogHasNoHeadingAndNoPlace` |
| Route engine | A number, `POST /route`, status, size | Ran the pinned engine on the India graph: 45 requests, also failed ones and with the slow-request limit near zero. No position in its output |

The position is in the body, never in the address, so an outside proxy that writes addresses does not see it. Cloudflare's own handling was not checked.
