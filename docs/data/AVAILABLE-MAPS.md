# Available map data and tile pipeline

Checked 2026-10-19. This distinguishes received source data from built map tiles.
Receipt and local feasibility do not imply public-source admission or launch.

| Dataset | Actual current form | What it provides | Current boundary |
|---|---|---|---|
| `Datagov_Pincode_Boundaries.pmtiles` | Uploaded PMTiles v3, 20,897,963 bytes, vector MVT/gzip, zooms 0–10 | India PIN/postal boundary overlay, one layer named `Datagov_Pincode_Boundaries` | Native Martin serving and independent one-tile decoding passed; it has no road/building basemap layers |
| `india-261018.osm.pbf` and six zone PBFs | Uploaded raw OSM extracts | Source roads, buildings, places and available OSM relations for later pipelines | Extract headers/checksums and bounded actual-source probes exist; national import/build and complete source admission are open |
| Tiny Bengaluru `fixture.mbtiles` | Already built with Planetiler from a reference-complete actual OSM sample; 24,576 bytes, one zoom-14 tile | Local roads, buildings, water and road names around Cubbon Park | Available at `http://127.0.0.1:8788/`; limited real-area development preview |
| Self-authored `fixture.mbtiles` | Already built with Planetiler | Known road/water/building/label oracle for automated tests | Available at `http://127.0.0.1:8787/`; synthetic geometry is not actual India coverage |
| Complete India street-basemap archive | Not yet built in the tracked implementation | Country-scale streets/places and styled layers | Requires the selected full profile/assets, measured resources, admitted inputs and the applicable operator gate; no national build is authorised by this inventory |

The postal upload is retained under OG02's `HumanResponsibility/resources/`.
Its independently preserved original is
`data/originals/sha256/70/704f733e46e010ef040e36593c9882dff07418c83205a1b566b3bd01b69248f7/original`.
Both bytes match SHA-256
`704f733e46e010ef040e36593c9882dff07418c83205a1b566b3bd01b69248f7`.
The Bengaluru archive is `.tools/P01/20261019T090525.437721Z/fixture.mbtiles`,
SHA-256 `3543f0c8de7411ff634d5fd7651be8f70e84217ab59d2a97c061a6af1364b9c6`.

## Existing open-source components

The implementation already uses [Planetiler](https://github.com/onthegomap/planetiler)
to build experimental vector tile archives, [Martin](https://maplibre.org/martin/)
to serve archives and local fonts, and MapLibre to render matching styles.
Planetiler supports MBTiles/PMTiles output. A future full basemap needs a full
profile and its corresponding layers/assets; the tiny experiment profile does
not promise all OpenMapTiles layers. The uploaded postal archive was generated
using Tippecanoe according to its metadata; the project does not need to rebuild
that archive merely to serve it. No custom tile-generation engine is planned.

```mermaid
flowchart LR
    RAW["Existing raw OSM PBF"] --> BUILD["Planetiler: selected profile and controlled assets"]
    BUILD --> STREET["Street vector archive: MBTiles or PMTiles"]
    POSTAL["Existing postal PMTiles: separate overlay"] --> SERVE["Martin: tile delivery"]
    STREET --> SERVE
    SERVE --> VIEW["MapLibre: matching local style and fonts"]
```

The postal overlay can be served without generating a new national street
archive. Serving this existing file is different work from a national import
or tile build. Do not ask for another raw India upload merely because the
editor feasibility page has a plain background.

## Evidence and reusable validation

- [Postal archive header, native serving and independent decoding](../../evidence/P01/postal-archive/20261019T090039.627845Z/report.json).
- [Tiny actual OSM sample and native archive build](../../evidence/P01/actual-osm-probes/20261019T090525.437721Z/report.json).
- [Source receipt/review](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/osm-extract-review-2026-10-19.md).
- [Limited map screenshot review](../../evidence/P02/visual-previews/20261019T131925.044647Z-extracted/review.json).
- [Automated editor/map E2E](../../tests/e2e/README.md): `python3 scripts/e2e/run.py`.

The historical editor at 8765 and updated editor at 8785 are geometry feasibility
previews. The current foundation at 8784 is a separate application scaffold;
these local previews do not silently activate an admitted product data release.
