# Phase 8 checklist

Pitfalls: CP-012, CP-095. Read `docs/development/MAP-ASSETS.md`, `scripts/mapassets/build.py`,
`internal/mapassets/assets.go` and `apps/web/src/countryStyle.ts` first.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P8.1 · Opus** (after P2.9): Choose the light and dark palette, road ramps and label hierarchy as named values in
      `build.py`. Write the `style_contrast` and `no_saturated_conflict` checks and judge rendered samples at four
      zooms.
- [x] **P8.2 · Sonnet** (after P8.1): Apply the palette to every layer, with Python tests in `tests/deploy/`, so CI runs
      them. Delete `countryStyle.ts` and move its test cases.
- [x] **P8.3 · Sonnet** (after P8.2): Add pinned fonts for Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi
      and Odia. Change all four lists together, with the gateway PR prepared. Second label line. Re-measure bundle limits.
- [x] **P8.4 · Opus** (after P8.1): Redraw the POI icons as original artwork (1x, 2x) and record their provenance.
- [x] **P8.5 · Sonnet** (after P8.3, P8.4): Write the contrast check with one planted defect, build the bundle and take one picture per script.
- [x] **P8.6 · Opus** (after P8.5): Review rendered maps in both themes, in cities of each script. Open the gateway PR,
      commit, ship the gateway first, then the bundle, through a Sonnet agent.
      Shipped 23 December 2026 at `ba347ff28`, after the gateway on its own at `98cabc14b`. The live main checks passed 20 of 20, once.
      The seven new font files and the ten-font letter-shape address answer through Cloudflare with the expected bytes.
- [x] **P8.7 · Opus** (after P4.12): Write the wording for `shell/copy.ts`: plain, kind and active, with the required
      procedure strings kept exactly.
- [ ] **P8.8 · Sonnet** (after P8.7, P5.12, P6.9, P7.9): Move every visible string to `copy.ts`. Automatic theme, motion
      fixes, hints, haptics and the offline message, tests first.
- [ ] **P8.9 · Sonnet** (after P8.8): Run the main checks in `validation.md` once and take the pictures. List the rest as not tested.
- [ ] **P8.10 · Opus** (after P8.6, P8.9): Review diff and pictures, commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons.

## P8.1 record

23 December 2026, on local branch `claude/map-style`. The served styles have not changed: applying the values is P8.2.

- **Values:** `PALETTE`, `LAND_CLASSES`, `ROADS`, `SHADOW`, `SHINE`, `EDGE`, `BUILDINGS_FROM` and `LABELS` in `scripts/mapassets/build.py`. The layers that use them
  are a proof, `scripts/mapassets/samples.py`, which is never served.
- **Checks:** `scripts/testing/map_style.py`. The proof passes both: the lowest label is 5.10:1, the nearest colour to the accent is 19.9.
  Phase 2's `glass_contrast`, run once on the new colours, also passes (lowest 4.51:1). Today's built dark style fails
  `style_contrast`: the route line would be 1.31:1 against a major road.
- **Seen failing:** a faint label, a road near the accent, a red road and 14 more. 17 of 17 planted defects are killed by the intended
  test (`tests/foundation/mutations/map_style.json`).
- **Judged by eye** at z6, z10, z14 and z17 in both themes, with Mumbai, Delhi and Kochi besides (`samples.mjs`, on the national tiles kept on this
  Mac). The first pass changed four things: thinner motorway edges, states in spaced capitals, buildings from z15, quieter dark outlines.
- **Changed after the user saw it,** the same day: a liquid glass, slightly raised finish for icons and map, and softer colours, because the first
  ones were too strong. Roads went from orange to honey. Buildings and amber roads cast a soft shadow, roads carry a shine and water has a
  deep edge. It is drawn, not measured: the tiles have no building heights. The proof uses all 32 layers `assets.go` allows, so another
  layer needs that limit raised.
- **Approved by the user** on 23 December 2026, from the rendered samples of `c4f242041`, icons included. P8.2 applies this look as it is.

Two things later packages need:

- **The route line is `--color-maps-accent-ink`, not `--color-maps-accent`** (P6). On the dark map the fill accent `#2f7a69` needs every
  road darker than about `#242424` for 3:1, and such roads cannot be seen on `#141a21`. In light the two tokens are equal. `map_style.py`
  measures the route against the ink, and keeps roads and fills away from both.
- **The sea is painted as land,** as it is today. The tiles hold no ocean polygons (`schema.v1.json`: "no inferred land or ocean
  fill"), and parks mapped only as `leisure=park` have no polygon either. A colour cannot fix that; it needs a tile rebuild.

**To connect the checks** once `claude/epic-wilson-404829` is merged, in `scripts/testing/liquid_glass_ux.py`: load `map_style.py` by path, add
`'phase8': lambda root, run, bundle=None: map_style.checks(root, bundle)` to `PHASES`, and pass `--bundle` through `options`.
`checks` already returns the `(name, function)` pairs a phase returns.

**For P8.2:** move `samples.layers` into `build.py` in place of the present layers and `national_layers`, delete `samples.py`, and make
`samples.mjs` and `load_styles` build the bundle itself.

## P8.4 record

- **Artwork:** 27 icons in six families, each for the light and the dark map, at 1x and 2x. They are drawn by code in
  `scripts/mapassets/icons.py`, which states their provenance: composed for this project from circles, bars, lines and polygons. Nothing was
  copied, traced or downloaded.
- **Finish:** a bead of frosted glass with a deeper glyph of its own hue, and a dim bead with a pale glyph on the dark map. All families share one
  lightness and strength. The lowest glyph contrast is 3.87:1; symbols need 3:1.
- **Families:** the plan's five, and `leisure` for parks, sport, stages and sights.
- **Choice of icon:** `CLASSES` maps tile classes to icons, any other `shop:*` is the shop icon, and the rest get `poi`. The present styles
  still use `poi` alone until P8.2.
- **Pinned hash:** the new sprite changes the synthetic bundle, so `SYNTHETIC_BUNDLE_MANIFEST_SHA256` in `tests/deploy/test_national.py` was
  updated with it. That test runs only where the glyph files exist (this Mac) and skips on CI. P8.2 changes the hash again.

## P8.3, P8.5 and P8.6 record, 23 December 2026

- **Fonts:** seven Noto files from the commit already pinned, with hash, size and licence in `font-lock.json`. The bundle has nine scripts,
  32 glyph ranges and 54 files: 4,123,558 bytes of 4,194,304, so about 70 KB is left. Gateway change: ApiGateway `ec651aa`, merged in pull request 13.
- **Second line:** from zoom 14, in the local script. The rule, and why a large city has none, is in `docs/development/MAP-ASSETS.md`.
- **Contrast check:** `liquid_glass_ux.py phase8` passes on the bundle (lowest label 5.10:1, nearest colour 19.9). With place labels planted
  as `#9aa3ad`, `style_contrast` failed at 2.35:1.
- **Pictures:** one place per script, light and dark, on the national tiles kept on this Mac. Each was looked at: real, joined letters and
  no empty boxes. Gujarati shows only one local label in its view. The pictures were not kept in the repository.
- **Found in the pictures and fixed:** the second line piled up on sharp road bends (`text-max-angle` 20 from zoom 14), and Kannada
  letter groups were drawn in pieces (`joinConjuncts` in `scripts/dev/maplibre-assets.mjs`).
- **Not tested:** the older browser suites, Safari and Firefox, a phone. The four probes whose
  refused example changed and the native tile test were not run.

## P8.7 and P8.8 record, 23 December 2026

- **P8.7:** `shell/copy.ts` holds 111 messages for a visitor: search, PIN codes, directions, location and the map. What the old ones
  said about gaps, unchecked addresses and unknown areas is still said. The scenario files name only two texts of the page, and both are unchanged.
- **P8.8 is built in part, and its line stays open:**
  - Done: both hints, the offline message, a short buzz on a pin drop and on each sheet height, and no spring in the pin drop. The automatic
    theme was already there. `tests/map/comfort.test.mjs` checks the wording, the 900 ms limit and reduced motion.
  - **Not moved to `copy.ts`:** button names, headings, the long "about this data" notes, and the texts of sign-in, saved routes, Studio and
    the editors. Moving them changes nothing a visitor sees and touches about 40 files; it is needed only for translation.
  - **Not built:** requests do not pause while offline and resume after it. They fail with their usual message and can be tried again.
- Seen in a browser in the main checks below. Browser specs that quote an old sentence inside a pattern still have to be updated there.

## Main checks for P8.9, 23 December 2026

Its line stays open because it waits for P8.8.

- **Label contrast:** `liquid_glass_ux.py phase8 --bundle` passes on the built bundle; the lowest label is 5.10:1 over 258 pairs.
- **The new map look** was photographed with `samples.mjs` on the India tiles at zooms 10, 14 and 17, light and dark, without an error (Chromium only).
  The page and the new look were not seen together: the page checks use the live site's present look.
- **Reduced motion:** the unit tests. **One picture per Indian script:** not done, it waits for the fonts (P8.3).
- The older browser specs still name controls that are gone; they were not updated and not run, and are listed in `HANDOVER.md`.
