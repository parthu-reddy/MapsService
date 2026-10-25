# Bounded OSM preparation

`make osm-input-test` runs the Go preparation command against an owned disposable
PostGIS database, with P01 acquired-object manifests and retained exact commands,
hashes, exported bundles, failures and cgroup memory. No existing release or
preview is changed. The worker has 256 MiB RAM, one CPU, 64 PIDs and a 32 MiB tmpfs.

The operator command is:

```sh
maps-osm-prepare --root /acquisition --manifest source-manifest.json \
  --config osm/config.json --release INACTIVE_UUID \
  --dsn-file /private/ingestion-dsn --output-root /owned/inactive-bundles
```

Use an ingestion login with membership in `maps_ingest`; migrate through 0004
first. DSNs stay in private files. Verified database TLS is required; only owned
local tests use `--local-insecure`. The command has a 20-second context.

This version supports plain OSM 0.6 XML and PBF snapshots, EPSG:4326, at most 1 MiB acquired
bytes, 1,000 elements, 10,000 references, 128 tags per element, 256-byte tag keys
and 4,096-byte values. Configs are at most 64 KiB. It rejects compressed XML,
diffs, DTDs, external entities, unknown nesting, duplicate type IDs, missing or
nonfinite coordinates and missing way/relation references. It does not fetch or
complete references from the network. Missing references report the first stable
source/member ID and reject the entire candidate before export/staging. National/large-source streaming and build-job integration remain future work;
the PBF adapter uses the same bounded inactive staging contract.

The versioned config records category-key priority and explicit area keys.
Category values are `key:value`. Name/category absence is SQL/JSON null; names
and addresses retain their original keys/values. All tagged elements form the
owned subset, with `poi=true` only for configured categories. IDs are strings
`osm:node:ID`, `osm:way:ID`, `osm:relation:ID`, including IDs above JavaScript's
exact numeric range. A new release adds a separate revision with the same IDs.

Every source node/way/member order, access/bridge/layer/oneway/restriction tag and
coordinate remains byte-exact in `source.osm`. No proximity snapping or clipping
runs. Configured area ways must be closed; invalid polygon derivatives reject
transactionally in PostGIS. Node points and ordinary way lines remain full
precision. Relation geometry is explicitly `unsupported_relation` with null
geometry; the original members (including nested relations/cycles) remain in the
complete XML. Complex relation geometry/POI discovery is not claimed exhaustive.
The tag filter is an explicit subset, not an OSM-wide category ontology.

Each immutable bundle has `source.osm` (graph/basemap input), `features.geojson`
(search/detail input), exact `config.json`, `source-manifest.json` and `build-inputs.json` with artifact,
source, manifest, config and deterministic feature-projection hashes. Export
files use exclusive creation under the owned root. Staging stores the source XML,
exact provenance/hash mappings and geometries in `ingest.osm_batches` and
`ingest.osm_features`, with GiST geometry, release/category and release/name
indexes. Candidate tables grant only SELECT/INSERT to ingestion, with no serving
read permission, update/delete, activation or admission operation.

Preparation precedes staging; a later DB failure may leave an inactive exported
bundle. Failed exports may leave partial files, without a completed manifest.
Retain them for diagnosis. W05 owns retries, checkpoints, quotas and cleanup.
This command rejects an occupied bundle/release rather than replacing it.
A complete manifest still has `production_admitted=false`; it cannot activate a
release. Engine build/readiness, actual source rights/admission, production
capacity and product search APIs have separate gates. W04 checks input semantics;
the accepted P02 engine experiments remain separate compatibility evidence.

Native tests record real index plans with sequential scan disabled to verify
index eligibility on tiny fixtures, plus independent category results. They do
not establish realistic planner choices or national performance. No rendered UI
changed, so browser E2E is reused from its existing scoped evidence.


## Actual PBF adapter

Pass `--format osm-pbf` to the same command; `osm-xml` remains the default.
It hashes a bounded snapshot before decoding PBF raw/zlib blocks, including dense
and ordinary nodes, ordered way deltas, relation members and Unicode tags.
Unknown required features, history/deleted entities, unknown way extensions,
unsupported compression, malformed lengths/indices/parallel arrays, integer
overflow, missing references and excess acquired/expanded/entity/reference
budgets refuse before staging. No network completion, clipping or snapping occurs.

The existing 1 MiB acquired / 2 MiB expanded / 1,000 elements / 10,000 references
are unchanged. Expansion counts all blocks; the decoded XML also has a 2 MiB
limit. Coordinates use checked integer nanodegrees and one division by the
integer scale. The original PBF is retained byte-exact in `source.osm.pbf`;
`source.osm` is a decoded derivative. `build-inputs.json` records both hashes,
`source_format`, `conversion_version`, the exact source manifest and optional
declared parent, with graph/basemap roles referencing PBF. Original XML bundle
roles and bytes are unchanged. Derived PBF manifests require a checked immediate
parent object and retain `record_kind=derived`, separate object locators and all
pending source-rights/quality gates. Neither receipt nor lineage admits a source.

Safe JSON stderr diagnostics identify operation, stage, generated run correlation,
elapsed time, fixed error classification and code. The PBF response carries the
same run ID. Paths, DSNs, source tags/geometry and raw exception text are absent.

`make osm-input-test` extends its existing eight native inventories with PBF
semantic/provenance/atomic-failure checks. Pinned libosmium independently encodes
the synthetic XML oracle and extracts a retained actual Bengaluru road plus all
20 referenced nodes. Original parent PBF/XML/converter hashes and exact coordinate
order/Unicode/access tags are retained. This verifies a 21-element actual-source
development subset, not national import/coverage, source admission or engine
build compatibility. The national upload is untouched.


## Regional disk-backed PBF preparation

The separate `maps-osm-stream` Go command now prepares regional reference-complete
native build inputs with disk-backed indices and durable block checkpoints. See
[OSM-STREAMING.md](OSM-STREAMING.md) for budgets, restart and acceptance limits.
The original small command/store limits above remain unchanged.
