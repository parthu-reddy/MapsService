# Phase 2: mistakes and improvements

Written 26 December 2026, after the build and before any real trip. Add what the two real trips show (N2.9).

## Mistakes in the plan

- **A number in the plan came from one file.** Follow a request through every service before writing a number about it.
- **Reading the capabilities again after a new map version cannot help**, because the page is pinned to one version. Read the code of the failure before planning its repair.
- **The waits 15, 30, 60 and "three failures" did not fit together.** With three requests there are only two waits.

## Mistakes in the code

- **"Finding a new route…" stayed on the screen after the route had come**, and **a new route that begins across the way of the car said "Go to the route, 0 m"**. 440 unit
  tests passed; the browser journey found both. The unit tests had only new routes that went the way of the car. Both are tested now.
- **A planted defect survived because the same thing was checked twice.** One flag now says that the map version is gone.
- **The words before the first trip are shown once.** People who had read the old ones would never have seen that the position is now sent by itself. When such words
  change, give the note that they were read a new name (`trip-words` in `hints.ts`).

## Known limits

- A phone that is wrong by 60 m for longer than about 9 s and says 15 m still gets a needless route: 9 of 200 made-up drives behind a tunnel.
- The new route begins where the car was up to some seconds ago. At a high speed the first turn can be behind the car; the next request comes after 15 s.
- The engine takes the direction as a wish within 60 degrees, not as a rule.

## For the next phases

- Tune `REROUTE` and `LIMITS` only with `scripts/navigate/replay.mjs`, and then with what the real trips show.
- `driveWithRoutes` in `tests/map/drive.mjs` drives a trip against a made-up service. Phase 4 can use it for several stops.
- Page and server must ship together: the running server refuses `heading`, so until then every new route while driving would fail.
