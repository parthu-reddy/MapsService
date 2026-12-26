# Phase 1 validation

The files named here are written in this phase. Unit tests are the main proof; one browser journey covers the screen.

```bash
node --test tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
node scripts/navigate/replay.mjs
python3 scripts/testing/mutate.py tests/map/mutations/navigate.json --out DIR
python3 scripts/e2e/navigate.py
```

## V1. Replayed drives

`replay.mjs` runs `progress.ts` and `trip.ts` over made-up drives and exits 1 if a line below fails. Seeds are fixed, 200 drives for each row, one position
a second, on the recorded Bengaluru route and on synthetic shapes (a loop, a crossing, a hairpin, parallel roads 15 m apart, 32,000 points).

| Drive | Must hold |
| --- | --- |
| On the route, 10 m noise | "Left the route" is never said. The next turn is right in at least 99% of positions. Progress never goes back over 50 m |
| On the route, 25 m noise | At most 1 drive in 200 says "left the route" wrongly. Judged on roads more than 100 m apart |
| A wrong turn, 60 m or more away | Found within 10 s of being 60 m away, in every drive |
| Driving the route backwards | Found within 10 s |
| 60 s without a position, then 800 m further | `waiting` after 10 s; the right turn within 3 positions |
| The end of the route | Arrival said once, never more than 80 m early |
| Any drive | Time left never grows by more than 5 s while on the route and moving; one position costs under 2 ms (p95) on 32,000 points |

A turn within 30 m of the car counts as right on either side of it: the noise alone moves the car past it and back. Noise of 10 m means that about two thirds of the
positions are nearer than that, and an error lasts some seconds.

Reported, not judged: roads 15 m apart, and with 25 m noise roads 40 m apart (the hairpin). The page cannot tell them apart.

## V2. Privacy, as a test

In `tests/map/trip-privacy.test.mjs`, a whole fake trip with a marked coordinate. The test fails if the digits of that coordinate appear in a
request, the address, `history.state`, `localStorage`, `sessionStorage` or a console line. It also fails if a watch is open before Start or after any end.
The only exception is the body of a directions request after *New route from here*.

## V3. Planted defects

`tests/map/mutations/navigate.json`, run with `scripts/testing/mutate.py`. Each must make its own test fail: off the route after one position; the search looks at the
whole route; the direction is ignored; the watch stays open after End; the screen lock is not asked for again; an old position is accepted.

## V4. One browser journey

`tests/e2e/navigate/trip.spec.ts`, tagged `routes` and `location`, on `webkit-ios-emulated`. It is not in `maps-live`, because a trip needs no account and no
Docker: the page runs from its sources and `fixture.ts` answers with the recorded Bengaluru route. The street picture in it is made up. It does: get a route, press Start, feed positions, see the turn change, leave the route, press New route, arrive.
Axe finds nothing serious in light and dark (`accessible.spec.ts`). The first page load asks for no file of the driving view.

## Not proved here

Real positions, the real screen lock, heat and battery. Only N1.11 shows them, and it is reported as a person's observation.
