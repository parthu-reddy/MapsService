# Public postal read API

`make postal-api-test` owns a capped disposable PostGIS database and Go worker.
It exercises real HTTPS handlers with a restricted spatial login after the actual
P01 acquired-original and P04 postal parser/stager. An operator copies only the
owned synthetic batch into the new read model. This setup is native integration;
there is no rendered browser journey in W01. W04 owns the postal explorer UI.
The fixture's manually declared empty graph tests the read state only; W02 owns
exact graph construction and acceptance. Nothing promotes inactive candidates,
admits actual sources or activates a production release.

The spatial handler exposes these public GET routes:

- `/api/v1/countries/IN/postal-codes/{code}`: status, all offices, directory and
  geometry presence, completeness and distinct directory/boundary/coverage IDs.
- `/api/v1/countries/IN/postal-codes/{code}/geometry`: explicit canonical GeoJSON
  Feature, source feature IDs, holes/parts and release. Uses 17 decimal places;
  never substitutes an MVT/display derivative. The ETag hashes the exact body.
- `/api/v1/countries/IN/postal-codes/{code}/neighbors`: bounded default edge
  summaries. W01 reads an explicitly completed compatible graph; W02 builds it.
- `/api/v1/countries/IN/postal-codes/at-point?lon=...&lat=...`: covers-style
  matches, every boundary candidate, ambiguity and supported-coverage state.
  `/api/v1/postal-codes/at-point` is a compatibility alias fixed to IN.

Every route accepts an optional `release_id` pin; a different pin returns 409
`RELEASE_MISMATCH`. Only six ASCII digits are accepted as code format, preserving
leading zeroes, consistently with P04. This does not certify code existence or
an actual national numbering rule. Unsupported countries are 404
`UNSUPPORTED_COUNTRY`. Unknown/repeated/malformed query keys reject with 400;
method violations are 405. No legacy PIN aliases or unbounded lists are mounted.

| Condition | Code detail | Geometry | Neighbours |
|---|---|---|---|
| Malformed code | 400 MALFORMED_REQUEST | same | same |
| Absent from complete directory | 404 UNKNOWN_POSTAL_CODE | same | same |
| Absent from incomplete directory | 409 INCOMPLETE_DATASET | same | same |
| Known directory-only code | 200 GEOMETRY_UNAVAILABLE state | 404 GEOMETRY_UNAVAILABLE | 409 GEOMETRY_UNAVAILABLE |
| Geometry present, incomplete dataset | 200 INCOMPLETE_DATASET state | 200 with dataset_complete=false | 409 INCOMPLETE_DATASET |
| Complete geometry, graph missing | 200 AVAILABLE | 200 | 503 ADJACENCY_UNAVAILABLE |
| Complete compatible graph, zero edges | 200 AVAILABLE | 200 | 200 COMPLETE_EMPTY, complete=true |
| Graph references another boundary | unchanged | unchanged | 409 RELEASE_MISMATCH |
| Missing release/source metadata | 503 DATA_RELEASE_UNAVAILABLE | same | same |
| Database unavailable/denied/timed out | 503 POSTAL_UNAVAILABLE | same | same |

At-point returns `MATCH`, `AMBIGUOUS_MATCH`, `COMPLETE_EMPTY`,
`INCOMPLETE_DATASET` or `OUT_OF_COVERAGE` with explicit booleans and an array.
Hole interiors have no match; rings are boundary matches; islands remain intact.
No-match within complete supported coverage is complete-empty; incomplete data
stays partial, including when matches exist. Any incomplete code conservatively
prevents a complete point answer even if the release flag says complete. Political display does not extend
supported coverage; coverage does not prove postal completeness or reachability.
A missing product coverage dataset is 503 COVERAGE_UNAVAILABLE.

All reads use one read-only repeatable-read transaction and the maps_spatial role,
a three-second request deadline, two-second statement timeout and bounded pool.
Offices, point candidates and neighbours cap at 128; a larger result is 422
TOO_COMPLEX, never truncated success. Encoded output caps inclusively at 1 MiB.
W03 adds pagination, conditional geometry, cache/fallback and pinned serving snapshots.
Every current HTTP response uses no-store with conditional canonical geometry ETags; no negative cache can convert missing or
partial data into a complete empty set. Sources expose exact IDs, SHA-256 and
nullable separate effective/acquired timestamps. Unknown dates remain null.

The process defaults to unavailable. To compose an operator-provisioned snapshot,
configure `MAPS_POSTAL_DSN_FILE` (regular private file, <=4096 bytes, no group/other
permissions), `MAPS_POSTAL_RELEASE_ID`, and a verified TLS DSN with no plaintext
fallback. No credentials go in documentation. A separate login must have only
maps_spatial membership; tables grant it SELECT, with no publication/write rights.
`MAPS_POSTAL_ENGINEERING=owned-local` permits explicitly labelled synthetic rows
for a local preview. Without it synthetic releases fail closed. Production
publication must supply admitted rows through the later operator/release owner;
this work does not implement or approve that gate. Edge capabilities and default
deployment remain unavailable; the public proxy/composed client is future work.


## W03 bounded pages and disposable public cache

`make postal-cache-test` runs the reusable isolated PostGIS + pinned Valkey
inventory. It retains failures, HTTP/schema observations and actual cache/database
stop/restart controls. This is synthetic native/API evidence, not rendered E2E.

Neighbour GET parameters: `include_corners=true|false` (default false),
`limit=1..128` (default 32), and optional signed `cursor`. Explicit inline
geometry requires `include_geometry=true&format=geojson`. Default summaries
contain no neighbour geometry; inline FeatureCollections contain exactly the
requested neighbours with canonical parts, holes, binary64 coordinate precision,
relation, shared length and boundary release. Target metadata is separate.
`total_count`, `returned_count` and nullable `next_cursor` describe the page.
Cursors pin all source metadata, postal/boundary/adjacency releases, algorithm,
target, corner/format flags and page size; tampering/expiry is 400, incompatible
context is 409 RELEASE_MISMATCH. Cursors last five minutes.

The read remains in one repeatable-read, read-only transaction with a three-second
context, two-second SQL timeout and 500 ms lock wait. The database checks current
source/graph compatibility before a cache hit. Errors, unknown/missing/incomplete
states are never cached. A complete known empty set may be cached for 60 seconds.
Cache entries are signed, key-bound and expiry-checked; corrupted, missing,
evicted or unavailable entries fall back to the same bounded database query.
Cache I/O has a 150 ms limit per operation. HTTP remains no-store while canonical
geometry supports GET If-None-Match (including weak/list matching) with empty 304.
No shared private data cache or production activation/pointer is introduced.

Bounds: 128 total neighbour candidates, 128 offices, 100 KiB encoded summary,
20,000 inline page vertices and 1 MiB encoded inline/detail output, all inclusive.
Excess produces 422 TOO_COMPLEX with a smaller-page/individual-detail remedy;
there is no simplification, links-only substitution or partial success.

Optional production cache configuration uses `MAPS_POSTAL_CACHE_ADDRESS`,
`MAPS_POSTAL_CACHE_USER`, `MAPS_POSTAL_CACHE_PASSWORD_FILE`,
`MAPS_POSTAL_CACHE_CA_FILE`, `MAPS_POSTAL_CACHE_SERVER_NAME` and
`MAPS_POSTAL_SIGNING_KEY_FILE` (exactly 32 random raw bytes, private regular file).
Verified server TLS is mandatory; no insecure production switch is provided.
Replicas/release configurations need the same signing key for cursor continuity.
With no configured cache the database path works and a process-local random key
signs cursors; restarting then invalidates those ephemeral cursors. Tests alone
permit plaintext on their owned internal disposable network. Cache capacity is
bounded by the operator's Valkey maxmemory/eviction settings; no national capacity
or production certificate/deployment acceptance follows from the fixture.
