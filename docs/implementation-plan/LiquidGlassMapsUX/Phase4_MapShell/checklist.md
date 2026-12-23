# Phase 4 checklist

Pitfalls: CP-010, CP-012, CP-038, CP-039, CP-042, CP-104.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P4.1 · Opus** (after P2.9, P3.9): Split `Workspace.tsx` into the hooks of plan §2 with **no visible change**.
      Unit tests first for the camera, selection, location and gesture logic. All existing specs pass unedited. Commit
      alone.
- [ ] **P4.2 · Opus** (after P4.1): Build `Shell.tsx` and `navigation.ts`, with the sheet, camera padding, history and
      focus rules. Put today's search, postal, directions, private and Studio panels into sheet levels unchanged. This
      sets the pattern the next packages copy.
- [ ] **P4.3 · Sonnet** (after P4.2): `useMapStyle`: switch theme and coverage with `setStyle`, no map rebuild; overlays
      return on `style.load` (CP-012 test).
- [ ] **P4.4 · Sonnet** (after P4.2): `ControlCluster` and `KeyboardHelp`, with every shortcut in plan §2.
- [ ] **P4.5 · Sonnet** (after P4.3): `LayersSheet`: style, coverage, elevation, roads, POIs, areas, states, highway
      classes.
- [ ] **P4.6 · Sonnet** (after P4.2): `useMapGestures` and `WhatsHere`: long-press, right-click, the `P` key, parallel
      address and PIN lookups with skeleton rows.
- [ ] **P4.7 · Sonnet** (after P4.2): `PlaceCard` and `InThisView`, with the required disclosures from phase 1.
- [ ] **P4.8 · Sonnet** (after P4.4, P4.5, P4.6, P4.7): Delete `Workspace.tsx`, `workspace.css`, `style.css` and the
      placeholder screen. Rename "Atlas" to "labouffe Maps". Keep `:where(.app)` scoping (CP-104).
- [ ] **P4.9 · Sonnet** (after P4.8): Update every affected spec and fixture from the interaction map. Change selectors,
      never weaken an assertion. No new browser test unless the brief names it. Typecheck.
- [ ] **P4.10 · Sonnet** (after P4.8): Write the `phase4` checks, including `a11y_clean`, `glass_budget` and
      `panels_rehoused`, with planted defects.
- [ ] **P4.11 · Sonnet** (after P4.9, P4.10): Run the map, foundation, independent and assets suites on Chromium and
      WebKit iOS; keep first failures. Capture home, place, pin and layers at phone and desktop size, light and dark.
- [ ] **P4.12 · Opus** (after P4.11): Review the diff and every screenshot; fix what looks or feels wrong. Commit, ship
      through a Sonnet agent, measure frame rate and startup on staging, send the user the screenshots. `PROGRESS.md`
      and lessons.

## P4.1, 23 December 2026

`Workspace.tsx` went from 258 to 66 lines. Decisions that need no browser are in `camera`, `selection`, `gestures`, `filters`, `map-release` and
`location`, with 11 new unit tests; 12 of 12 planted defects are caught (one survived until the test for overlapping features was added). No browser
test was edited. On Chromium: map, assets, independent, start-up page, postal, private overlays, terrain, roads (11), saved areas (20), workflows (10) and
area studio (11) pass; map and start-up page also on the iPhone profile.

First failures kept: roads and saved areas were marked failed by "unrelated resources missing" with every test passing, because two suites ran at once and
each removes its own containers. One workflow test ran out of its 35 s under the same load, and passed in 22 s alone. Run Docker suites one at a time.
