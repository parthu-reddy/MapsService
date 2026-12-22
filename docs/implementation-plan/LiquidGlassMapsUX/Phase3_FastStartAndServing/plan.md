# Phase 3 — Fast start and serving

**Goal:** the map should start drawing almost at once. Today the first tile is requested 8.7 s after navigation,
because the startup requests and then 42 asset downloads run before MapLibre exists (README facts).
Comfort starts with not waiting. This phase owns the Go startup endpoint, the client startup path and the asset loader. It changes no visible design.

## Current chain (read 22 December 2026)

The deployed site is built with `VITE_PUBLIC_MAP_RELEASE`, so it takes the national path in `main.tsx`'s `App`.

1. `attachNational()` (`apps/web/src/map/national.ts`) awaits `publicStartup()` (`GET release/bootstrap`, which returns only a
   version and a base path).
2. It then awaits, one after another, `v1/context`, `v1/sets/{hash}/graph/capabilities`, `search-options.json` and
   `attribution.json`.
3. `Workspace` effect → `verifyAssets()` (`map-assets/load.ts`) downloads and hashes all 42
   assets, two at a time, with `cache:'reload'`.
4. `new MapGL(...)` → MapLibre downloads style, sprite and glyphs **again**, then tiles. Its worker module loads at
   about 16 s.

Hashed assets and tiles are already served `immutable` (`internal/publicmaps/hosting.go:500,539`,
`internal/mapassets/assets.go:335`), but `cache:'reload'` ignores that, so a warm load downloads every asset again and still
pays for the serial chain.

## Design

### 3.1 One startup document (Go, rewrite in place)

`GET /api/v1/release/bootstrap` returns everything the client needs to construct the map, in one bounded response
(≤ 16 KiB):

- The release context that `v1/context` returns today (same fields, same validation).
- The route capabilities, search options and attribution notices that the next three requests return today.
- The asset release manifest (`release.json` content: asset base, TileJSON URL, per-file SHA-256 and MIME).
- The capability summary (`features.*.available`/`reason`) that `/api/v1/capabilities` returns.

It is served with a strong `ETag` over the document bytes and `Cache-Control: no-cache`, so a warm load revalidates
with a 304. It follows the active release pointer exactly as the separate endpoints do.

**`v1/sets/` and `v1/context` stay.** Search, directions and PIN codes are served under `v1/sets/{hash}/`, and the release
service probes `context` at startup (`internal/releasestartup/start.go`).

`search-options.json` and `attribution.json` are deleted once everything that reads them uses the bootstrap document. On
22 December that was `apps/web/src/map/country.ts`, `national.ts`, `scripts/deploy/national_services_check.py`,
`scripts/national/verify_compact.py`, `scripts/searchindex/actual_local.py`, `tests/e2e/serve-workspace.mjs` and
`tests/e2e/regional/country-workspace.spec.ts`. List them again before starting. Their two names then leave the gateway's
`release-discovery` pattern.

Three servers answer `bootstrap` and must return the same shape: `internal/nationalrelease/server.go` (live),
`internal/regionalmap/regional.go` and `internal/releasestartup/start.go`. Build the document in one shared Go function. The
browser caps this response at 1,024 bytes (`publicStartup`): raise that to 16 KiB in the same change.

The client `ReleaseClient` is constructed from this document in one step. `publicStartup`, `attachNational` and the
App `capabilities` call merge into one `startup()` that validates each section with the existing checks
(`checkRouteCapabilities`, release pin checks). They are moved, not duplicated.

### 3.2 Verify-on-use instead of verify-then-download

Integrity stays absolute: MapLibre never receives an asset byte whose SHA-256 has not been checked against the
manifest. The order changes:

- Keep the exact-file-set check on `release.json`. Drop `cache:'reload'`, so immutable assets come from the browser cache and
  are hashed again after they are read. On a mismatch, fetch that one file once more with `cache:'reload'`, then fail.
- Register a MapLibre `addProtocol('verified', …)` handler. Style, sprite, glyph and font-face URLs are rewritten to
  `verified://<path>`. MapLibre 6.15 downloads font-face files itself through `transformRequest`
  (`font_face_manager.ts`), so they need the rewrite too; a test proves that a changed font byte is refused.
  The handler fetches once, hashes, compares, and hands the bytes to MapLibre. On a mismatch it rejects that request with a typed error. The app's existing `error` handler then reports "Map resources could not
  be loaded…", as today.
- The style JSON (one small file) is fetched and verified first, because it decides what else loads. Everything
  else is verified in parallel as MapLibre asks for it.
- Tiles keep their current `transformRequest` origin and prefix allow-list in `Workspace.tsx`.
- `tests/map/assets.test.mjs`'s "exactly two in-flight bodies" contract is replaced, not kept beside the new one, by:
  "every byte delivered to MapLibre was hash-checked; a mismatched byte is never delivered; each asset is downloaded
  exactly once".

### 3.3 Shell first, data second

- `index.html` renders the glass shell skeleton immediately. That is the static CSS for the search pill and control
  cluster, which phase 4 builds. The skeleton is visually stable, so nothing jumps when React mounts.
- Add `<link rel="preconnect">` for the tile origin and `<link rel="modulepreload">` for the MapLibre worker
  (`setWorkerUrl` with a Vite-emitted URL), so the worker no longer loads at 16 s.
- Code-split the editor and private tools (`AreaStudio`, `RoadPanel`, terra-draw, `metadata/*`, `AnalysisPanel`,
  `RelationsPanel`) with `React.lazy`. They load only when a signed-in user opens Studio or the account menu.
- Compress the web files (JS, CSS, HTML, SVG) once, in the Vite build (they are mounted into Caddy at `/srv`, not in its
  image), and serve them with Caddy's
  `file_server { precompressed br gzip }`. This costs the busy 4-core host no CPU per request, unlike `encode`. Style JSON,
  glyphs and fonts come from the assets service: store a gzip copy beside each in memory at startup, as
  `internal/publicmaps/hosting.go` does for tiles. The SHA-256 stays that of the decoded bytes. Never compress tiles again.
  Change `deploy/Caddyfile.cloudflare` and `deploy/Caddyfile.production.example` together.

### 3.4 Budgets (recorded in `budgets.json`, checked by the gate)

| Metric (staging, measured from the same host as the phase 1 baseline) | Baseline | Budget |
| --- | --- | --- |
| First tile request, cold | 8.7 s | ≤ 3.0 s |
| First tile request, warm | to measure in phase 1 | ≤ 1.5 s |
| Map `load` event, cold | ~13 s | ≤ 5.0 s |
| Serial requests before `new Map` | 4 | ≤ 1 (the bootstrap) |
| Initial JS (compressed): entry and static imports | 478 KiB | ≤ 300 KiB |
| Startup JS (compressed): that plus the preloaded map chunk | 468 KiB | ≤ 410 KiB (MapLibre alone is 309 KiB) |
| Asset bytes downloaded twice | all style assets | 0 |

## Logging

Every startup stage the client runs (`startup`, `style_verify`, `asset_verify`, `map_load`) emits the structured
`operation/stage/run_id/elapsed_ms/error_kind` line used elsewhere (`docs/development/TELEMETRY.md`). The Go
bootstrap logs its own stage and elapsed time with the request ID. No URLs with release IDs appear in error text.

## Out of scope

The visual shell itself (phase 4). Tile-content changes (phase 8).
