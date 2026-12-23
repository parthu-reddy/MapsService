# Phase 5 — Search and places

**Goal:** searching feels instant and forgiving. Suggestions appear while typing. A place opens as a clear card
with obvious actions. PIN codes and coordinates simply work. Today search is submit-only, coordinates need a
`lonlat:` prefix, and nearby search needs typed coordinates.

## Backend

### 5.1 Type-ahead suggest index (new, Go)

National search runs on Nominatim 5.3.2, which has no prefix search (`internal/countrysearch/country.go:459`). Add
a purpose-built prefix index served by the existing search process (README decision 3).

**Build (`cmd/maps-suggest-build`, offline, operator-run):**

- Input: two exports of admitted files. `scripts/national/suggest_osm.py` reads the named objects and the state and district borders of the OSM extract;
  `scripts/national/suggest_overture.py` reads the Overture places. No search database is needed.
- Rows: named settlements, localities, streets, points of interest and admin areas. Each row has its id (`osm:{type}:{id}` or `overture:{uuid}`), category, importance, point,
  a short context (locality, city, state) and every name, Indic scripts included. An Overture row also keeps street, city, state, PIN code and website for its card.
- An Overture place that OSM has by the same name within about 300 m is left out, and so is a repeat within 100 m.
- Normalisation: NFKC, case fold, strip combining marks for Latin, collapse whitespace and punctuation. The keys are
  each name and each token suffix of a multi-word name ("mg road" also matches "road").
  Initials are also joined ("M G Road", as OSM has it, answers to "mg road"), and digits of any script become ASCII.
- Output: one immutable file with front-coded sorted keys, a postings array, and a precomputed table for every prefix with
  more than 32,768 postings, whatever its length: "road" or "mahatma gandhi road" is as unbounded nationally as "r". A table
  holds the best 16 for the country and for each 0.5° cell, because a national list alone would hide local places. The
  format is the package comment of `internal/suggest`. A JSON manifest records source SHA-256, recipe SHA-256,
  row count, byte size, build time and peak RSS. It is pinned and refused on mismatch like every other serving
  artifact.
- The build runs on a Mac, never on the serving host. Measurements are in the checklist (P5.7).
- The index has its own memory budget in `deploy/compose.production.json`, with room for the whole file (CP-126).

**Absent index:** the service starts, `suggest` answers `503 SUGGEST_UNAVAILABLE`, and the startup document says
`suggest.available:false`. The browser then never calls it.

**Serve:** `GET /api/v1/suggest?q=&lon=&lat=&limit=8&lang=en`.

- `q` is 1–64 bytes after normalisation. `lon`/`lat` (optional) bias ranking. `limit` is ≤ 10.
- Ranking score = `prefix_quality × (0.05 + importance) × distance_decay(lon,lat)`. Nominatim gives an ordinary POI an
  importance of 0.00001, so without the 0.05 any distant street would outrank the POI beside the user. Prefix quality ranks an exact name above a
  word-start above a suffix token. Distance decay is `1 / (1 + d_km/25)`.
- Six-digit numerics are also matched against the postal directory's PIN codes (`kind:"pin_code"`). Two numbers
  that read as coordinates inside India are returned as one `kind:"coordinate"` item, labelled in the user's order.
- **Search by Enter** asks Nominatim first and adds the index's Overture places that it does not have: they fill the free rows, and get up to five rows of a full page. Optional
  `lon` and `lat` rank them. If the index fails, the answer is Nominatim's alone. `features/overture:{uuid}` is answered from the index.
- The item shape is `{kind, id, label, secondary, category, point:[lon,lat]}`. No geometry is returned: selecting an
  item calls the existing `features/{id}` for the full canonical record, so provenance checks stay where they are.
- The response carries the same `release` block as `SearchPage` (`checkSearchPage` reuses it) and
  `exhaustive:false`.
- Duplicates are collapsed at build time: one item per OSM object, and one per name, category and context within 0.5° for a
  street (it is many ways) or 0.05° for anything else.
- Mounting: add `/suggest` to the release search adapter's allow-list (`internal/releasesearch/adapter.go:120`) and
  to `discoveryRequest`'s path allow-list (`apps/web/src/map/discovery.ts:60`). Contract: add the path to
  `contracts/openapi/discovery-candidate-v1.json` in place.
- **Gateway:** ApiGateway allow-lists each Maps path (`MapsRoutes.java`: the `discovery-read` policy for `/api/v1/search|reverse|pois`,
  and `release-search` for the release set). Add matching `suggest` policies for the direct path and the release-set path. Use the
  same public, read-only and rate-limit class as `search`. This goes on `codex/maps-production-integration` with a
  `MapsRoutes` unit test and a review PR (AGENTS.md workflow).
- Budgets: in-process p95 ≤ 15 ms, and end to end through Caddy and the gateway on staging p95 ≤ 120 ms. Memory is
  measured and recorded. The gateway allows one client 100 public requests/s (`application-maps.yml`), and the proxy admits
  48 active API requests in all. Typing must not crowd out routes and searches there: the client's debounce and
  single in-flight request are part of the contract, and a `503 PROXY_API_BUSY` or `429` is silently dropped, never retried. Logs record operation, stage,
  elapsed time and result count, never the query text (TELEMETRY.md privacy).

### 5.2 Richer place details (`features/{id}`, rewrite in place)

Add `extratags=1` to the Nominatim `/lookup` call. Return a bounded allow-list as `details`: `opening_hours`,
`phone`, `website`, `wheelchair`, `cuisine`, `brand`, `operator`. Each value is ≤ 256 bytes. `phone` must match
the E.164-ish pattern and `website` must be `https://` with no credentials. Values that fail are dropped and never
passed through. `checkSearchPage` validates the new block. The card labels it "From OpenStreetMap".

### 5.3 "Search this area"

There is no server change. `/api/v1/pois` already accepts `bbox` (`internal/discovery/handler.go:286`). Category
chips send the visible bounds, clamped to the server's maximum. If the viewport is larger, the chip uses the centre
with the maximum radius and says "Showing nearest. Zoom in for more."

## Client

### 5.4 Omnibox

- `SearchField` (package) with a debounce of 120 ms. At most one request is in flight: the previous one is aborted
  through `RequestEpoch`. Suggestions start from the first character. Results are cached in memory for the session
  (50 entries), and none are cached on disk.
- Suggestion groups: **Recent** (on focus with empty text, device-only, clearable), **Places**, **PIN codes** and
  **Coordinates**. The keyboard follows the combobox pattern. Enter on free text runs the full Nominatim search and
  shows the Results level.
- Coordinates: the client resolves both orders inside India's bounds and sends the explicit prefix
  (README decision 4). Outside India it offers both readings.
- The `/` key focuses search from anywhere on the map.

### 5.5 Results level

- A list with category icon, name, secondary line and distance (from your location if located, otherwise from the
  map centre). The map shows result pins (`mapMarker` tones). Hovering or focusing an item raises its pin. Choosing
  one opens the place level and eases the camera to it.
- The Search provenance disclosure keeps the `search-provenance` content inside "About these results".

### 5.6 Place level (`PlaceCard`, extended)

- Header: name, category and address. Then an action row: **Directions** (opens phase 6 with this place as the
  destination), **Save** (signed in, phase 7), **Share**, and **Copy**.
- Sections: details (5.2) with opening hours in human form and tel and website links; **PIN code** (the at-point
  postal match, with "Show boundary" drawing the canonical geometry and neighbours as chips); **Nearby** (category
  chips centred here); and **About this data**.
- Every acceptance-required disclosure listed in phase 1 renders in its required wording.

### 5.7 PIN level

- Opened from a PIN suggestion or a PIN chip. It shows the boundary fill and outline (CP-012 reconcile), the offices,
  the neighbours (edge and corner styles kept from the postal explorer) and their sources. It replaces
  `PostalExplorer`'s sidebar form. The required ambiguity and "directory-only" messages stay.

## Out of scope

Saving places (phase 7) and directions (phase 6).
