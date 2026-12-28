# Phase 1: tiles that recover and say why

Model: Opus for the page (1.1 to 1.4); Sonnet for server, gateway and tests (1.5 to 1.9)
Review: Opus, new context

## Goal

A tile that fails is asked for again. If it still fails, only that spot is missing, the page says so, and the server's log holds the cause.

## Page

New `apps/web/src/map/tile-retry.ts`, a plain unit without React: it gets the map, a clock and a random source, so tests need no browser.

| Event | Now | New |
| --- | --- | --- |
| Tile fails with a network error, a broken-off or undecodable answer, 408, 429 or 5xx | Whole map "didn't load" | Ask again after about 1, 2, 4 and 8 s, each with random spread, through `map.refreshTiles(source, [{x,y,z}])` |
| Tile fails with another 4xx | Same | No retry; counted as missing |
| Tile leaves the view, or the style is replaced | — | Its retry is dropped |
| Browser comes back online | — | Missing tiles in view are asked for at once |
| All retries used | — | Map stays usable; small message "Part of the map didn't load" with Retry, which asks only for those tiles |
| No tile at all arrives on the first load | "didn't load" at once | "didn't load" after two retries, about 3 s |
| Style, sprite or glyph fails | "didn't load" | Same as now |

- `map.refreshTiles` may reload good tiles of the same address set; at most 6 addresses go into one call, so a server under load is not flooded.
- `refreshTiles` marks an empty failed tile as one that has data. MapLibre then drops the coarser tile in its place and keeps the failed one when it leaves the view. `tile-retry.ts` sets it to "loading" instead; `tile-retry-maplibre.test.mjs` checks that against MapLibre's own code.
- `idle` fires with failed tiles. "Ready" must then not hide the message.
- Elevation keeps its own handling.
- **Reproduced on the live page, 28 December 2026**: one refused request for one tile, asked for once and never again; the whole map said "didn't load".

## Server (`internal/publicmaps`)

- Lines 490 and 537 record the cause in a summary of their own (`tile_failures.go`): `martin_unreachable`, `martin_status`, `unexpected_encoding`, `too_large`, `read_failed`, `not_gzip`, `empty_answer`, `deadline`. `httpapi.DependencyFailure` writes one line per call, too many during an outage. No tile address, URL or free error text.
- A 200 with no bytes is `empty_answer`: 503 with `no-store`. Only Martin's own "no tile" answer is an empty tile.
- The first failure is logged at once; the others of the same 10 s are counted into one line.

## Gateway (ApiGateway, branch `codex/maps-production-integration`)

The two per-second refusals (lines 181 and 196) log like the directions refusal beside them: stage `client_rate` or `total_rate`, at most once per client and interval, never the client's address.

## Not in this phase

The limits themselves. No refusal of a tile was seen, so there is no reason yet to change them; the new logs will show it.
