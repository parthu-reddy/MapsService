# Phase 2: complete, smaller tiles

Model: Opus for profile and sea (2.1 to 2.4); Sonnet for the audit gate (2.5 to 2.7); Haiku runs the build and the push (2.8, 2.10)
Review: Opus, new context, **before** the build and again on the finished archive

Needs decision A (one national build on this Mac) and B (download of the water polygons). Without them only the gate (2.5 to 2.7) can be done.

## Goal

The four missing state boundaries are back, the sea looks like sea, tiles carry only what is drawn, and a build that leaves something out **fails** instead of writing it to a file.

## 1. Profile version 6 (`pipelines/national-basemap/NationalMapsProfile.java`)

Version 5 in the repository already repairs the boundaries, but was never built. Version 6 adds:

| Layer | Starts in tiles at | Drawn from | New start |
| --- | --- | --- | --- |
| Boundaries: country | 0 | 4 | 4 |
| Boundaries: state | 0 | 5 | 5 |
| Boundaries: district | 0 | 8 | 8 |
| Boundaries: other levels | 0 | 11 | 11 |
| Roads | 4 | 5 | 5 |
| Places of interest | 12 | 15 | 14 |
| Buildings | 13 | 15 | 14 |

Zoom 15 and closer is drawn from the zoom 14 tile, so 14 is the lowest start that loses nothing.
`pipelines/basemap/schema.v1.json` holds the same numbers and changes in the same step. Before this, list every reader of the
schema and every map filter in the page that uses these layers, so that no feature needs a level that goes.

**One source of truth:** a unit test compares profile, schema and styles. A layer that starts lower than any style draws it, or higher, fails.

## 2. The sea

| Way | For | Against |
| --- | --- | --- |
| **OpenStreetMap water polygons** (chosen) | Whole, checked shapes made for this; Planetiler reads them itself; same ODbL licence | One download; one more admitted source |
| Build it from the coastlines in the India extract | No download | The extract cuts coastlines at its edge; closing them is guessing, which the schema forbids |
| Paint the background blue | One line | Land without a mapped land use would turn blue |

The sea goes into the existing `water` layer with its own class, so both styles draw it and "tap on water" stays right. The schema's
rule "no inferred land or ocean fill" stays true: the shapes come from a source. The source is admitted like the extract: name, date, size, SHA-256, licence line.

## 3. The gate

`tools/tile_audit.py` moves to `scripts/national/basemap_audit.py` with its limits in `config/basemap-audit.json`.
`scripts/deploy/national_basemap.py prepare` runs it and refuses an archive that breaks a limit. So does the sealing step in
`internal/nationaltiles` for what it already counts: rejected shapes above the reviewed number.

| Limit | Live archive | Must be |
| --- | --- | --- |
| Missing states | 4 | 0 |
| Seams with nothing on the other side | 0 of 9,076 | 0 |
| Open-sea tiles with water | 0 of 5 | 5 |
| Planetiler data errors | 0 | 0 |
| Named state, district or sub-district left out | many | 0, or named in the file with a reason |
| Largest tile, zoom 0 to 3 | 2,124 KB | 150 KB |
| Largest tile, zoom 4 to 12 | 2,422 KB | 700 KB |
| Largest tile, zoom 13 | 1,098 KB | 300 KB |
| Largest tile, zoom 14 | 474 KB | 550 KB |

The zoom 0 to 3 and 12 to 13 limits follow from measured bytes per layer. **Zoom 4 to 11 is a target**: if the first small build misses it, Opus
decides between simplifying more and a higher limit, and writes the reason here. Nothing is dropped silently to fit.

## 4. Build and ship

The existing path only: `national_rebuild.py check`, a new reviewed policy and approval for the exact profile hash (the candidate of 2 November names an
older one), `cmd/maps-national-tiles`, `national_basemap.py prepare`, `push`, then a normal ship. First a build of one small extract through the same path.
The archive gets a new address (its hash), so no cache serves old tiles, and the old archive stays on the server as the way back.
