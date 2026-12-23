# Phase 3 checklist

Pitfalls: CP-027, CP-028, CP-095, CP-102, CP-111, CP-124, CP-126.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P3.1 · Opus** (after P1.7): Fix the startup document's schema in `contracts/openapi/maps-v1.json` and write the
      failing Go tests: all sections, ETag and 304, follows a release switch, at most 16 KiB, same refusal codes,
      identical shape from all three servers.
- [x] **P3.2 · Sonnet** (after P3.1): Implement the shared Go function and use it in the three servers.
      `make contracts-test`.
- [x] **P3.3 · Sonnet** (after P3.4): Remove the two deleted names from the gateway's `release-discovery` pattern on
      `codex/maps-production-integration`, with tests. Opus opens the PR in P3.9. Deploy order: Maps first, then the
      gateway.
- [x] **P3.4 · Sonnet** (after P3.2): Client: one `startup()` replaces `publicStartup`, `attachNational` and the
      `capabilities` call. Move the validators, do not copy them. Move every other reader listed in plan §3.1, then delete
      the `search-options.json` and `attribution.json` routes. **Keep `v1/context` and `v1/sets/`.**
- [x] **P3.5 · Opus** (after P3.4): Replace the asset pre-pass with the `verified://` handler, drop `cache:'reload'`,
      and rewrite the `tests/map/assets.test.mjs` cases: only checked bytes are delivered (style, sprite, glyph, font),
      one download each, one forced retry on a mismatch.
- [x] **P3.6 · Sonnet** (after P3.5): Preconnect, preload the MapLibre worker, and load the editor and private tools
      with `React.lazy`.
- [x] **P3.7 · Sonnet** (after P1.7): Compress web files in the Vite build and serve them precompressed; keep gzip copies
      in the assets service. Change both Caddyfiles and their tests together.
- [x] **P3.8 · Sonnet** (after P3.6, P3.7): Startup logs on client and server, `budgets.json`, and the `phase3` checks
      with planted defects.
- [x] **P3.9 · Opus** (after P3.3, P3.8): Review, especially the integrity path. Run affected suites, commit, then hand
      `ship-to-staging` to a Sonnet agent. Measure on staging and judge the budgets. `PROGRESS.md` and lessons.

## Record, 22 December 2026

- **Startup document (P3.1, P3.2):** one Go package, `internal/releasebootstrap`, mounted by all three servers. Two facts the plan missed: the
  context's expiry changed on every request, so the ETag could never match (it now moves in steps of 1/24 of the window); and a context is only
  issued when every backend probe has passed, so the features need no edge call. 9 of 9 planted server defects caught
  (`tests/foundation/mutations/liquid_glass_startup.json`).
- **Gateway (P3.3):** commit `8ad37f8` on `codex/maps-production-integration`, local. The two removed names are refused; a new test sends the
  document through the running gateway and gets its 304, ETag and `no-cache` back unchanged. The refused-name test was seen failing with an old
  name put back. Deploy Maps first, then the gateway.
- **Client (P3.4, P3.5):** `map/startup.ts` and `VerifiedAssets` in `map-assets/load.ts`. A refused document leaves the static map working
  without search, PIN lookup and directions. MapLibre only warns about a font it cannot load, so the verifier reports failures itself.
- **Lazy tools (P3.6):** AreaStudio, RoadPanel, the metadata inspector and the analysis panels load when needed. No preconnect: tiles and assets
  come from the page's own origin.
- **Serving (P3.7):** `.br` and `.gz` copies come from the Vite build, because the web files are mounted into Caddy, not built into its image.
  Content-named files and the versioned MapLibre worker are now kept for a year; everything else is revalidated; `/.vite/` is closed. Checked on
  the real Caddy image, including that a missing file is never stored under a script's name. The worker is downloaded once in Chromium and in
  WebKit with a disk cache.
- **Budgets (P3.8):** initial JavaScript 84.3 KiB of 300. **That is not like for like:** the page still asks for the map chunk at once, so a
  second limit counts it: 400.2 KiB of 410, against 468 KiB before. MapLibre alone is about 309 KiB, so 300 is out of reach for the total.
  The recorder now uses a browser profile on disk, because WebKit's throwaway profile has no cache and made every warm load look cold.
- **Browser suites repaired:** five suites had gone stale before phase 3 and failed on the old commit too. The area fixtures built the app for
  real sign-in while serving a fixture session; the overlay fixture's CSRF token had the wrong length; the start-up page tests expected
  one status line; and two saved-area and two road tests expected private drafts to stay visible after a refusal, which the app
  stopped doing in November. Phase 3 itself had broken one: `tests/metadata` could not find the moved `json-members.ts`.
- **Found by the browser tests:** a layer filter changed while tiles were loading was dropped (CP-134). Fixed in `Workspace.tsx`.

Known and left: `stack.py` rebuilds the web files only when `apps/web` changes, so an edit to a `scripts/dev/*.mjs` plugin alone would not
reach staging. The CI/CD session owns that file.

## Staging, 22 December 2026 (23:34 to 00:00 UTC)

Shipped as `cc3bb479e` with ApiGateway `8ad37f8` ([PR #13](https://github.com/parthu-reddy/ApiGateway/pull/13), open for review). Checks run
51198934738 (206 s), images run 51199575302. The repository was public from 23:34:20 to 23:43:19 UTC. The vulnerability scan was refused for
billing, so these images are not scanned.

Medians of five visits from this Mac, all 20 visits good. The host was quiet except for macOS's `fileproviderd`, which used one of ten processors.

| | Before | Now | Limit |
|---|---|---|---|
| Desktop, first visit: first tile request / ready | 12.4 / 13.8 s | 4.9 / 6.9 s | 3.0 s first tile |
| Desktop, first visit: map load event | not recorded | 6.8 s | 5.0 s |
| Desktop, repeat visit: first tile request / ready | 9.7 / 10.7 s | 1.0 / 2.0 s | 1.5 s first tile |
| iPhone profile, first visit: first tile request / ready | 10.6 / 11.2 s | 2.7 / 3.5 s | 3.0 s first tile |
| iPhone profile, first visit: map load event | not recorded | 3.4 s | 5.0 s |
| iPhone profile, repeat visit: first tile request / ready | 10.4 / 11.1 s | 1.0 / 1.2 s | 1.5 s first tile |

`liquid_glass_ux.py phase3 --report` passes **4 of 6**. One request before the map, no asset twice, bundle and contract pass. Open:

- **`budgets`, desktop first visit.** All five visits miss both limits. The recorder makes desktop Chromium draw on the processor (SwiftShader).
  In a new profile that blocks the page for 0.8 to 2.2 s while WebGL starts. The same browser with its default graphics, five visits alternating
  with the recorder's settings: first tile request after 2.5 to 2.9 s, against 4.6 to 5.1 s. The limits stay as they are. The map load event is
  not yet measured with default graphics.
- **`compressed`, `basemap.json`.** 3.1 KB, sent without compression. `internal/publicmaps` now serves both JSON files as gzip when asked. Two
  planted defects were caught. Not deployed yet.

Not judged: a first run stopped when leaving the page took over 6 s, and a second was stopped by hand. Test suites of another session were running
on the Mac. The timeout did not recur in five tries and one full run; its cause is not known.

### Second measurement, 23 December 2026, 00:32 UTC

The user chose to ship the `basemap.json` fix with phase 4, so staging still ran `cc3bb479e`. The recorder now loads desktop pages with the browser's
default graphics (`451a142a0`). All 20 visits good. `fileproviderd` again used one processor.

| Five visits, lowest to highest | First tile request | Map load event | Ready |
|---|---|---|---|
| Desktop, first visit | 2.6, 3.0, 3.1, 3.3, 3.5 s | 4.2 to 5.3 s | 4.3 to 5.4 s |
| Desktop, repeat visit | 0.9 to 1.0 s | 1.6 to 1.7 s | 1.7 to 1.8 s |
| iPhone profile, first visit | 2.2 to 3.0 s | 2.8 to 3.8 s | 2.8 to 3.9 s |
| iPhone profile, repeat visit | 0.9 to 1.1 s | 1.1 to 1.2 s | 1.1 to 1.3 s |

**3 of 6 pass.** The desktop miss is smaller than with SwiftShader but real: three of five visits are over 3.0 s and one map load is over 5.0 s.

- **Cause found, fixed, not deployed.** After the startup answer the page waited about 0.35 s with nothing to load. React holds back content for
  300 ms after showing a Suspense fallback, and the workspace went through one although its chunk had arrived. It is now drawn at once. On the
  live site with only the web files replaced, four visits each: 355 to 382 ms before, 43 to 62 ms after. This alone may not bring the slowest visit
  under 3.0 s.
- **`single_round_trip`** fails for one of 20 visits. On the iPhone profile the account check is cut off once and starts again 1 ms to 0.3 s later;
  this time it began just after the startup answer. The map does not wait for it. Why WebKit cuts off the first one is not known.
- **`compressed`** waits for the ship.
- Pan, zoom and rotate ran at 30 frames a second, against 60 in the 23:53 UTC run of the same build, so the
  difference is the Mac and not the site. Phase 4 must measure this again before it judges its frame floor.

### Third measurement, 23 December 2026, 02:26 and 02:30 UTC: 6 of 6

The user approved shipping the page-start fix alone: `8fbb93fc1` on `main`, receipt `ship/20261223T022425Z-ship.json`, checks run 51226102554, publish run
51226638263 (no image built). The repository was public from 02:14:29 to 02:20:23 UTC. The scan run 51227062771 was refused for billing, so the images
are not scanned. The Liquid Glass phase 2 session shipped and measured; the phase 4 session judged both reports again with the gate, with the same result.

| Five visits, lowest to highest | First run, 02:26 | Second run, 02:30 | Limit |
|---|---|---|---|
| Desktop, first visit: first tile request | 2.70 to 3.28 s (3 of 5 over) | 2.18 to 2.46 s | 3.0 s |
| Desktop, first visit: map load event | 5.4 to 7.6 s (all over) | 3.28 to 3.74 s | 5.0 s |
| iPhone profile, first visit: first tile / map load | within limits | 2.04 to 2.38 / 2.69 to 3.09 s | 3.0 / 5.0 s |
| Repeat visits: first tile request | within limits | 0.64 to 0.83 s | 1.5 s |
| Gate | 5 of 6 | **6 of 6** | |

**The first run is kept as the first failure.** The connection was slow then: the same nine tiles (2,702 KB) took 2.0 to 4.4 s, against about 1.0 s before
and after the second run. Why it was slow is not known. So the limits hold on a normal connection from this Mac; **a desktop visitor on a slow one still
misses them**, mostly because of the 2.7 MB of first tiles. Pan, zoom and rotate ran at 60 frames a second, so the 30 before was the Mac.

Reports (worktree `liquid-glass-phase2-6b177c`, `evidence/P03/liquid-glass-phase3/`): `20261223T0226Z-staging-page-start` (SHA-256 `986ec60e5431…`) and
`20261223T0230Z-staging-page-start-2` (`c5a8e70b5041…`).
