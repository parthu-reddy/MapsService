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
- The page sends it only above 3 m/s. If the engine finds no route with the direction, the page asks once more without it.

## When the page asks

- After the trip is `off_route`, not before. Coming back to the old route cancels the request.
- One route only (`alternatives: false`), from your position to the stops not yet reached, with the same way of travel and ferry choice.
- **At most one request in 15 seconds.** After a failure 15, 30, then 60 seconds. After three failures it stops and shows **Try again**. "Busy" counts as a failure.
- Nothing is asked while the position is poor, while standing still, or with the page hidden.
- The old route stays on the map, greyed, until the new one is there. The new one is dropped if you are no longer near its start.
- A release that changed during the trip (`RELEASE_MISMATCH`) is answered by reading the capabilities again once, then asking again.
- Without a connection the old route and turns still work, because they are in the page. The page says that it cannot find a new route yet.

## What it costs the server

- **For each driver:** at most 4 requests a minute, against a limit of 60 for each visitor. Phones on one mobile network may
  share an address. Whether they then share that limit depends on how the gateway makes its client key: **not checked yet** (N2.6).
- **For the engine:** two requests at a time. The measured engine time is 58 ms (median) and 740 ms (p95), without our own checks. If a driver leaves the route once in
  ten minutes, 100 drivers ask for one route every 6 seconds. That is an estimate, not a measurement.
- **The bad case** is a route that touches private roads: one request can search up to four times, and more from the nearest open road, within 4 s.
- **Directions for others come first.** If "busy" answers rise after this phase, lengthen the 15 seconds before adding engine capacity.

## The logs on the way

Follow one request from the browser to the engine: the edge proxy, the Java gateway, the Go service, the engine. Check that none logs a body or a position, including on
an error. A finding is fixed before this phase ships. If the gateway needs a change, it goes to its own repository as the project rules say.
