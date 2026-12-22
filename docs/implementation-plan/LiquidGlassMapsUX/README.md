# Liquid Glass Maps: from a form-driven workspace to a calm, map-first experience

Written 11 December 2026, re-verified and corrected 22 December 2026 against `main` at `67a87e301`
([what changed](#corrections-of-22-december-2026)). Nothing in this plan is implemented yet. Phases run in numeric order
unless the dependency table says a phase can start earlier. **Who does what, and how Sonnet's work is briefed and
reviewed, is in [EXECUTION.md](EXECUTION.md).** Read it before starting any phase.

## Goal

Make `maps.labouffe.in` feel effortless. The map fills the screen and stays still under the user's hand. Everything else
floats over it as liquid glass and appears only when needed. Every map interaction the product has today is kept,
including search, places, PIN codes, directions, saved routes, areas, road notes, terrain, sharing and keyboard use.
Each one becomes a direct gesture or a single tap instead of a form. The backend changes this needs (fast start,
type-ahead search, richer places and directions, saved places) are planned here too.

There is no production data or consumer (global rule 7). The old layout is deleted and replaced in one step per surface.
There is no feature flag and no old-and-new side by side. Shared primitives go into `@labouffe/ui`, so labouffe.in and
the later Ola Maps replacement reuse them (decision of 7 December 2026: one account, no duplicate UI).

## What exists today (measured 11 December 2026, source re-read 22 December 2026)

| Fact | How verified |
| --- | --- |
| The live app is a 3-column page: a 280 px form sidebar, the map, and a 250 px inspector. An 80 px header sits above them. All tools are stacked as long fieldsets in the sidebar. | the returned layout in `apps/web/src/map/Workspace.tsx`, `workspace.css`; screenshot of `https://maps.labouffe.in` |
| The first vector tile is requested about **8.7 s** after navigation. The map reports ready at about 13 s and the last resource ends at 24 s. Startup is a serial chain: `release/bootstrap` (3.7 s) → `release/v1/context` (5.0 s) → `release/v1/sets/{hash}/graph/capabilities` (5.4 s) → `search-options.json` → `attribution.json` → asset verification (7.5 s) → tiles (`attachNational` in `apps/web/src/map/national.ts`). | `performance.getEntriesByType('resource')` on the live site, cold load, in the built-in browser |
| The client downloads and hashes all 42 style assets before it constructs the map, two at a time, with `cache:'reload'`. That option bypasses the browser cache, so **every visit, warm ones included, downloads them all again**. MapLibre then fetches what it needs a second time. | `apps/web/src/map-assets/load.ts`, `tests/map/assets.test.mjs` ("exactly two in-flight bodies"), the construction effect in `Workspace.tsx` |
| Changing theme destroys and rebuilds the map (`theme` is a dependency of the map-construction effect). Every camera change uses `jumpTo` or `duration:0`. | The dependency list of the construction effect in `Workspace.tsx`; every `jumpTo` in `apps/web/src/map/*.tsx` |
| Any pan clears the selected feature (`movestart` → `setSelection(null)`). | The `movestart` handler in `Workspace.tsx`. No spec asserts the "View changed. Select a feature…" text (`git grep` over `tests`). |
| Search is submit-only and has no type-ahead. National search is Nominatim 5.3.2 (`/search`, `/reverse`, `/lookup`), and Nominatim has no prefix search. The regional index rejects `advanced_prefix`. | `internal/countrysearch/country.go:289,459-527`, `internal/searchindex/index.go:162`, `internal/discovery/english.go:20` |
| Coordinates must carry an explicit `lonlat:`/`latlon:` prefix, or the server answers `AMBIGUOUS_COORDINATES`. Inside India's bounds (lon 67–99, lat 5–38) the two orders never overlap. | `internal/discovery/query.go:68-131`, `apps/web/src/map/discovery.ts:39-41` |
| Directions return `instruction`, distances and shape indexes only. The engine response already carries maneuver `type`, `street_name`, `verbal_pre_transition_instruction` and `travel_mode`, but these are dropped. Country scope sends `alternatives:false`. | `internal/nativevalhalla/enginepb/directions.pb.go:716,730,800,877`; the `Maneuver` type in `apps/web/src/map/directions.ts` |
| `@labouffe/ui` already owns glass: `Surface` variants `glass-chrome` and `glass-overlay`, `--blur-chrome`/`--blur-overlay`, elevation with an inset highlight, motion durations and easings, and `Overlay` with `center/bottom/right/left` placements. It states "glass is a layer role, not a texture". | `FoodDeliveryAppUI/packages/labouffe-ui/src/{surface,overlay,theme.css}` at pinned commit `dadcace` |
| labouffe.in already has generic primitives that Maps needs and the package lacks: `Switch`, `Tabs`, `Select`, `ToastRegion`, `StatusPill`, `Skeleton`, `SearchInput`, `ThemeToggle`, `ScreenTransition`, `mapMarker`. | `FoodDeliveryAppUI/src/shared/ui/**` |
| 47 Playwright specs use 2,033 `getByRole` and 1,145 `getByLabel` selectors, plus 34 `.map-canvas` and 9 `.maplibregl-marker` locators (22 December). The web logic has 15 `node --test` suites in `tests/map/`. | `git grep` counts over `tests/e2e/**/*.spec.ts`, `ls tests/map` |
| 86 acceptance manifests pin `apps/web/src` files. Others pin files this plan also changes: 73 `internal/mapassets`, 61 `internal/routinggraph/directions.go`, 21 `scripts/mapassets`, 7 `deploy/Caddyfile.cloudflare` (these sets overlap). `rebind_ledger.py` and `verify_core_acceptance_audit.py` exist. | `git grep -l <path> -- 'evidence/**/manifest.json'` |
| The national styles are already baked into the asset bundle as `streets.json` and `dark.json` (since 6 December). `countryStyle.ts` is a leftover duplicate for the loopback preview. | `national_layers` in `scripts/mapassets/build.py:39` |
| The web app, fonts and style JSON leave the origin uncompressed. Only vector tiles are gzip. | No `encode` or `precompressed` in `deploy/Caddyfile.cloudflare`; `internal/publicmaps/hosting.go` |
| `typescript` 7.0.2 has no `createSourceFile`: its JavaScript API is gone. Vite 8.3.4 exports `parseSync`, which parses `Workspace.tsx` and the specs with no errors. | Run on 22 December against the installed packages |
| Directions for India refuse `alternatives:true` in the **server**, not only in the client. | `internal/nationalrelease/routes.go:38,59` |
| `capabilities` currently reports `map.available=false` and `terrain.available=false` on staging. Search, postal and routing are `RELEASE_ACTIVE`. | Live `GET /api/v1/capabilities` |
| Pitfalls that apply: CP-110 (tests that read ignored files pass locally and fail CI), CP-111 (no pushes while a ship is in flight), CP-113 (one planted-defect run per checkout, and no CI beside it), CP-010 (unambiguous accessible targets), CP-012 (reconcile overlays after style load), CP-038 (map overlays vs page banners), CP-039 (location vs coverage), CP-042 (type-check browser tests), CP-103 (shared package duplicates React), CP-104 (unlayered host CSS collides). | `docs/development/COMMON-PITFALLS.md` |

## Experience principles

1. **The map is the page.** It is full-bleed on every screen size. There is no header bar and no fixed sidebars.
2. **One floating sheet, one task.** A single adaptive sheet holds a navigation stack: Home → Results → Place →
   Directions → Steps. It is a bottom sheet with three detents (peek, half, full) on phones and a floating left card
   on desktop. Back, Escape or a swipe down pops one level.
3. **Touch the map, not a form.** Long-press or right-click drops a pin and opens "What's here": address, PIN code,
   custom areas, and directions from or to that point. Stops are pins you can drag. A tap selects a feature with a
   glowing outline. Coordinate forms move into the search box.
4. **Glass only where it floats.** Glass is used for the search bar, the sheet, the control cluster, toasts and menus.
   Content inside the sheet is solid (the package rule). Text contrast on glass is held at WCAG AA over the worst map
   colours, and this is checked by a script.
5. **Calm motion.** Sheets use springs. The camera uses `easeTo` and `flyTo`, capped at 900 ms. Selections fade in.
   `prefers-reduced-motion` switches to instant jumps. `prefers-reduced-transparency` and browsers without
   `backdrop-filter` get opaque surfaces.
6. **Honest, quiet provenance.** Source, release and coverage facts stay available. They move into an "About this
   data" disclosure on each card instead of paragraphs in the main flow. Any disclosure an acceptance procedure
   requires stays rendered and asserted.
7. **Fast before pretty.** The first tile should be requested within 1.5 s of a warm load and 3 s of a cold one.
   Panning holds 55 fps or more on desktop Chromium with glass visible.

## Corrections of 22 December 2026

The plan was checked against current source before any work started. These points were wrong or missing and would have
caused rework or damage:

1. **Do not delete the `v1/sets/` or `v1/context` routes.** The first draft said to. `sets/{hash}/…` is where search, directions
   and PIN codes are served, and `context` is also the release service's own startup probe
   (`internal/releasestartup/start.go`). Phase 3 now only removes the browser's extra round trips.
2. **Gate scripts parse with Vite's `parseSync`,** because the pinned TypeScript has no parser API.
3. **Warm loads are slow too,** because of `cache:'reload'`. Phase 3 fixes it.
4. **Phase 8's style build already exists.** What is left is the palette, more scripts, icons and deleting the duplicate.
   The file names stay `streets.json` and `dark.json`, so the gateway's allow-list needs no change for them.
5. **New font files need four lists changed together:** `RequiredAssets()` in Go, `REQUIRED_ASSETS` in the browser, the build
   script's lock, and the gateway's `/assets/` pattern. The first draft named only two.
6. **India route alternatives need a server change** in `internal/nationalrelease/routes.go`, not just a client flag.
7. **No journey is lost between phases.** The first draft left search and directions as placeholders after phase 4. Phase 4 now
   moves the existing panels into the new sheet unchanged. Phases 5 to 7 then replace each one, so `main` can ship after
   every phase.
8. **The `Workspace.tsx` split is its own step,** done first and with no visible change, so the existing specs prove it before
   the layout changes.
9. **Later user rules are applied:** performance is measured on the Oracle host, not on the Mac (13 December); no national build
   on the serving host (19 December); browser tests only for important journeys (22 December); verified work is committed to
   `main`.
10. **`ThemeToggle` and `Skeleton` cannot move "unchanged".** One imports labouffe's theme context, the other the app's own barrel.

Improvements added: warm loads served from the browser cache, web files compressed once at image build instead of on each request,
a visual review of screenshots before each interface phase ships, an automated accessibility check, and a type-ahead that
degrades to today's search when its index is absent.

## Phases

| Phase | Owns | Depends on |
| --- | --- | --- |
| [1 Inventory and guards](Phase1_Inventory/plan.md) | Interaction map, baselines, `liquid_glass_ux.py` gates | — |
| [2 Shared glass kit](Phase2_SharedGlassKit/plan.md) | Liquid-glass tokens and primitives in `@labouffe/ui` (FoodDeliveryAppUI PR), Maps pin bump | 1 |
| [3 Fast start and serving](Phase3_FastStartAndServing/plan.md) | One-round-trip startup, verified-bytes reuse, cache headers (Go + client loader) | 1 |
| [4 Map shell](Phase4_MapShell/plan.md) | Full-bleed shell, adaptive sheet, control cluster, layers sheet, camera, selection, long-press | 2, 3 |
| [5 Search and places](Phase5_SearchAndPlaces/plan.md) | Type-ahead suggest service (Go; its India index waits for U3), place details, omnibox, place card, PIN flow | 4 |
| [6 Directions](Phase6_Directions/plan.md) | Maneuver types, street names, route "via" summary, measured alternatives (Go), directions flow | 4 |
| [7 Personal and Studio](Phase7_PersonalAndStudio/plan.md) | Saved places resource (Go), account menu, saved items, Studio mode for editors | 4 (5 for saving places) |
| [8 Cartography and comfort](Phase8_CartographyAndComfort/plan.md) | Calm streets/dark styles baked into the asset bundle, auto theme, motion and copy polish | 2 (style, for the accent colour); 4 (polish) |
| [9 Verify and ship](Phase9_VerifyAndShip/plan.md) | Full gates, browser matrix, acceptance rerun and rebind, staging deploy | 1–8 |

Phases 5, 6 and 7 are independent of each other once 4 lands. Phase 8's style build can run beside phases 3 and 4.

## Decisions taken in this plan

1. **No compatibility.** `Workspace.tsx`'s three-column layout, `workspace.css`, the global `style.css` element rules,
   the pre-release placeholder screen in `main.tsx` and the client-side `countryStyle.ts` adaptation are each deleted
   in the phase that replaces them. API changes are made in place in the existing contract files
   (`contracts/openapi/*.json`), with producer and consumer changed together. There is no `/v2`.
2. **Generic primitives go to `@labouffe/ui`. Map-specific components stay in Maps.** `Sheet`, `IconButton`,
   `SegmentedControl`, `Switch`, `SearchField` (ARIA combobox), `ToastRegion`, `Skeleton` and `mapMarker` are
   generic. They move (or are added) to the package through `codex/maps-production-integration` in
   FoodDeliveryAppUI, under the AGENTS.md integration authority. The control cluster, place card, route cards and
   map gestures are Maps components.
3. **Type-ahead is a Go in-memory prefix index, not a new engine.** It is built offline from the admitted H6 search
   source (names, category, importance, point, admin context) and served by the existing search process. Photon or
   OpenSearch would add a JVM service and a second index of the same data. Nominatim stays the engine for full
   search, reverse and lookup.
4. **Coordinates typed into search are resolved on the client within India.** Lat and lon ranges do not overlap there,
   so "12.97, 77.59" and "77.59, 12.97" are both unambiguous. The client sends the explicit prefix the server
   already requires. Outside India, it offers both readings as suggestions. No server change is needed.
5. **Selection survives camera moves.** The card keeps the properties it was opened with. A reload still rehydrates
   only from the pinned release, as now. Phase 1 confirms that no acceptance procedure requires clearing on pan
   before this changes.
6. **Recent searches stay on the device** (`localStorage`, capped at 20, with a one-tap clear). They are never sent to
   the server. Saved places (Home, Work, starred) are a private server resource (phase 7).
7. **Brand: "labouffe Maps" (U1, user, 11 December 2026).** "Atlas" is retired everywhere: the page `<title>`, brand
   mark, `aria-label`s, copy and `theme-color`. Maps keeps its own accent (`--color-maps-accent`, the current teal
   `#245d50`, retuned for contrast) as a product token in the shared theme. Typography, radii, elevation, glass and
   motion come from labouffe.
8. **Saved places: yes (U2, user, 11 December 2026).** Phase 7 adds Home, Work and starred places as a private
   account resource.

## User decisions

U1 (name) and U2 (saved places) are answered and recorded in `docs/development/INPUT-DECISIONS.md` (11 December 2026).

**U3, open, needed only late in phase 5: where to build the India type-ahead index.** On 19 December the user ruled out national
builds on the serving host and deferred the choice of a build machine. The code, its tests and a Bengaluru index need no
decision. Until U3 is answered the live site reports type-ahead as unavailable and the search box keeps today's submit search
with the new design. Ask when package P5.7 is reached, with the Bengaluru measurements in hand. No other phase needs input.

## Validation

Each phase's `validation.md` defines `python3 scripts/testing/liquid_glass_ux.py phase<N>`, plus the existing
gates it reuses (`make contracts-test`, `node --test tests/map/*.test.mjs`, `npm --prefix tests/e2e run typecheck`,
the Playwright runners, Go tests through `run-affected-tests`, `repository_guard.py`). Each new check must be seen
failing (planted defect) before it counts (global rule: verify the guard). `mistakes_and_improvements.md` is written in
a phase folder only after that phase finishes, from observed events (AGENTS.md).
