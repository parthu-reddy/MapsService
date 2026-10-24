# Acquired objects and inactive staging

Run `python3 scripts/implementation/probe_ingestion.py` for reusable unit/race
checks, actual Go command invocations and an owned, capped PostGIS integration.
It creates a separate database/network/volume and removes only its labelled
resources. Existing previews and uploaded sources are preserved. Failure logs,
exact commands, original/input/artifact SHA-256 and database/image versions are
retained under `evidence/P04/ingestion-runs/`. No browser UI changes in this work.

The Go worker consumes a P01 acquired-original manifest and its content addressed
object. It reads through an OS-confined root and hashes a bounded snapshot before
decompression or parsing. It requires an explicit `geojson` format, `none` or
`gzip` compression, and source `EPSG:4326` or `EPSG:3857`. It rejects ZIP/TAR,
external-reference documents, duplicate JSON keys, unknown/per-record CRS,
nonfinite/out-of-range positions and excessive nesting/features/vertices.
Properties containing URLs stay inert data; no URL fetch operation exists.

The current **tiny engineering contract**, compiled into `internal/ingestion`,
allows these inclusive limits:

| Resource | Limit |
|---|---:|
| Acquired object | 1,048,576 bytes |
| Expanded gzip | 2,097,152 bytes |
| Manifest | 65,536 bytes |
| Features per object | 1,000 |
| Total positions | 10,000 |
| JSON nesting | 64 |
| CLI deadline | 20 seconds |

These limits support tiny pipeline work. They do not authorise larger real-source
imports. The isolated integration worker has a read-only root, 32 MiB tmpfs,
256 MiB memory, one CPU, 64 PIDs and an internal database network. No internet
egress network is attached. Database statement/lock timeouts are 10/2 seconds.
Expanded input reads stop at limit+1 before JSON parsing. The harness separately
retains resource configuration; these bounds do not rate production capacity.

Example after operator bootstrap and forward migration with the existing
`maps-db` tool, using a dedicated login that inherits only `maps_ingest`:

```sh
maps-ingest --root /readonly/source-root \
  --manifest data/manifests/sources/example/acquisition.json \
  --release 00000000-0000-4000-8000-000000000001 \
  --format geojson --compression none --dsn-file /private/ingest-dsn
```

The DSN is read from a private file and errors never include it or payloads.
Verified database TLS is the default; `--local-insecure` applies only to the
isolated local fixture. Staging is an operator/worker command, with no public API.
The status numbers in its safe JSON issues follow the shared HTTP error contract;
they do not claim an HTTP endpoint exists.

Each transaction inserts `ingest.objects` and `ingest.features`, keyed by candidate
release/source/ordinal. Original source geometry/properties, full precision
canonical 4326 geometry and the separate 3857 display derivative are retained.
Coordinates beyond Web Mercator's latitude range retain canonical geometry with
a null display derivative. Native geometry failure rolls back the entire object.
The restricted role can only select/insert staging rows: it cannot alter serving
tables, delete stages, approve rights or set production admission. A repeated
release/source conflicts; checkpointing, retry/idempotency and candidate cleanup
are later P04-W05 work. Technical staging never activates data or admits sources.

The two CRS representations use explicit transformation, with independently
frozen one-degree Web Mercator point/polygon oracles. Numeric ranges alone never
select a CRS. A manifest must document a single interpretation; plausible mixed
coordinates without per-record declarations cannot be inferred from bytes and
remain a source-quality/review responsibility. Full directory/postal import,
quality/repair workflow, production release compatibility, actual India data and
source rights stay with their owning later work and external gates.
