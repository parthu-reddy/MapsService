# Bounded regional basemap archives

`python3 scripts/basemap/probe.py` is the reusable P06-W01 native inventory.
It uses tiny self-authored OSM, Go's existing acquired-object/reference validator,
the existing locked pyosmium environment, digest-pinned Planetiler 0.10.2 and the
locked `@mapbox/vector-tile` / `pbf` decoder. It creates a new evidence directory
on every run; automatic retries are off. Existing releases, previews and uploads
are untouched. No application HTTP service is implemented in Python.

The Go preparation command can also consume a synthetic acquired-object manifest:

```sh
maps-basemap-prepare --root /owned/acquisition --manifest source.json \
  --config osm-config.json --release INACTIVE_UUID --output-root /owned/bundles
python3 scripts/basemap/build.py --bundle /owned/bundles/INACTIVE_UUID \
  --output evidence/P06/archive-builds/NEW_UNIQUE_DIRECTORY
```

Build the Go command with the project-pinned SDK. The native inventory builds it
automatically. Missing engineering dependencies can be installed using the
existing `make technology-converter` and locked `npm --prefix experiments/P02 ci
--ignore-scripts --no-fund --cache "$PWD/.tools/npm-cache"` commands. This converter
lock targets darwin/arm64; another development platform needs verified matching
wheels. Do not silently update packages or the image. The implemented default
native build is linux/arm64. `--platform linux/amd64` selects its existing exact
image pin; this continuation does not claim a new amd64 run.

The preparation command reuses P04 `ValidateOSM` and `WriteOSMBundle`; it has a
20-second context and retains the original XML, config, source manifest and
owned-feature projection. It has no database, staging, admission or activation
operation. It accepts synthetic sources only. Occupied candidate IDs, missing
references, hash mismatches and unsafe root paths reject. P04's 1 MiB / 1,000
elements / 10,000 references and tag/config bounds still apply. Actual sources
require a separately admitted adapter, quality review and operator resource gate.
Source follow-up remains parked; no new human input is needed for this inventory.

The build verifies the exact P04 artifact allowlist, input roles, original-byte
identity, config and manifest hashes before copying a snapshot. XML-to-PBF
conversion checks the pinned dependency versions, complete references and full
semantic round-trip, including node/member order and type-qualified IDs. It never
fetches missing references. Source/config/profile/schema/policy/PBF hashes, image
digest, raw commands, failure logs and exact archive bytes remain in evidence.

## Version 1 tile contract

The machine-readable contract is `pipelines/basemap/schema.v1.json` and the
engine implementation is `pipelines/basemap/MapsProfile.java`. Java is the
Planetiler profile, not an application service. The profile uses the pinned
[Planetiler FeatureCollector API](https://github.com/onthegomap/planetiler/blob/v0.10.2/planetiler-core/src/main/java/com/onthegomap/planetiler/FeatureCollector.java)
and [OSM source identity interface](https://github.com/onthegomap/planetiler/blob/v0.10.2/planetiler-core/src/main/java/com/onthegomap/planetiler/reader/osm/OsmSourceFeature.java).

| Layer | Geometry | Selection / starting zoom |
|---|---|---|
| land | Polygon | Explicit landuse and selected natural polygons, z0 |
| water | Polygon, including multipolygon holes | Explicit water/riverbank polygons, z0 |
| roads | Line | Allowlisted highway classes; major z4, secondary z8, local z12, paths z14 |
| buildings | Polygon | Building polygons except `building=no`, z13 |
| boundaries | Line | Explicit administrative/postal boundary ways or polygon-relation perimeters, z0 |
| labels | Point | Named place nodes; country z0, city z6, locality z14; full class table in schema |
| pois | Point | Nodes or polygon point-on-surface; amenity/shop/tourism/leisure priority, z12 |

Every emitted feature has string `feature_ref`, `osm_type`, `osm_id` and `class`.
Clients must use `promoteId: "feature_ref"`; native numeric MVT IDs are omitted.
`osm:node:1`, `osm:way:1` and `osm:relation:1` remain distinct, and an ID such as
`9007199254740993` remains exact. Names are optional strings in a fixed language
allowlist; absence remains absence. Only the schema's declared public properties
are emitted. Access, bridge, layer and oneway attributes are descriptive source
values; display tiles are not a routing or legal-access oracle.

Extent is 4,096 with an eight-pixel (128-unit) buffer for candidate selection and
clipping. Generalisation is 0.5 pixel below z14 and 0.1 pixel at z14; ordinary
line length / square-root polygon area threshold is 0.25 pixel. Boundaries use
0.1 pixel tolerance and no minimum length or per-class count truncation. Points
have no clustering/count cap. Tiny geometry may collapse during quantisation,
so observed archive-layer minimum zooms can exceed selection minimums. Exact
canonical OSM stays unchanged; display derivatives cannot establish geographic
precision or canonical topology. Rendering and label collision handling follow
in W03/W04; the buffer proof does not certify rendered label placement.

The first source ontology is intentionally explicit and limited. It has no
coastline/ocean context, inferred land mask, DEM, imagery or external downloads.
It does not claim complete country/global cartography. Political/postal lines
from a synthetic fixture cannot establish authoritative real borders.

## Budgets, output and acceptance

`build-policy.v1.json` freezes a 0.04 by 0.04 degree synthetic region, native z0–14,
two CPUs/threads, 1.5 GiB memory with swap disabled, a 768 MiB Java heap, 128 PIDs,
64 MiB scratch tmpfs and a 150-second worker deadline. `/tmp` is a separate
128 MiB executable tmpfs required to map the pinned SQLite native library.
The worker has no network, a read-only root, dropped capabilities and no new
privileges. Only its own unique output is writable. Fixed local hostname mapping
avoids network name-resolution attempts from logging. Worker labels fence cleanup.

Archive/tile admission limits are checked after the bounded engine build:
8 MiB archive, 256 tiles, 256 KiB uncompressed tile and 128 features per tile.
The decoder validates every tile, layer, property type, ID, zoom, ring and buffer
coordinate. Over-budget output rejects the entire candidate; mandatory boundaries
are never silently truncated. These output limits are admission checks, not host
filesystem quotas. Cgroup peak memory and remaining scratch size are recorded;
remaining scratch size is not a scratch peak measurement.

Output is MBTiles 1.3 with gzip MVT. The decoder converts internal TMS rows to
XYZ before comparison. `candidate.json` records archive/schema/profile/policy/
semantic/source hashes and `active=false`, `production_admitted=false`. Consumers
must require the matching passed build report; a partial directory or failed
report is never a usable candidate. Failed files remain available for diagnosis.
No existing path is overwritten, and no active pointer is written. PMTiles byte
ranges, public Martin configuration, HTTP/TileJSON/cache/CORS and actual map
rendering belong to W02/W03 and subsequent integration work.

Reproducibility requires equality of every decoded tile address, property,
type-qualified ID and quantised geometry in two isolated builds. Raw archive
hashes are always recorded; SQLite page layout and timestamps may vary without
changing map content. The current fixture also yields identical raw archives.
The hand-authored oracle independently freezes seven layer memberships, zoom
transitions, Unicode, a large ID, point location, a polygon hole and a buffered
seam. Dense fixtures prove exactly 127/128 admitted and 129 rejected features;
invalid source geometry must fail the actual engine. Negative cases assert their
specific rejection reason, not merely a nonzero exit.

No user interface changed in W01. New native archive evidence is separate from
the prior P02 rendered-map evidence. The full P06 scenarios retain their original
independent-client, style, permission and renderer requirements and remain open.
National build resources, actual-source quality/rights/admission, country coverage,
physical devices, production hosting and whole-unit acceptance are unclaimed.
