# OSM extract upload review — 19 October 2026

**Received:** seven actual OSM PBF files, **3,423,731,116 bytes** in total.
Together with the prior 11 postal files/preview, the folder now contains
**18 resources totalling 3,784,690,657 bytes**. No extra OSM upload is requested.

## Checks completed

Every new PBF's computed MD5 matches its **dated Geofabrik checksum sidecar**
retrieved over HTTPS. Local originals and retained copies have matching SHA-256
identities. MD5 comparison is a distributor checksum check, not a substitute for
a cryptographic signature, source-rights approval or geometry-quality review.

Header-only reading with pinned pyosmium 4.3.2 succeeds for all seven; all report
**2026-10-18T20:25:06Z** as the replication source timestamp, along with their own
replication sequence/base URL and declared extract box. The filename date and
local download time were not substituted for the header timestamp. A declared
extract box is not an approved political outline or a full coverage proof.

| File | Size, bytes | Published checksum | Retained copy |
|---|---:|---|---|
| `india-261018.osm.pbf` | 1,711,013,503 | Matches | SHA-256 verified |
| `central-zone-261018.osm.pbf` | 351,826,632 | Matches | SHA-256 verified |
| `eastern-zone-261018.osm.pbf` | 247,326,794 | Matches | SHA-256 verified |
| `north-eastern-zone-261018.osm.pbf` | 109,793,483 | Matches | SHA-256 verified |
| `northern-zone-261018.osm.pbf` | 224,036,134 | Matches | SHA-256 verified |
| `southern-zone-261018.osm.pbf` | 558,363,781 | Matches | SHA-256 verified |
| `western-zone-261018.osm.pbf` | 221,370,789 | Matches | SHA-256 verified |

The original uploads remain unchanged. Raw preservation used an explicit
**2 GB/file and 4 GB total** budget, measured **63.488 GB** free beforehand and
**60.2112 GB** after copying, with a 20 GB minimum reserve. This is a raw-file
preservation budget only; no importer, national graph, tiles or database build
was authorised or executed. Previous postal files and both original project
specifications were also rehashed and remain unchanged.

## Boundary data is present

A separate bounded **read-only relation-tag inventory** of the smallest regional
file, `north-eastern-zone-261018.osm.pbf` (109,793,483 bytes), read 4,040 relations
and found **1,150 tagged administrative boundary relations**. Their recorded
admin levels include 2, 4, 5, 6, 7, 8, 9 and 10; three lack an admin_level. Disputed
and claim tags are also present and require deliberate policy when boundary work
resumes. These relations include neighbouring-country/cross-extract entities;
the count is not 1,150 complete or verified Indian boundary polygons.

This confirms the uploaded OSM data contains boundary candidates. No national
object inventory, complete boundary assembly, member-reference verification,
hierarchy/overlap validation, official political conformity or source admission
was performed. Political depiction work remains deferred; no separate human
boundary submission is requested now.

## How these sources should be used next

Use a tiny subset from an appropriate regional extract for the next source/engine
checks, then scale against measured importer/build resources. The India file and
regional files are alternative/overlapping input selections; do not concatenate
all seven as disjoint datasets or assume their feature counts add up to coverage.
Select and version the intended input once per release and handle OSM IDs/source
versions explicitly. National and regional build acceptance remains gated.

No dataset gained production admission by upload/checksum/header inspection.
Availability and distributor-byte matching are now evidenced; source-specific
permissions/attribution/derivatives, full technical quality, auxiliary sources and
applicable coverage/depiction review remain independent. The saved upstream OSM
copyright page is evidence, not an approval decision. Postal provenance/terms/
dates and the separate postal directory remain as recorded in the checklist.

## Evidence and observed repair

- [New PBF receipt, sidecars, headers and copy hashes](../../../../evidence/P01/osm-extract-receipt/20261019T094452.137794Z/report.json).
- [Combined 18-file receipt](../../../../evidence/P01/combined-upload-receipt/20261019T094759.788257Z/report.json).
- [Regional boundary-tag inventory](../../../../evidence/P01/osm-boundary-tag-inspection/20261019T094601.014554Z/report.json).
- [Successful bounded invocation](../../../../evidence/P01/osm-boundary-inspection-invocations/20261019T094600.976902Z/report.json).
- [Preserved first failed invocation](../../../../evidence/P01/osm-boundary-inspection-invocations/20261019T094542.880956Z/report.json).

The first regional tag inspection could not auto-detect the format of an
extensionless checksum-store object. It failed before scanning objects. The
retry explicitly declares PBF using `osmium.io.File(..., "pbf")`; it succeeds on
the same immutable bytes. The failure and both tool input hashes are preserved.
No whole-unit lessons file is created while OG02 acceptance remains incomplete.

## Commands and consistency checks

Actual raw receipt invocation:

```sh
.tools/pyosmium/bin/python scripts/sources/receive_osm_extracts.py
```

The regional tag scan ran as a subprocess with a 60-second timeout:

```sh
.tools/pyosmium/bin/python scripts/sources/inspect_osm_boundary_tags.py
```

[Final validation evidence](../../../../evidence/P01/osm-extract-review-validation/20261019T094828.774698Z/report.json)
records all seven actual candidate admission checks remaining blocked as expected,
75 passing planning checks, passing execution-evidence integrity and contract
consistency. These checks admit no source and execute no product API scenarios.

## Subsequent bounded geometry validation

One source relation, Bhowraguri `10041099`, was extracted with all three member ways and 270 selected nodes. Every selected reference exists. The existing osmium area engine assembled one 270-position polygon with no holes; PostGIS reports valid/nonempty and a positive geodesic area. Omitting one actual member caused the assembler to produce no selected area, as independently expected. [Assembly and negative control](../../../../evidence/P01/regional-boundary-assembly/20261019T103320.207102Z/report.json), [PostGIS result](../../../../evidence/P01/regional-boundary-postgis/20261019T103530.839946Z/report.json). The first handler attempt retained references to transient OSM wrapper objects and failed; the retry copies primitive IDs/tags/coordinates before each callback ends. The failed run is preserved. This is one bounded regional sample, not complete boundary/India approval or a national import/build.
