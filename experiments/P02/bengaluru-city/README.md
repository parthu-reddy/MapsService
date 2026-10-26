# Bengaluru local city preview

This isolated preview fulfils the 25 October request to browse Bengaluru while
the main implementation plan continues. It does not change that plan or mark a
milestone complete. The earlier 8788 viewer remains a tiny Cubbon Park sample.

Open <http://127.0.0.1:8800/>. Drag the map, use the zoom controls or the place
jump list. Buildings appear from zoom 13 and building names from zoom 15.5,
where the dated OSM source contains names. Click features for their names.
The source is the existing southern-zone-261018.osm.pbf upload. The rectangle
77.30–77.95 E / 12.65–13.35 N covers Bengaluru and surrounding areas, including
Whitefield, Electronic City, Kengeri, Yelahanka and the airport. It is not an
authoritative municipal boundary or a completeness claim for OSM.

There are no directions, live traffic or address-search service in this viewer.
Building/POI address fields and standalone address points/areas are now included.
At zoom 16 and above, green dots mark address points; house-number labels appear
from zoom 17. Click a building or address dot for its recorded address fields.
No address is inferred from a nearby feature. The popup explicitly identifies
features with no recorded address.

Current address-enabled evidence:
evidence/P02/bengaluru-address-preview/20261025T133046.795730Z/completion.json.
Its current-preparation.txt identifies the reusable preparation receipt.
The 8800 viewer now uses the address-enabled native service on loopback 8803.
The earlier city archive/service on 8801 and all original assets are retained.
For sources to fill missing data, see
[Bengaluru address sources](../../../docs/data/BENGALURU-ADDRESS-SOURCES.md).
Current checklist and scope:
[address verification](address-verification.md).

The 2,566-entry place list is a local jump list. Tiles and fonts are local.
The preview profile includes roads, buildings, land, water, waterways,
place labels and selected node POIs; railway cartography and other thematic
layers remain outside this preview.

## Current verified run

Evidence: evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/.
Its completion.json records current assets, active resources, retained failed
attempts and native/browser evidence. The city extract has complete source
references. The archive has 1,387 tiles at native zooms 8–14, with browser
overzoom to 20. Archive feature occurrences include tile-edge duplicates.

Chromium and Firefox both passed the rendered place-jump, pan, zoom, building,
name-popup and whole-city controls in 44.1 seconds. This is local desktop
browsing proof, not physical-device or production acceptance.

## Reusable commands

Run from the repository root. Preserve each original report and use fresh
output paths for extraction/build/verification. Read the resource preflight
before rebuilding.

Recheck the existing native archive independently:

    python3 scripts/technology/verify_bengaluru_archive.py \
      --build-report evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/build-city/20261025T122543.141212Z/report.json \
      --output /tmp/bengaluru-archive-recheck.json

Run the address-enabled preview's isolated desktop browser journeys:

    python3 scripts/e2e/bengaluru_preview.py \
      --preparation evidence/P02/bengaluru-address-preview/20261025T133046.795730Z/viewer-preparation/20261025T134013.838515Z/report.json

Restart the static viewer only if port 8800 is unused:

    python3 -m http.server 8800 --bind 127.0.0.1 \
      --directory .tools/P02/bengaluru-address/20261025T133046.795730Z/viewer

Native Martin runs in the labelled, capped container recorded in the current
completion.json on loopback 8803. Restart that exact container if it is stopped.
Do not replace an occupied port, unrelated container or earlier sample.
prepare_bengaluru_preview.py with --run and --reuse-native-report rebuilds
assets against a hash-checked owned native service; omit reuse only for a fresh
service when both preview ports are unused. Supply --tile-port 8803 and
--viewer-port 8800 when preparing the address-enabled version. Retained native
port mismatches are refused before replacing assets.

The extraction tool, measured pilot/city build tool, place-list generator and
independent tile decoder are retained beside their input/artifact hashes.
The verify-tiles.mjs decoder runs from the repository root and accepts the
build report, independent building checkpoint and a fresh output path.
