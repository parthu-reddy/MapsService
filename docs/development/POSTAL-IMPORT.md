# Inactive postal and coverage candidates

`make postal-import-test` runs the reusable bounded native integration fixture.
It owns a disposable labelled database and worker; it preserves uploads, original
specifications, previews and unrelated resources. This is operator integration,
not a rendered browser journey. It imports no actual India source.

Build `./cmd/maps-postal-import` with the pinned Go SDK. After explicit operator
bootstrap/migration, use the restricted ingest login in a private DSN file:

```sh
maps-postal-import --root /readonly/acquisition-root \
  --directory-manifest directory-manifest.json \
  --boundaries-manifest boundaries-manifest.json \
  --coverage-manifest coverage-manifest.json \
  --release 00000000-0000-4000-8000-000000000001 \
  --dsn-file /private/ingest-dsn
```

Verified TLS is required; `--local-insecure` is only for an isolated local fixture.
The command returns safe typed diagnostics and candidate counts. It has a
20-second deadline and no serving/promotion operation. Stage in a capped worker
with a read-only acquisition root and only the private DB network. Its tiny
inclusive limits reuse W01: 1 MiB acquired objects, 64 KiB manifests, 1,000
records per source, 10,000 geometry vertices and JSON depth 64. Three source
objects are required. Missing inputs reject atomically. Archives, compression
and arbitrary source adapters are not enabled by this command.

Each source has a P01 acquired-original manifest and immutable SHA-256 object.
The exact manifest JSON/hash, original URI/hash and declared CRS are retained.
Unknown dates/rights stay unknown; technical staging never admits a source.
Directory format version one is explicit JSON, not an implicit CSV conversion:

```json
{"schema_version":1,"country_iso":"IN","offices":[
 {"source_office_id":"office-one","postal_code":"123456",
  "name":"Synthetic office","status":"active","coordinates":[1,1]}
]}
```

Office IDs use `[a-z0-9][a-z0-9_-]{0,79}`; names are nonempty and at most 256
UTF-8 bytes; PINs are exactly six ASCII digits retained as text. Status is
`active`, `retired`, `special` or `unknown`; it is never inferred from geography.
Coordinates may be absent/null, otherwise must be an explicit 4326 point. A
coordinate null element, extra ordinate, swapped/out-of-range coordinate or
unknown CRS rejects. Directory JSON fields outside this adapter reject. Original
record JSON, including omission versus null, is retained. Actual CSV column and
status mapping needs an explicit source adapter/review before actual-source use.

Boundaries and coverage are plain GeoJSON FeatureCollections, explicitly declared
EPSG:4326 or EPSG:3857. W01 hash, coordinate, reference and complexity validation
runs first. Boundary properties require `country_iso`, `postal_code` and
`source_feature_id`; coverage requires `country_iso`, `region_id` and `purpose`.
Country is `IN`; IDs follow the office ID syntax. Geometry must be valid nonempty
Polygon/MultiPolygon. Source properties/geometry remain separate from transformed
full-precision canonical MultiPolygon and constituent parts. No union, snap,
rounding, simplification, repair, hole fill or island deletion changes postal
boundaries. Duplicate source IDs reject at the first repeated ordinal before DB
writes, deterministically; distinct same-code features remain distinct. Native
geometry failure rolls back every source/entity in the batch.

Logical identity is `(country_iso,postal_code)`; candidate geometries additionally
include the release, source feature and component index. Offices remain many to
one. Code status is the sole agreed office status or `unknown` when conflicting.
Findings explicitly report conflicting statuses, missing directory records,
missing geometry and missing office locations. Directory-only codes do not gain
invented polygons. These findings do not establish full-source QA/admission.

Coverage `purpose` is `product_supported` or `political_display`. The internal
`CandidateCovers` query uses the union of product-supported canonical geometries,
never political display. It checks the entire point/line/polygon/multipart shape;
it never uses only a centroid and never clips. Covers semantics include outer,
island and hole-ring boundary points; hole interiors and gaps are excluded.
Missing supported coverage is unavailable, not a successful false result.
Coverage says nothing about postal completeness or road reachability. There is
no public coverage endpoint or advertised active dataset in this work.

The role can only select/insert candidate tables, not update/delete/admit or
mutate/read serving fixtures. A repeated release conflicts and leaves prior
rows intact; checkpointed job retries/idempotency belong to W05. Full quality,
repair-review and drift workflows belong to W03; production release admission
belongs to W06. Synthetic tests do not prove India coverage, rights or capacity.


## Explicit selected-source derivatives — 26 October 2026

The separate [selected-source adapter](POSTAL-SOURCE.md) now prepares bounded
CSV/sample derivatives. `--source-derivatives` checks immediate parent objects
and retains exact P01-derived manifests; the default importer remains
original-only. This does not admit sources or establish geographic coverage.
Failure diagnostics now use safe structured stderr records; stdout retains the
existing typed JSON response. The native recorder captures the streams separately.
