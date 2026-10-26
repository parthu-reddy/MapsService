# OpenCity reference and dataset reuse — 26 October 2026

The user supplied [this OpenCity resource](https://data.opencity.in/dataset/india-pincode-maps-2025/resource/962ca587-6a88-4ee2-89f5-14a20aa3a183),
asked that it be remembered, requested a comparison with supplied data, and
instructed that duplicate datasets be retained but marked unused for now rather
than repeatedly parsed. The source-use decision is recorded in
[SOURCE-SELECTION.md](../../../../docs/data/SOURCE-SELECTION.md) and the
[selection registry](../../../../config/data-source-selection.json).

## Receipt and execution checklist addendum

- [x] HR02-19 — OpenCity resource URL provided for future reference.
- [x] Public CKAN resource/dataset metadata captured through the normal public
  APIs. The web reader's first HTTP 403 remains a separate retrieval finding.
- [x] Supplied-resource inventory checked: the exact OpenCity KMZ is **not
  present**. The catalogue lists a 21,297,054-byte archive, with an empty checksum
  field. Dataset metadata describes a government May-2025 map, source
  `data.gov.in`, and licence label “Other (Public Domain)”; these are distributor
  claims, not authenticated upstream or permission approval.
- [x] One bounded 65,536-byte HTTP range read (206) inspected the ZIP central
  directory without extracting or parsing geometry. Its sole member is
  `india_pin_codes_2025.kml`, 80,137,100 uncompressed bytes. The existing
  `Datagov_Pincode_Boundaries.kml` is 74,444,825 bytes. They cannot be identical
  byte objects; semantic overlap remains **unverified**.
- [x] OpenCity marked **reference only / do not use for now**. No full archive
  download, conversion, source intake, geometry parse or import was performed.
- [x] Existing GeoJSON candidate equivalence reused after rechecking current
  upload hashes and the exact existing comparison evidence. The 19,312 PIN and
  property inventories match; all nine representation differences have explicit
  comparison evidence. Select `All_India_pincode_Boundary-19312.geojson` for
  future polygon engineering; hold `Datagov_Pincode_Boundaries.geojson` as the
  equivalent backup. This does not assert equal file hashes or upstream lineage.
- [x] KML/Parquet/Shapefile alternatives marked **do not use for now** for another
  polygon parse, with cross-format equivalence still unverified. Display PMTiles
  and the office CSV keep their distinct roles. Original data paths are retained.
- [ ] Source admission, source-effective dates, applicable terms and remaining
  quality acceptance stay open; no work package or original scenario is promoted.

## Verification scope and reuse review

Applicable pitfalls: CP-006/009/018/023/031. Reuse the existing complete postal
inventory, nine-pair PostGIS comparison, explicit ring-order comparison, receipt
hashes and source manifests. Those already cover the relevant candidate
equivalence; do not reparse both complete geometries or rerun native/browser
suites for a source-selection note. Inspect all listed properties and changed
PIN sets, verify their recorded artifact hashes and current source hashes, check
selection invariants and confirm canonical manifests/uploads are unmodified.
The bounded metadata/hash audit adds no application test or runtime acceptance.
Expected local audit runtime is under ten seconds; network requests have separate
20-second bounds and retained safe operation/stage/run/elapsed/error observations.

The [report](../../../../evidence/P01/opencity-source-review/20261026T012732.502753Z/report.json)
retains raw public metadata, bounded ZIP-directory bytes, exact hashes, commands,
selected/held inputs and verification results. Existing implementation/execution
proofs remain at their recorded source/scope. This is a receipt/selection
addendum; independent engineering can continue and no new upload is requested.
