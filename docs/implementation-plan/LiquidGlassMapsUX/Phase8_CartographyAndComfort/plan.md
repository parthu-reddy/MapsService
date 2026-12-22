# Phase 8 — Cartography and comfort

**Goal:** the map itself should be easy on the eyes. The palette is soft, the hierarchy is clear, labels are legible
in every Indian script the data carries, and a night style does not glare. This phase also tunes the small things
that make an app feel calm. The style build (§1–3) needs only phase 2's accent colour, so it can run beside phases 3 and 4. The
comfort pass (§4) needs phase 4's shell.

## 1. One owner for the style (the build script)

`scripts/mapassets/build.py --osm-india-source-sha256` already bakes the national road, boundary and label layers into
`streets.json` and `dark.json` (`national_layers`). `apps/web/src/countryStyle.ts` repeats the same rules in the browser for the
loopback preview. Keep the file names and finish the move:

- The preview uses the baked national bundle. `countryStyle.ts` and its calls in `apps/web/src/country.ts` and the map hook are
  deleted. The style cases in `tests/map/country.test.mjs` move to a new `tests/deploy/test_mapassets_build.py`, a folder CI
  runs. `build.py` has no unit tests today; `tests/deploy/test_map_data.py` covers only fixture admission.
- `internal/mapassets/assets.go` `validateStyle` accepts the restyled files. Its existing checks (asset and tile
  prefixes, no remote URLs) apply unchanged.

## 2. Palette and hierarchy ("calm streets")

These are design targets. Values are written as tokens in the build script and contrast-checked by the gate:

- **Land:** warm off-white `#f7f5f0` (light) and deep blue-grey `#141a21` (dark). Parks are desaturated sage. Water
  is a soft blue that reads against both glass tints.
- **Roads:** width ramps by class (the existing six classes). Motorway and trunk are a muted amber with a thin
  casing. Primary is a lighter amber. Everything else is white (light) or slate (dark), with no casing below z14.
  There are no saturated reds anywhere, so the route accent (phase 6) is always the most salient line.
- **Labels:** a three-level hierarchy (places > major roads > POIs). Use halos of 1.5 px in the land colour.
  Use `text-variable-anchor` for POIs. Collision padding is generous below z15 so the map is not crowded.
- **POI icons:** the existing original sprite is redrawn as monochrome glyph icons inside a soft circle, coloured by
  category family (food, health, transport, shopping, services). It shares the `mapMarker` visual language from the
  package, so map icons and UI pins match.
- **Dark style:** no pure black or white. Text uses `#d9dee5`, and road luminance stays below label luminance.

## 3. Indian scripts

The bundle carries Latin, Devanagari and Kannada glyph ranges only (`docs/development/MAP-ASSETS.md`). For an
all-India map:

- Labels use `["coalesce", ["get","name:en"], ["get","name"]]`, with the local-script name as a second line at
  z ≥ 14 where it differs. The tile schema already lists `name:hi`, `kn`, `ta`, `te`, `bn`, `mr`, `gu`, `pa`, `ml`, `or` and
  `ur` (`pipelines/basemap/schema.v1.json`), so no tile rebuild is needed. Confirm on served tiles.
- Add pinned Noto font-faces for Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi and Odia, with OFL and
  copyright notices and hash checks. They follow the same local font-face path that already shapes Devanagari and
  Kannada. Each script is verified with a rendered-glyph check (§validation), because PBF codepoint coverage is not
  proof of shaping (MAP-ASSETS.md).
- A new font file changes four lists in one step: `RequiredAssets()` (`internal/mapassets/assets.go`), `REQUIRED_ASSETS`
  (`apps/web/src/map-assets/load.ts`), the build script with its hash lock, and the gateway's `/assets/` font pattern and glyph
  stack path (`MapsRoutes.java`). Deploy the gateway first; it only widens what is allowed.
- `name:ur` needs right-to-left shaping. Leave Urdu out and record it as a gap.
- Bundle size: each font-face is lazily loaded per script range by the browser, so the initial load does not grow.
  The bundle limits in `MAP-ASSETS.md` ("under 4 MiB, at most 1 MiB per file") are re-measured and changed in that
  doc and in `validateStyle` together if needed.

## 4. Comfort pass (after phase 4)

- **Theme:** Auto by default (follows the system and switches live via `matchMedia` change). Light and Dark are
  manual. The choice is remembered on the device.
- **Motion audit:** every transition uses package durations and easings. Camera moves are ≤ 900 ms. There are no
  bounce effects on data-bearing content. Reduced motion is honoured everywhere (checked by the gate).
- **Copy:** every status, empty and error message is rewritten in plain, kind, active language: what happened and
  what to do. The required procedure wording from phase 1 is kept exactly. One table, `shell/copy.ts`, owns every
  user-visible string. This is also the first step towards localisation.
- **First-run hints:** two dismissible hints, shown once per device: "Press and hold the map to see what's there" and
  "Drag a stop to change your route". They use no cookies and are stored in `localStorage`.
- **Haptics:** `navigator.vibrate(10)` on pin drop and detent snap, where supported. Never on errors.
- **Empty and offline states:** if `navigator.onLine` turns false, a quiet toast says "You're offline. The map you've
  seen stays visible." Requests pause and resume.

## Out of scope

3D building extrusion. The national tiles carry no height attribute (`git grep` over `internal/nationaltiles` and the
build scripts finds none), so it would need a national tile rebuild under its own measured resource gate. That would
be a separate plan if wanted. Satellite and hybrid imagery need admitted imagery data, which does not exist.
