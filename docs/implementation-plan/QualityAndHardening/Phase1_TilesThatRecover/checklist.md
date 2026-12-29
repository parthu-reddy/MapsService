# Phase 1 checklist

Live since 28 December 2026, 19:23 IST: MapsService `f99ab958d` with pins `fbd23734a`, ApiGateway `58e8169` ([PR #16](https://github.com/parthu-reddy/ApiGateway/pull/16), merged on 29 December).

| | Item | Model |
| --- | --- | --- |
| [x] 1.1 | Block one tile and write down what the page does: one refused request, never asked again, whole map "didn't load" (live page, Chromium) | Opus |
| [x] 1.2 | `tile-retry.ts` with clock and random source passed in | Opus |
| [x] 1.3 | Use it in `useMapInstance.ts`; retries dropped on style change, lost graphics and unmount | Opus |
| [x] 1.4 | Message and Retry for missing tiles, readable by a screen reader; seen at desktop and phone size | Opus |
| [x] 1.5 | `tile-retry.test.mjs` (8), `tile-retry-maplibre.test.mjs` (6, MapLibre's own tile code), `map-rebuild.test.mjs` (4) | Opus: the tests needed MapLibre's internals |
| [x] 1.6 | Causes in `tile_failures.go`; empty 200 is a failure; two Go tests | Sonnet |
| [x] 1.7 | Gateway refusals logged, with a Java unit test, seen to fail without each log line | Sonnet |
| [x] 1.8 | `tests/foundation/mutations/tile_recovery.json`: 19 defects, all killed | Sonnet, Opus |
| [x] 1.9 | 1.1 repeated on a local build of the new page: the hole closes after about a second; a tile that stays lost gives the message; Retry brings it; no tile at all gives "didn't load" after a few seconds | Opus |
| [x] 1.10 | `validate.py 1` passes; diff read in three rounds: three faults, then one more, then none left | Opus review |
| [x] 1.11 | User's yes; ApiGateway commit, PR and comment; ship; `validate.py 1 --live` passes; main checks pass; 1.1 repeated on the live page: the tile comes back after about a second; `mistakes_and_improvements.md` | Opus: done in the running session |

Not covered: the acceptance checks recorded with the changed files (`receipts_of.py` comes in phase 4), a lost tile in Safari and Firefox (Firefox passed the main checks), and a real outage of the tile server.
