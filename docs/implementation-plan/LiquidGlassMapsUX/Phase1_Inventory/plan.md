# Phase 1 — Inventory and guards

**Goal:** before any UI is deleted, know every interaction the product has, which test or acceptance procedure
owns it, and where it will live in the new UI. Record measured baselines. Write the gate script the later phases
extend. Nothing user-visible changes in this phase.

## 1. Interaction map (`interaction-map.json`, in this folder)

Generate the map programmatically from three sources. Do not write it by hand.

- **UI source:** parse every `apps/web/src/**/*.tsx` with `parseSync` from the pinned `vite` in `apps/web` (an ESTree AST with byte
  offsets). The pinned TypeScript 7 has no parser API. Put this in a small `scripts/testing/ui_inventory.mjs`. Collect each interactive
  element (`button`, `a`, `input`, `select`, `summary`, `role=*`) with its accessible name expression,
  `aria-label`/`aria-labelledby`, its component and its line.
- **Specs:** parse `tests/e2e/**/*.spec.ts` and `tests/e2e/**/fixtures.ts` with the same parser. Collect each
  `getByRole(role,{name})`, `getByLabel`, `getByText` and `locator(css)` literal, with its file, line and test title.
- **Acceptance:** list the scenario IDs whose manifests pin `apps/web/src` files (86 today). Join each to the spec
  titles that produced its rendered evidence (`evidence/**/manifest.json` → report paths). Record separately every
  manifest that pins any other file this plan changes (README facts), for phase 9.

Each row of the output gets a `target` before phase 4 starts. The target is one of:

- `{component, accessible_name}` in the new UI.
- `kept` (same name and role).
- `removed` with a `reason` that names the replacing interaction. Removal is allowed only for presentation that has
  no behaviour, such as decorative copy or the pre-release placeholder screen.

A row whose owner is an acceptance scenario can never be `removed` without the original procedure text quoted in
`reason` showing the procedure does not need it.

The proposed mapping for the main groups is listed below. Phase 4 to 7 plans refine it.

| Today (sidebar / inspector) | New home |
| --- | --- |
| Map coverage select, Show India | Layers sheet → Coverage segmented control. "Show India" becomes the zoom-out gesture plus a "Fit India" item in the control cluster's overflow. |
| Map style Streets/Dark buttons | Layers sheet → Map style (Auto / Light / Dark). The map switches with `setStyle`, without being rebuilt. |
| Terrain / Hillshade checkboxes | Layers sheet → Elevation switches (shown only when `capabilities.features.terrain.available`) |
| Roads / POIs / My areas / State select / Highway classes | Layers sheet → Show on map, with switches and a state picker; Highway classes sits in a nested disclosure |
| Go to coordinates form, Pick on map | Search box accepts coordinates. Long-press or right-click drops a pin. Keyboard alternative: "Drop pin at map centre" (`P`). |
| Locate me / Clear location | Locate button in the control cluster. Pressing it again or pressing Escape clears the location. |
| Create public view link | Share action on the place card and in the overflow menu, using the Web Share API with a copy fallback |
| Retry map, map status | Toast with Retry. A visually hidden `role=status` "Map status" region keeps its name. |
| View readout (lon, lat, zoom, bearing) | Shown in the "What's here" card for a dropped pin. The full readout lives in Keyboard help (`?`). |
| Browse visible features | Sheet Home → "In this view" list, the keyboard alternative to tapping the map |
| Feature inspector | Place card (sheet level 2) |
| Search panel (text, reverse, POIs, provenance) | Omnibox, suggestions, results list, category chips, "Search this area" |
| Postal explorer, PIN lookup | Place card → PIN section; PIN search result → PIN card with boundary and neighbours |
| Directions panel | Directions flow (phase 6) |
| Saved routes, My areas, private search, boundary matches | Account menu → Your places / routes / areas (phase 7) |
| Area Studio, Road panel, Metadata inspector, Relations, Analysis | Studio mode (phase 7), editor-only |

## 2. Baselines (`baseline.json`, in this folder)

`scripts/testing/ux_baseline.mjs` (Playwright, pinned `tests/e2e` dependencies) records the values below against
`https://maps.labouffe.in`. Timing on the Mac's Docker stack is not a baseline (user, 13 December); use it only to test the
script. Never run it while another session measures or ships on that host.

- **Startup:** for a cold and a warm load, record navigation
  timings, the request waterfall, the time to first tile request, the time to MapLibre `load`, and the time to the
  "map ready" status. Each request is tagged with its serial predecessor.
- **Interaction latency:** search submit → results, reverse lookup, PIN lookup, and directions over three owned
  Bengaluru corpus pairs and one country-scope pair. Take five runs each and keep the median and the maximum.
- **Frame rate:** a scripted 3 s pan, zoom and rotate on desktop Chromium, counting frames with
  `requestAnimationFrame`. This is the reference that phase 4 must not fall below once glass is added.
- **Accessibility:** violations by rule from `axe-core` (a new pinned `tests/e2e` dev dependency) on the home view. Later
  phases must have none that are serious or critical.
- **Bundle:** the sizes of `apps/web` JS and CSS from the Vite manifest.
- **Browsers:** Chromium desktop and WebKit iPhone emulation (the projects already defined in
  `tests/e2e/playwright.config.ts`).

## 3. Gate script `scripts/testing/liquid_glass_ux.py`

Write the script with a `phase1` subcommand and stubs that later phases fill in. It is a library of reusable checks:

- `inventory_complete`: every UI element and every spec selector appears in `interaction-map.json`, and every row
  has a target.
- `inventory_current`: re-running the generator yields byte-identical output. This means the map is not stale.
- `acceptance_rows_guarded`: no acceptance-owned row is `removed` without a quoted procedure reason.
- `baseline_present`: `baseline.json` exists and validates against `baseline.schema.json`. It must record its source
  commit and browser versions.

## 4. Decisions to confirm with evidence

- Selection persistence (README decision 5). Search the scenario texts (`docs/implementation-plan/SCENARIOS-*.json`)
  for a clear-on-move requirement. Record the search command and its result in the checklist.
- Required disclosures. List every provenance sentence that a spec or a procedure asserts (from §1). These stay
  rendered, inside "About this data" or inline as the procedure requires.

## Out of scope

Any visual change. Any backend change.
