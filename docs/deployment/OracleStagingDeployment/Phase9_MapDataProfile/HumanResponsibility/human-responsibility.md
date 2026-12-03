# Phase 9 — human responsibility

## H6 — Real map data on this host: OSM India basemap (decided 3 December 2026)

- **Decision (user, in chat, 3 Dec 2026; recorded at the top of `docs/development/INPUT-DECISIONS.md`):** "Yes, OSM India". The
  OpenStreetMap India extract `india-261018.osm.pbf` (SHA-256 `ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06`)
  may be built and served publicly from the Oracle VM with ODbL attribution, replacing the synthetic map. The user also said the
  VM counts as staging for now (H7).
- **Scope:** the OSM basemap only. Postal (`G-POSTAL-SOURCE`), coverage (`G-COVERAGE-SOURCE`), political-boundary and DEM data stay
  out: the Bengaluru DEM decision of 2 November 2026 is for bounded *local* use and excludes public activation, and
  `G-DATA-RIGHTS` stays open for everything else.
- **How the code applies it:** one source hash is admitted, in three places that the unit guards tie together:
  `stack_build.H6_ADMITTED_SOURCES`, `internal/mapsource.OSMIndiaSHA256` and the decision record. A manifest is served only if it is
  an owned synthetic fixture (`synthetic: true`, `production_admitted: false`, no source) or names that hash (`synthetic: false`,
  `production_admitted: true`, `source_sha256`). Every other combination is refused. A newer extract has a different hash and
  needs a new decision first (`scripts/deploy/national_rebuild.py check`).
- **Nothing is waiting on the user for this item.** The data cutover is blocked on an agent step that needs the user's go-ahead to
  commit and push (see the checklist).
