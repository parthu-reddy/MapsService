# Local national search worker

`cmd/maps-national-search` implements a separate Go inactive Nominatim worker.
It reuses the country resource supervisor without raising regional search limits
or mounting a serving database. A search-specific source/operator approval is
required; basemap or routing grants are rejected before opening source data.
The initial worker-only checkpoint below preceded the later approved imports.
Current status: the first 19 GiB attempt hit its quota; one explicitly approved
32 GiB retry is running. Country search serving is not active. See the latest
checkpoint in `evidence/P04/national-search/20261029T050741.556393Z/current-summary.json`.

The pinned installed image is Nominatim 5.3.2/PostgreSQL 16. The fixed recipe
imports full OSM content with ICU, indexes, checks native database readiness,
freezes it, records exact source/recipe markers and creates a custom dump. Native
dump-list and SHA checks run before removing only that successful disposable
physical database. Failures retain their work. The Go sealer checks dump bytes,
native/source/recipe/version/count/cleanup identities and leaves restore,
relevance, geographic quality and serving admission pending.

All physical DB, source-copy, logs and dump files count toward one monitored
output budget. PostgreSQL uses UID100/group20 with group-readable files so the
host supervisor can inventory them. The fixed extra capabilities are CHOWN,
SETUID and SETGID. Root/source/recipe mounts remain read-only; native execution
has no external network, published ports or serving-index mount. Group20 is
explicitly local to this macOS worker; other host groups are refused.

## Reusable tiny verification

```sh
python3 scripts/national/probe_search.py
```

Run heavy jobs serially. The runner refuses to begin while another labelled
country builder is running. It creates unique owned output, retains source and
command hashes, and reconciles only exact labelled fixture identities during
normal completion or cancellation. It tests native import, quota, actual
import-log cancellation, completed-output protection and a distinct fresh-cluster
restore with source-backed forward/reverse queries and denied query-role writes.

For a failed restore harness, reuse a verified tiny import instead of importing
again:

```sh
python3 scripts/national/probe_search.py --restore-fixture ABSOLUTE_RETAINED_TINY_SEARCH_OUTPUT
```

This selective path hashes the existing snapshot before and after read-only
mounting and requires the exact authored tiny source SHA, at most four source
rows and the existing 256 MiB regional snapshot ceiling. It cannot run a country
restore. Its new PostgreSQL cluster lives in bounded disposable tmpfs, with a
different system identifier. A future country restore needs separately measured
resources and its applicable operator gate.

The initial two-feature native import produced an 18,109,542-byte dump with a
382,611,456-byte cgroup peak in about27seconds. Its quota and cancellation variants
passed. That parent remains failed because the restore test assumed16MiB would
contain all native reference data. Further retained harness failures exposed a
dropped-capability group traversal error, a reverse-POI-only assumption and
cross-UID process signalling. The final selective restore passed in10.023seconds,
with original cafe1forward and road9001reverse at the authored coordinate,
unchanged source/snapshot and denied query-role writes. A nearby reverse feature
is not a verified address. No country relevance/capacity result follows from
these tiny measurements.

Exact failures, reuse and verification are recorded in
`evidence/P04/national-search/20261029T010225.531074Z/native-engineering-summary.json`
and `evidence/P04/national-search-native/`. Country source/coverage, reviewed
English relevance, resources, original93procedure acceptance and production
remain unfinished. Existing Bengaluru search remains the workspace service.


## 29October2026: read-only preflight and current-disk candidate

`maps-national-search --preflight` accepts exact source/recipe/policy and a proposed fresh output without an approval file. It verifies canonical regular inputs/hashes and available local resources without starting a container or creating the attempt. It always reports operator approval required; normal imports still require their independent exact-source search review. See `evidence/P04/national-search/20261029T050741.556393Z/resource-preflights.json`. Default32GiB+8GiBreserve is short; the separate19GiBpolicy passed its technical preflight. A smaller monitored cap is not national capacity assurance.

`scripts/national/verify_search.py` is a separate read-only post-restore source-point QA tool. It binds exact build/corpus/snapshot/native-proof/recipe hashes, original expected integer IDs/names/coordinates, owned loopback Nominatim endpoint, a distinct restored PostgreSQL identity and live read-only non-superuser source marker before/after observations. Missing/merged native source-node results stay findings for review; centroid/identity substitution cannot manufacture a pass. It grants no full country relevance, PIN completeness, rights or UI acceptance. Tool model coverage passes; actual country execution awaits an imported/restored candidate.

The direct operator question for the concrete19GiB import is pending. No country search build or serving change is inferred from the user selecting this priority. Bengaluru search and the active India basemap/routing remain preserved.


## Current result — 29 October 2026

Both supplied operator decisions have been used. The19GiBfull import stopped during node loading. The32GiBretry stopped after2256seconds with JOB_DISK_QUOTA while clustering place, before a usable index/snapshot; no OOMkill was observed. About32.05GiBof logical failed output and all diagnostic/source records remain. The process supervisor removed only its owned native container. No new import or expanded retry is authorized. Authoritative outcome: `evidence/P04/national-search/20261029T050741.556393Z/retry32-outcome.json`.

The prepared optional country-search adapter binds actual sealed bytes, original-source QA and a distinct read-only restored database marker before/after projection. Its affected Go/Node/web models pass; it is inactive. Native main-city or national restore, source/relevance/geometry QA and a rendered search journey still need actual data and measured resource/operator gates. OSM postcode observations use a separate local development response and never claim official postal-directory or boundary completeness. India display/routing and Bengaluru search remain running. No upload or MacDroid transfer is needed now; the next storage proposal must follow measurement, not another speculative full import.


## Approved compact place and selected PIN candidate — 29 October 2026

The human approved a measured smaller candidate at `evidence/acceptance/maps93/20261029T102726.387626Z/operator-decision.json`. Original-source extraction produces311,001named settlement nodes (38,113,875bytes) with exact original IDs/names/aliases/point coordinates; this is not a full address/POI index or a Nominatim retry. Separate selected CSV lookup retains165,627office rows/19,586PINs and230invalid coordinate pairs as unavailable. Known codes do not acquire polygons, neighbours or active-office status. Root Chromium/Firefox current6cases pass; subpath verification and local acceptance are in progress. All14sharedCIgates pass at `evidence/P03/ci-runs/20261029T104800.293383Z/report.json`. Original350/507scoped counts and all93Maps procedures remain unchanged. Source/geographic quality/complete addresses, canonical national postal/admin/terrain, Java and deployed/full acceptance remain open.

Final compact result is locally active at8810: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. All source/CI/full12browser and affected4label checks pass with honest scoped reuse; current binary/referenced web assets and all20city/PINsource/livepinHTTPchecks pass. Whole-unit/full-address/geographic/source/Java/deployment/production and all93original Maps procedures remain open. The current decision resolves the compact local candidate only, and starts no additional Nominatim import.

## Nearby places ask for fewer rows (21 December 2026)

The release `search/pois` request (its URL comes from `/api/v1/release/v1/context`) used to ask Nominatim for 50 rows whatever the caller wanted. It now asks for half as many rows again as the
caller's limit (15 for the browser's 10) and asks for 50 only when the short answer does not prove itself. The page returned is the same.

- **Why it is safe:** Nominatim 5.3.2 reads a category query in order of distance in degrees (`poi_search.py`), so a short answer is the start of
  the long one. That order is not the order in metres. The short answer is used only when every unseen place must be further in metres than the
  last place returned, or than the radius when the page is not full (`unseenBeyond` in `internal/nationalrelease/geocoder.go`).
- **Measured on staging, one request at a time, 8 rounds, six corpus queries:** 15 rows took 62 to 129 ms at the median, 50 rows 95 to 170 ms. That
  is 31 to 43 ms less for each query. All six short answers were the start of the long one, gave the same ten places and proved themselves.
- **When the short answer is not enough** the request costs both queries. None of the six corpus queries needs that.
- **Not changed:** the 50-row limit itself. A place behind the 50 nearest in degrees is still not seen.
- **Guards:** `internal/nationalrelease/nearby_test.go`, with planted defects in `internal/nationalrelease/nearby_mutations.json`.
