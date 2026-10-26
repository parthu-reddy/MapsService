# Selected postal source adapter

Run `make postal-source-test` for the bounded engineering adapter and inactive
native PostGIS staging. Selection is owned by `config/data-source-selection.json`.
The exact selected Kaggle parent is hash-checked; the existing nine-feature
`0-sample.geojson` is reused only with its complete verified parser/config/artifact
closure. No held polygon dataset or alternate format is parsed. The separate
office directory has one bounded CSV scan. All originals remain preserved.

`maps-postal-source` accepts explicit directory/sample paths and SHA-256 pins. It
hashes bounded regular-file snapshots before parsing, accepts the exact eleven
CSV columns, preserves PIN strings and source row ordinals, and retains source
values in its lineage sidecar. It emits at most 1,000 selected offices/features,
uses a 32 MiB CSV/200,000-row scan cap, 65,536 decoded bytes per row and a 1 MiB
selected provenance cap. Existing 1 MiB derivative and 10,000-vertex geometry
caps remain. Invalid UTF-8, layout, coordinates, JSON/geometry, quota and hash
failures refuse without staging. Cancellation and a 20-second CLI deadline apply.

Boundary geometry numeric tokens and all source properties are preserved.
`Pincode` maps to the explicit postal domain field; sample-feature IDs and office
row IDs are local identifiers scoped to their exact source/sample hashes, not
claimed upstream stable identifiers. Repeated same-PIN offices/features remain
distinct. Delivery and office type do not establish lifecycle status: status is
`unknown`. If either coordinate is absent/NA, no point is invented; original
coordinate fields remain in the source rows for quality review.

`maps-postal-import --source-derivatives` explicitly opts into P01-derived
directory/boundary manifests. Their immediate parent objects must exist and
match SHA-256 under a separate 32 MiB streaming hash cap. Internal envelope
normalization reuses the unchanged original-only validator and geometry budgets;
stored manifests retain `record_kind=derived`, parent hashes, null original URI,
derivative URI and pending gates. Coverage still requires its own original
manifest. The fixture uses synthetic engineering coverage only.

The independent Python oracle compares every selected CSV row and original
sample feature against the Go output. Actual native staging verifies all nine
boundaries/14 parts and 81 offices, exact source geometries/properties, derived
manifest identity, unknown status and unchanged serving sentinels. It adds no
source/rights/coverage admission, complete directory QA, national import/build,
postal completeness, product/browser or production acceptance. CLI failures
retain safe operation/stage/run correlation/duration/cause on stderr.
