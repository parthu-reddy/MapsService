# Phase 2: complete, smaller tiles

Model: Opus for profile and sea (2.1 to 2.4); Sonnet for the audit gate (2.5 to 2.7); Haiku runs the build and the push (2.8, 2.10)
Review: Opus, new context, **before** the build and again on the finished archive

Needs decision A (one national build on this Mac) and B (download of the water polygons). Without them only the gate (2.5 to 2.7) can be done.

## Goal

The four missing state boundaries are back, the sea looks like sea, tiles carry only what is drawn, and a build that leaves something out **fails** instead of writing it to a file.

## 1. Profile version 7 (`pipelines/national-basemap/NationalMapsProfile.java`)

Version 5 in the repository already repairs the boundaries, but was never built. Version 7 adds:

| Layer | Starts in tiles at | Drawn from | New start |
| --- | --- | --- | --- |
| Boundaries: country | 0 | 4 | 4 |
| Boundaries: state | 0 | 5 | 3, because the page lists the states from its tiles and all of India opens at zoom 3 on a phone |
| Boundaries: levels 5 and 6 | 0 | 8 | 8 |
| Boundaries: levels 7 to 10 | 0 | 11 | 11 |
| Boundaries: postal areas, other levels | 0 | never | not in the tiles |
| Roads, each class by itself | 4 to 13 | 5 to 14 | where that class is first drawn |
| Places of interest | 12 | 15 | 14 |
| Buildings | 13 | 15 | 14 |

Zoom 15 and closer is drawn from the zoom 14 tile, so 14 is the lowest start that loses nothing.
The India tiles get their own schema, `pipelines/national-basemap/schema.v1.json`, with the same numbers. The shared `pipelines/basemap/schema.v1.json`
stays for the regional test archives, which another profile builds. Before this, list every reader of the
schema and every map filter in the page that uses these layers, so that no feature needs a level that goes.

**One source of truth:** a unit test compares profile, schema and styles. A layer that starts lower than any style draws it, or higher, fails.

## 2. The sea

| Way | For | Against |
| --- | --- | --- |
| **OpenStreetMap water polygons** (chosen) | Whole, checked shapes made for this; Planetiler reads them itself; same ODbL licence | One download; one more admitted source |
| Build it from the coastlines in the India extract | No download | The extract cuts coastlines at its edge; closing them is guessing, which the schema forbids |
| Paint the background blue | One line | Land without a mapped land use would turn blue |

The sea goes into the existing `water` layer with its own class, so both styles draw it and "tap on water" stays right. The schema's
rule "no inferred land or ocean fill" stays true. The file cuts the sea into pieces that overlap a little; the profile joins them inside each tile,
or every cut would be drawn as a shore. A piece of sea is no single OpenStreetMap object, so it cannot be selected. The rule holds: the shapes come from a source. The source is admitted like the extract: name, date, size, SHA-256, licence line.

## 3. The gate

The audit is `scripts/national/basemap_audit.py`, with its limits in `config/basemap-audit.json`.
`scripts/deploy/national_basemap.py prepare` runs it and refuses an archive that breaks a limit. So does the sealing step in
`internal/nationaltiles` for what it already counts: rejected shapes above the reviewed number.

| Limit | Live archive | Must be |
| --- | --- | --- |
| Missing states | 4 | 0 |
| Seams with nothing on the other side | 0 of 9,076 | 0 |
| Open-sea tiles with water | 0 of 5 | 5 |
| Shapes the engine itself dropped or repaired | not known, see below | at most the reviewed number of each kind |
| Areas whose outline has a gap in the source | not known | at most the reviewed number per layer; a state is named with its reason |
| Engine warnings in the build log | not read | 0, except the notice of a large tile |
| Largest tile, zoom 0 to 3 | 2,124 KB | 150 KB |
| Largest tile, zoom 4 to 12 | 2,422 KB | 700 KB |
| Largest tile, zoom 13 | 1,098 KB | 300 KB |
| Largest tile, zoom 14 | 474 KB | 550 KB |

**A gap no longer costs a whole boundary.** Until now an area's boundary was drawn only when its outline closed. Arunachal Pradesh lacks one of its 185 lines
in the extract, so the whole state was missing, and India itself was drawn only where single lines carry their own tag. The profile now draws each boundary
from the lines that exist and joins them inside each tile. `open-outlines.ndjson` lists every area with a gap, also land, water and buildings, where the engine
says nothing. Found by the Opus review before the build.

**What closing outlines must not change.** The Opus review of the finished archive found that this rule had also drawn a country line along the Line of Control,
where the live map shows a state line. After it, a second look found provinces of neighbours, such as Azad Kashmir, in what the page lists as states. Neither
was asked for, so the profile leaves both out: a country's outline skips lines marked as disputed (the Line of Control, parts of the border with China, Kalapani), and only India's own states get an outline.

**Shapes the engine repairs.** The counts with `snap_fix_input` are shapes repaired after rounding, not dropped. The review measured it: of 763,076 areas at
zooms 4 to 14, none differs from the live archive by more than 3% and 4 square pixels.

**Errors the engine hid.** The engine prints its error counts only in a debug log at its very end. The build runs in two steps, and the first, which reads all
shapes, ends before that point. So the "0 errors" of the live archive covered the second step only. The profile now writes the counts of both steps to
`data-errors.ndjson`, and the gate refuses a kind that was not reviewed, a higher number, or a step that did not report.

The zoom 0 to 3 and 12 to 13 limits follow from measured bytes per layer. **Zoom 4 to 11 is a target**: if the first small build misses it, Opus
decides between simplifying more and a higher limit, and writes the reason here. Nothing is dropped silently to fit.

## 4. Build and ship

`scripts/national/build_basemap.py` does it in one command: policy and approval for today's profile hash, `cmd/maps-national-tiles`, and a check of every tile. Then `national_basemap.py prepare`, `push`, then a normal ship. First a build of one small extract through the same path.
The archive gets a new address (its hash), so no cache serves old tiles, and the old archive stays on the server as the way back:

- `push` puts an archive into `/opt/maps/data/basemap/<its SHA-256>/` and names it only after its hash is right there. The file being served is never written to.
- The deploy points the tile server at the folder of `map_data.archive_sha256` in `config/deploy/oracle-staging.json`.
- **To go back:** put the `map_data` of the earlier commit back into that file and ship. The archive that was live until 28 December 2026 (`a9c3c21c…`) has its folder too,
  and its page files are in `.tools/deploy/oracle-staging/national-20261223-ten-fonts` on the Mac; `prepare` would refuse that build now, so keep that folder.
- The tile server restarts a moment before the service that knows the new address. A tile asked for in that moment is new content under the old address, and is
  cached there. The styles are the same, so it draws correctly; after going back, clear that address prefix at Cloudflare.
