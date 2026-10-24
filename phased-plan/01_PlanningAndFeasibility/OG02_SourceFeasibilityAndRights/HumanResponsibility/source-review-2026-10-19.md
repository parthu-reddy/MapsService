# Source review — 19 October 2026

**Outcome:** uploaded data received, preserved and inspected. No production
source is admitted. Political/coverage work is deferred by direct user request.

## Decisions and receipt

The target is commercial/business use and daily public users, with approved
editors. The selected source-review role is `MapsDataApprover` (Maps Data
Approver); no account, role assignment or new application grant has been created.
Political means geographic/admin boundary depiction and coverage, not parties
or opinions. It is not needed to continue the independent development now.

Eleven uploaded files total **360,959,541 bytes**. Every file is copied to
immutable checksum-addressed intake and the copy hash equals its upload hash.
Uploads and both original project Markdown documents are unchanged. Exact
filenames and destinations are in [checklist.md](checklist.md).

## Postal findings

Both GeoJSON files contain **19,312 features and 19,312 distinct six-digit PINs**,
**21,204 polygon components**, **514 holes**, and **3,340,177 coordinate positions**.
These observations are not hardcoded global acceptance invariants. Their bounds
are `[68.177512, 6.710982, 97.412897, 37.088342]`; a rectangle/union is not an
approved national boundary. No malformed PIN, simple closure or coordinate-range
finding occurred. The first declares CRS84; the other has no explicit `crs`
member. Supplied Shapefile PRJ describes WGS84; CPG says UTF-8. Exact source CRS
and transformation provenance remain reviewed separately from a probe's SRID.

The first file has 18,316 Polygon/996 MultiPolygon features; the second has
18,324/988. Properties match across every PIN. Eight representations differ
only by single-component wrapping. PIN **509129** also has different ordered coordinate
content. A subsequent explicit ring-start/direction comparison preserves every
coordinate value and matches all six components; this is a representation
difference, not evidence of a different postal area. All nine changed pairs are valid and topologically equal in pinned
PostGIS 3.6.4/GEOS 3.14.1. Both byte identities are retained; no file is silently
substituted. An initial 11-feature-per-source sample and the separate nine-pair
difference sample had zero invalid/empty geometries. **Full-source validity,
slivers, overlaps, gaps, accuracy, official provenance and currency remain open.**

Shapefile/SHX record headers/indexes and DBF counts are consistent at 19,312
records. The DBF field is named `Office_Nam` (80-byte character field),
whereas GeoJSON uses `Office_Name`; an eventual importer needs an explicit,
verified field mapping. KML prefix and Parquet magic/footer bounds passed. This does not prove
KML, GeoParquet, Shapefile and GeoJSON semantic equivalence. The image is a map
preview, not a licence/source-release record.

The uploaded **PMTiles v3** archive served through checksum-pinned Martin. One
Bengaluru z10 tile decoded into **111 polygon feature instances** with the five
postal properties. Header/section bounds were checked. Max zoom is **10**;
generator metadata mentions simplification, small-polygon coalescing and dropping.
The archive can be evaluated for display; use canonical source polygons for
exact boundaries/adjacency and validate high-zoom rendering independently.
Embedded attribution points at the official catalogue but does not authenticate
all its geometry or terms. Do not render embedded HTML unsanitized in a UI.

## Actual basemap and routing data

Postal boundaries are a map overlay, not a road network or basemap. A new bounded
actual OSM Overpass sample contains **2,321 nodes, 280 ways, 2 relations**, with
**zero missing references** inside the returned object set. OSM base timestamp:
**2026-10-19T08:50:10Z**. The raw 294,714 bytes, query and OSM copyright snapshot
are preserved. The old incomplete sample (1,684 missing references) remains
historical; it is not described as repaired in place.

Pinned pyosmium XML→PBF conversion preserved all object IDs/tags/coordinates/
references in semantic readback. A native arm64 Valhalla graph and Planetiler
archive built within bounded local resources. Real route, distance/time matrix
and map-matching endpoints passed supporting domain checks: successful positive
route, positive off-diagonal/zero diagonal matrix, nonempty matched edges, all retaining the independently selected source way ID 36851759. The observed route is 0.161 km.
One actual tile served through Martin independently decoded to **178 road,
20 building and 3 water feature instances**, with OSM attribution. This tiny
profile is not a full production cartographic schema or national coverage proof.
Its archive replication timestamp defaults to epoch; use acquired source manifest
identity/time, not that synthetic default as evidence of source age.

The first actual-road probe failed because the test selector required an entire
way to lie within the query rectangle. The preserved retry chooses a consecutive
in-bounds segment from one actual source way. A residential-only tile profile
then emitted no road layer for this area; that limited observation is retained.
The updated profile includes existing highway tags and its road layer decoded.
No production data/state was changed and no national import/build was run.

## Rights, provenance and remaining inputs

All three candidate manifests (two postal, one OSM) were checked with the actual
source-admission tool: availability is passed, authority/permission/full quality
are pending. The checks correctly return blocked, not production eligible.
Commercial/public intent is now known; exact resource/version provenance, postal
terms/source dates, a separate directory, and independent source review remain.
Bharatlas's published metadata/claim is a distributor statement, not official
original authentication or legal approval. Automated official catalogue fetches
currently return **No Result Found** despite HTTP 200; indexed search metadata
is insufficient to fill source dates or resource IDs. Political work stays
quietly deferred; no DEM, cloud account or paid resource is requested now.

## Flow and acceptance boundary

```mermaid
flowchart TD
    UP[Human uploads] --> HASH[Receipt and verified immutable copies]
    OSM[Tiny actual OSM acquisition] --> HASH
    HASH --> DEV[Bounded inventory and source engine experiments]
    HASH --> GATES{Availability, authority, permission and quality all passed?}
    GATES -->|No| OPEN[Keep source admission open and record missing evidence]
    OPEN --> DEV
    GATES -->|Yes| LATER[Eligible for later reviewed release work]
    POL[Political and coverage acquisition deferred by user] --> OPEN
```

## Evidence index

- [Receipt](../../../../evidence/P01/resource-receipts/20261019T084822.369267Z/receipt.json).
- [Immutable copies](../../../../evidence/P01/resource-intake/20261019T085724.151791Z/report.json).
- [Streaming inventory and five Go tool tests](../../../../evidence/P01/postal-inspection/20261019T085855.244526Z/report.json).
- [Changed-pair PostGIS inspection](../../../../evidence/P01/postal-postgis/20261019T085940.737204Z/report.json).
- [Initial 22-instance PostGIS inspection](../../../../evidence/P01/postal-postgis/20261019T085658.658679Z/report.json).
- [Actual OSM acquisition](../../../../evidence/P01/osm-acquisition/20261019T085130.705106Z/report.json).
- [Actual graph/archive/endpoint probe](../../../../evidence/P01/actual-osm-probes/20261019T090525.437721Z/report.json).
- [Independent actual-road tile decode](../../../../evidence/P01/tile-decode/20261019T090000.591171Z/report.json).
- [Uploaded archive serving and decode](../../../../evidence/P01/postal-archive/20261019T090039.627845Z/report.json).
- [Other format header/index inspection](../../../../evidence/P01/format-inspection/20261019T090135.405556Z/report.json).
- [Public metadata snapshots](../../../../evidence/P01/source-page-review/20261019T090204.908795Z/report.json).
- [Current source-admission checks](../../../../evidence/P01/candidate-admission-review/20261019T090232.915883Z/report.json).
- [Current feasibility dossier](../../../../evidence/P01/feasibility-dossier.json).

## Final engineering verification for this work interval

- [Current validation run](../../../../evidence/P01/source-review-validation/20261019T090904.418097Z/report.json): 75 planning checks, 22 guard fixtures and 18 source-intake regression tests passed. Diagram parsing passed 59 catalogue diagrams and 125 Markdown blocks; it verifies syntax only.
- [Preservation check](../../../../evidence/P01/source-preservation-check/20261019T090828.158806Z/report.json): all 11 uploads, their copies and both source specification documents retain their expected hashes. No source-probe Docker containers/networks remain.
- [Current supporting evidence integrity](../../../../evidence/P01/current-source-evidence-integrity/20261019T091050.719439Z/report.json): all recorded input/artifact hashes of 12 current supporting reports match. Older failed/superseded runs remain separately preserved.
- [PIN 509129 ring-order review](../../../../evidence/P01/postal-ordering-review/20261019T091014.200222Z/report.json): exact coordinate values match after explicit cyclic ring-start/direction normalization; no original was changed.
- Planning validation first rejected stale diagram/coverage hashes after documentation/state edits; the reports were refreshed and validation passed. The failed results remain in the validation-run evidence. This is an evidence-refresh issue, not a product test failure.

Full P01 and P02 work/scenario acceptance remains open. No whole-phase lessons
file is created until implementation and applicable acceptance actually finish.

## Larger road-data acquisition path

The [Geofabrik India index](https://download.geofabrik.de/asia/india.html) and a
HEAD request were checked on 2026-10-19. The current extract reports
**1,711,013,503 bytes**, last modified **18 October 2026 22:44:57 GMT**. The PBF
body was **not downloaded**. [Exact metadata evidence](../../../../evidence/P01/map-extract-metadata/20261019T091202.271099Z/report.json).
The agent can acquire an appropriately budgeted source later; the human does not
need to manually upload a national OSM file now. Its raw size does not establish
peak importer memory, database, graph, temporary files or final tile storage.
No political/coverage `.poly` geometry was acquired during the user deferral.
