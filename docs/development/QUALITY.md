# Inactive source quality and repair review

`cmd/maps-quality` is a bounded Go operator command using real PostGIS in a
read-only transaction under `maps_ingest`. It writes immutable local review
artifacts. It has no import, activation, release promotion or admission command.
P04-W06 owns admitted release manifests and P05 owns authenticated product roles.
The supplied reviewer identifier is a local operator audit label, not product
identity or a claimed MapsDataApprover authentication protocol.

Use a P01 acquired-object manifest and immutable object root, an existing owned
output directory and a private DSN file (verified TLS by default). Source hash,
CRS and coordinate validation reuse W01. Plain polygon GeoJSON only; boundaries
must have unique `source_feature_id`. Metadata uses explicit `postal_code`,
`state_id` and `review_stratum` properties. Missing/invalid metadata is reported,
not inferred from geometry or source filenames. Strata are metro, peri_urban,
rural, mountain, international_border, coastal and island. These are adapter
fields, not an inferred mapping of actual uploaded sources.

```sh
maps-quality inspect --root INPUT --manifest source-manifest.json \
  --release CANDIDATE_UUID --dsn-file PRIVATE_DSN --output-root REPORTS
maps-quality review --root REPORTS --report CANDIDATE_UUID.quality.json \
  --expected-sha INSPECTED_REPORT_SHA256 --decision decline \
  --reviewer OPERATOR_LABEL --reason 'Explain the reviewed finding' \
  --output-root REVIEWS
```

`--local-insecure` is restricted by operator convention to isolated fixtures.
Credentials stay in private files and never appear in command results. The
command has a 20-second deadline; native SQL has a 5-second statement limit.
W01 byte/depth/vertex constraints apply. Quality additionally permits at most
32 features (496 unordered pair checks). Reports/decisions are at most 8 MiB.
The tiny budgets are not national processing capacity or all-India admission.

Invalid source geometry is quarantined in the report with unchanged source
object/manifest hash, lexically preserved source geometry/properties JSON strings, canonical EWKB, invalidity
reason and structural counts. `ST_MakeValid(method=linework)` creates only a
preview. Polygon splits, changed parts/holes/vertices and absolute preview
metrics are explicit. Invalid originals have null area/perimeter and null area
delta: subtracting an invalid polygon's computed area would be misleading.
Collapsed/collection repairs remain visible and cannot be approved as polygon
repairs; no collection extraction silently discards line/point content.
Valid holes/islands are never repaired. Approval/decline is a separate immutable
receipt bound to the exact report SHA and derivative EWKB hashes. It grants no
publication or source rights. A different decision requires a fresh inspected
report; an existing report/decision cannot be overwritten. Local filesystem
access controls protect these audit artifacts; hashes are not signatures.

Canonical EWKB retains double precision. Display-only simplification and a
0.0001-degree grid are labelled, including collapse and their canonical input
hash. Display geometry never drives metrics or pair diagnostics. WGS84
spheroidal area/perimeter are square metres/metres. Invalid, nonpolygon, empty
or very broad geometries (bbox spans >=180 longitude or >=90 latitude degrees)
have unavailable metrics. The broad-extent guard is conservative, not a survey
accuracy claim. Pair diagnostics identify duplicates, interior overlaps,
boundary contact with exact positive shared length, and separate proximity
within 1 metre. For exact disjoint pairs, diagnostic separation measures the
WGS84 length between planar closest endpoints; it is labelled separately from a
global geodesic minimum. This avoids geography distance tolerance rounding tiny
gaps to zero. Proximity never creates an edge; this report is not an adjacency
cache or a postal source correctness decision.

Optional `--baseline FILE --baseline-sha SHA` compares a prior report relative
to the input root. The baseline is checksum bound; its admission and review
context must be established separately. Every report requires review. A code
count change greater than 10% is flagged (exactly 10% is not); added/removed
records, changed state/PIN/stratum/canonical hash, lost strata and all absent
strata remain explicit even below that threshold. Actual visual review across
the seven strata and real admitted baseline comparison remain source/release
acceptance, not something synthetic reports establish.

Repeatable native integration command:

```sh
make quality-test
```

It uses isolated owned resources, a pinned PostGIS image and Linux arm64 Go
worker, 256 MiB memory, 1 CPU, 64 PIDs and 32 MiB scratch. Reports and decisions,
first failures, raw command logs and hashes are retained under
`evidence/P04/quality-runs/`. The independent two-latitude WGS84 test oracle is
regenerated with the existing checksum-pinned GeographicLib 2.1 environment:

```sh
.tools/topology-oracle/bin/python tests/fixtures/quality/generate_oracles.py
```

Native integration is not a rendered user journey; this work adds no UI. The
prior browser implementation/evidence is unchanged. Originals, uploads and
unrelated active previews/resources are preserved.

References: [repair structure/collapse](https://postgis.net/docs/ST_MakeValid.html),
[spheroidal area](https://postgis.net/docs/ST_Area.html) and
[geodesic perimeter](https://postgis.net/docs/ST_Perimeter.html).
