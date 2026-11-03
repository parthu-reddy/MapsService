# Four bounded local search expectations — independent review pending

The user has approved the exact local source/index use separately. This file
asks for review of the expected source records, before the new rendered tests.
Codex drafted these expectations; they are not independently accepted yet.

| Case | Submitted query | Expected selectable source record | Source label/type |
| --- | --- | --- | --- |
| LOCAL-SEARCH-01 | Shanti Hospital | osm:node:303924572 | Shanti Hospital / Point |
| LOCAL-SEARCH-02 | 9/10 Lloyd Road | osm:way:351415458 | Barkath Manzil / Polygon |
| LOCAL-SEARCH-03 | 9/9 Lloyd Road | osm:way:863800372 | Elegant Mabel / Polygon |
| LOCAL-SEARCH-04 | Lloyd Road | osm:way:72548230 | Lloyd Road / LineString |

For the two house queries, the expected numbers/street come directly from the
respective source `addr:housenumber` and `addr:street` tags. The partial street
query expects the source road; it does not invent a specific house address.
All four source geometries are present and marked within the declared local
footprint. Source record snapshots/geometry hashes are frozen separately.
The data date comes from the verified source lineage:18October2026, not build time.

For each query, a user must explicitly choose the named typed source record. Its
label/source/date and bounded geometry must remain identifiable, and the map must
centre on that selected record rather than silently choosing a different top
result. The new native/browser checks still have to demonstrate this behaviour;
review approval alone is not a test pass.

This review covers consistency with the retained community OSM records. It does
not certify current real-world business/house/address accuracy, general search
quality, national geography or production use. Existing32draft address cases,
including10previous empty exact observations, remain unchanged. No recall score
or1000-query quality gate is asserted or reopened by these four examples.

The machine-readable frozen proposal and exact source records are in `evidence/acceptance/local-search-source/20261102T144042.512580Z/address-case-review-proposal.json`
and `case-source-records.json` beside it. These contain no current tuned test
outputs. The user may approve these four expectations, request corrections or
leave their independent review pending. Retain any decision against this
proposal's exact SHA-256; do not infer it from source-use approval.
