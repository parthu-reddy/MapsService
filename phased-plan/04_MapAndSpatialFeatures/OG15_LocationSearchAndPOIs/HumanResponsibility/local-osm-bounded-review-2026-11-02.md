# Existing Bengaluru OSM/search: bounded local review

Decision pending. This is a concrete proposal, not source admission or completed acceptance.

Approve use of the existing **12,035,420-byte Bengaluru OSM extract** and retained
**29,282,589-byte owned Nominatim index** for local P11-T001/P11-T004 tests. The
footprint is77.55–77.66°E/12.92–13.04°N; parent source timestamp is
2026-10-18T20:25:06Z. The derived PBF header omits a replication timestamp, so
lineage supplies the date; do not substitute its October25build time.

Exact source SHA-256: `301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1`.
Exact index SHA-256: `2c2862ed7ada6bd6f102d64979446e303a98ee19dfcc0c7460fb6536f1278b7c`.
The current source, index and362,317-record read model hashes match their existing receipts.
No new extract, index build or source refresh was performed for this proposal.

Current primary OSM copyright/licence and Geofabrik pages are retained with hashes.
OSM data is provided under ODbL1.0; preserve the attribution **© OpenStreetMap
contributors**, source/licence links and applicable database derivative notices.
Upstream terms do not substitute for the operator's exact scoped decision.

Accept known age/incomplete address fields and unknown ground-truth accuracy for
these local engineering checks. Thirty-two source-derived address drafts and prior
read-only native observations already exist; neither is an independent quality
review. P11-T004 still needs case-specific reviewed expectations and rendered
selection proof. P11-T001 still needs current source-pinned candidate/last-good
lifecycle and egress/provenance checks. General relevance/India acceptance remains
separate; these two procedures do not require a new national import or1000queries.

Scope conditions: owned local Nominatim only; keep originals/source date/lineage
and notices; isolated local tests, no production/public activation, no national
coverage/political outline/official postal/survey/safety approval. Reuse the
existing index. Any short candidate lifecycle fixture remains isolated, capped
at2GiB memory/4GiB scratch and8GiB free reserve; no resource expansion is inferred.

The user can approve or decline this exact bounded use. Approval is not inferred
from review resumption, existing imports or elapsed time. No upload or credential
is missing. If approved, retain the direct decision with exact proposal/source
hashes in `resources/local-search-source-use-decision-2026-11-02.json`.

All six requested originals remain in this continuation: political/source usage
P01-T013/P15-T022; official postal regional casesP07-T030; independently reviewed
India route casesP09-T030; local searchP11-T001/P11-T004.

Machine-readable proposal and current primary receipts: `evidence/acceptance/local-search-source/20261102T144042.512580Z/bounded-osm-proposal.json`.
