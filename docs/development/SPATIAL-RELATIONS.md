# Bounded spatial relation domain

P07-W06 / OG12 implements `internal/relations.Analyzer`. The domain is unmounted:
`POST /api/v1/spatial/relations` continues to return 404. Approved authenticated
HTTP admission, private-area adapters and complete P07-T032–T039 acceptance remain
deferred under the maps-first schedule. Fixed actors in native tests are trusted
application inputs and do not constitute an authentication journey.

Run `make spatial-relations-test` for isolated PostGIS integration, ordinary race
checks and vet. The runner uses pinned existing images, independent frozen
GeographicLib oracles and uniquely labelled capped resources; it preserves failed
runs and removes only its own fixture. Results, commands and input/binary/artifact
hashes live under `evidence/P07/relations-runs/`.

`relations.Decode` accepts one strict JSON object with `crs: "EPSG:4326"`, a
`target: {id, geometry}`, either `candidates: [{id, geometry}]` or a finite
`selection: {source: "postal", country_iso: "IN", release_id,
boundary_release_id, postal_codes: [...]}`, `limit: 1..32`, optional
`include_geometry` and an optional signed `cursor`. Shape geometry is canonical
unsimplified Polygon/MultiPolygon GeoJSON with finite two-dimensional lon/lat
positions. Caller CRS members, features, mixed CRS, unknown request fields,
wildcard discovery and private selectors are rejected. Actual source admission
is inherited from postal release provisioning; this work admits no source.

The trusted `Actor{ID, Approved}` is separate from JSON. The caller must derive
it from current identity/approval checks at eventual HTTP integration. Current
anonymous/unapproved domain admission is rejected before data access, and every
private/unknown source selector has the same nondisclosing unavailable answer.
A source request freezes metadata, provenance and complete canonical shape bytes
in one repeatable-read read-only transaction on the restricted maps_spatial
capability. Candidate IDs must all have geometry; a missing shape is an error,
never an empty successful set. Explicit geometry needs no source release and
never acquires an official postal identity merely from a label.

The existing exact `postal-exact-wgs84-v1` classifier supplies DE-9IM and geodesic
metres. Edges, corners, overlap, containment and identity remain distinct. Positive
gaps are DISJOINT with a separate inclusive `within_3m_diagnostic`; proximity
never creates an edge. Inline results contain the full candidate geometries for
the page, with IDs and relation properties; the target is separate. No shape is
snapped, repaired, simplified or silently replaced with a link.

Bounds are engineering defaults: 1,048,576 request/response bytes, 25,000 total
vertices across target and all selected candidates, 100 parts and 100 holes per
geometry, 128 candidates and 32 results per page. Whole-request overflow is 413;
geometry/computation/output excess is 422 TOO_COMPLEX. Malformed fields are 400;
invalid topology is 422 INVALID_GEOMETRY; nonfinite parsed numeric values are
422 UNSAFE_NUMBER. A future compressed transport must bound compressed bytes and
expansion independently; Decode accepts uncompressed bytes only. Global crossing
and polar normalization are not added by this India-first slice.

Every page revalidates the entire admitted geometry budget and topology. The
cursor is HMAC signed with a separately provisioned 32-byte key, expires after
five minutes, and binds actor, request, actual shape bytes and source metadata.
Changing any of those invalidates it; the same key is required across replicas.
There is no analysis cache or official-cache write path. Database wrapper
`spatial.bounded_relation_v1` has fixed SQL and a locked search path and enforces
pair complexity before delegating to the operator-only classifier. Its narrowly
scoped SECURITY DEFINER capability cannot accept SQL or access resources by ID;
the existing unbounded helper remains denied to runtime roles.

The domain has a three-second context, two-second per-statement limit, 500 ms
lock limit and one-second rollback cleanup bound. It propagates client
cancellation/deadlines, maps database statement computation limits to TOO_COMPLEX
and dependency failures to SPATIAL_UNAVAILABLE. Errors must be discarded by a
future transport adapter rather than serialized as a successful partial page.
There are no persistent jobs or publication operations. These local bounds and
fixture resource caps are not national capacity measurements.


27 October2026: `relations.CandidateHandler` now supplies the bounded POST transport with an injected trusted current-actor resolver. The product route remains unmounted. Candidate TLS tests cover exact native classification, strict JSON/bytes, signed pages, cancellation and official-cache separation; fixed principals are not Java sessions. Requests are identity encoded only. Client context propagates into the existing read-only SQL deadline; failed/partial pages never return200. Safe operation/stage/correlation/elapsed/classification diagnostics omit query bodies and geometry.
