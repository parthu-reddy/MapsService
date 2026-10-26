# Regional PBF build inputs

`maps-osm-stream` is a Go preparation worker for an owned inactive output folder.
It streams a content-addressed acquired PBF to a disk snapshot, verifies its hash,
then decodes one bounded block at a time with the existing PBF decoder. Sorted
node/way/relation IDs form fixed-width disk indices. Pending references live on
disk and resolve through binary search after all IDs are available, including
forward and cyclic relation references. Input must be sorted by entity type and
increasing positive ID; unordered or duplicate IDs refuse. No sorting, clipping,
snapping, network reference completion or source repair runs.

```sh
maps-osm-stream --root /acquisition --manifest regional-manifest.json \
  --budget regional-budget.json --output-root /owned/inactive-inputs \
  --release INACTIVE_UUID
```

The output root must already exist. Copy the reviewed
`config/osm-regional-budget.json` into the acquisition root. A source manifest
uses the existing P01 content-addressed locator and exact byte count/hash. A
derived manifest must preserve its derived locator, null original locator and
verified immediate parent hash. Parent verification uses the same acquired-byte
budget. No database credentials, network or serving listener is used.

The example budget allows 64 MiB acquired, 256 MiB expanded, 384 MiB accounted
disk, 4 MiB encoded/decoded blocks, 100,000 elements per block, 2,000,000 total
elements, 8,000,000 references and 120 seconds per invocation. Hard validation
caps source bytes at 128 MiB, blocks at 8 MiB, disk/expansion at 512 MiB and time
at 300 seconds. Per-element references remain capped at 10,000 and tags at 128
with the existing key/value limits. These regional engineering limits cannot
authorize the national upload. Disk accounting includes the source snapshot,
indices, pending references and a conservative 512 KiB control-file reserve;
actual filesystem exhaustion still refuses safely.

Every complete block fsyncs all spool files, writes a checksummed checkpoint and
atomically renames/fsyncs the checkpoint directory. The checkpoint pins the
algorithm, release, exact manifest and budget, source offset, expansion/counts,
ordering boundary and every committed prefix hash. A kernel file lock excludes
another worker and releases on process death. Resume explicitly:

```sh
maps-osm-stream --root /acquisition --manifest regional-manifest.json \
  --budget regional-budget.json --output-root /owned/inactive-inputs \
  --release SAME_INACTIVE_UUID --resume
```

Resume rechecks the acquired source, retained snapshot and all committed spool
prefixes before discarding uncommitted scratch tails. Changed source, policy,
manifest, corrupt prefixes, unsafe links and foreign workspace entries refuse.
`--blocks-per-run N` pauses after N durable blocks; zero runs through completion.
An interruption during the initial source copy before a checkpoint leaves an
inactive partial bundle: retain it and use a fresh candidate. Parsing and final
reference verification interruptions resume from the committed checkpoint.

Only complete reference verification writes `build-inputs.json`. It hashes the
byte-exact PBF, source manifest, budget and disk indices/reference file. Graph,
basemap and native-search-import roles reference PBF. It explicitly records
`production_admitted=false`, `owned_feature_projection=not_generated` and
`engine_compatibility=not_verified`. A completed retry validates all artifacts
and reconciles the same completion bytes. No application data, active pointer,
PostGIS feature projection, tile/search/graph build or production source
admission is produced. The original small `maps-osm-prepare` contracts remain
unchanged.

Run `make osm-stream-test` for pinned independent libosmium fixtures, focused Go
race/vet, capped Linux ARM64 process kill/resume, fresh-artifact comparison,
completed retry, the retained actual Bengaluru derivative/parent and actual
tmpfs ENOSPC. The 3,326,383-byte synthetic regional fixture has 120,002 elements
and 80,004 references, including IDs beyond JavaScript's exact integer range and
forward/cyclic relations. Measured worker peaks are retained per attempt; they
do not extrapolate national capacity. `make osm-input-test` retains the existing
XML/PBF projection/store regression. No rendered user journey changes.

## Disk-backed owned public features

A completed preparation bundle can feed a separate inactive projection:

```sh
maps-osm-stream --root /acquisition --config public-feature-config.json \
  --prepared /owned/inactive-inputs/INACTIVE_UUID \
  --output-root /owned/inactive-projections --release INACTIVE_UUID
```

Use the existing `tests/fixtures/osm/config.json` format with reviewed category
and area keys. The output root must exist outside the prepared bundle. Source
manifest, PBF, policy and every prepared index/reference hash are verified before
output mutation and again before completion; input files are read-only. The
projection shares the original adapter's exact feature mapper and config parser.
Tagged nodes, ways and relations retain type-qualified string IDs, nullable
unknown name/category, Unicode names, addresses and tags. Node/way geometry uses
exact source coordinates and ordered references. Area policy is unchanged;
unsupported relation geometry stays explicit null. No topology snapping, repair
or relation assembly runs. Full geometry/QA admission remains separate.

The first pass writes fixed-width `(ID, longitude, latitude)` records; the second
uses binary search to resolve each way and streams one tagged feature per line
to `features.ndjson`. Its deterministic order is entity type then numeric ID;
the small adapter's JSON array keeps its existing lexical order. Memory is bounded
by one regional PBF block and one element's references/tags, independently of the
whole extract. Each pass has the existing expanded-byte bound; a single invocation
has the policy timeout. Accounted disk combines the retained preparation files,
coordinate index, projected features and the existing conservative control reserve.
The same regional hard caps apply; national inputs remain refused.

Block checkpoints pin phase, source offset, counts and all committed prefix hashes.
Use `--resume` with the exact same input/config/release. `--blocks-per-run N`
pauses after N durable blocks across either pass. Kernel ownership survives no
process and excludes a concurrent worker. Resume verifies identity and prefixes
before truncating only uncommitted tails; completed retries preserve output bytes
and timestamps. Partial output stays inactive and no completed manifest appears
on refusal. A config-copy interruption before the initial checkpoint requires a
fresh candidate, retaining the failed folder.

`projection.json` pins prepared/source/config/policy hashes and both output file
hashes/sizes. It explicitly records `production_admitted=false` and
`database_staged=false`. This is a regional owned-feature projection artifact;
large PostGIS staging, resumable native engine builds, national capacity/source
admission, coastline/cartography, publication and production remain open.

`make osm-stream-test` now extends its existing independent native fixture with
projection process kill after committed feature rows, exact fresh/resumed/retry
artifacts, all 120,002 expected geometries/IDs, actual Bengaluru coordinates,
read-only prepared inputs and real projection tmpfs ENOSPC under the same
256 MiB/one-CPU worker cap. Existing small XML/PBF native SQL tests remain owned
by `make osm-input-test`; no browser journey changes.
