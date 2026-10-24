# Inactive routing coverage

`routing.NewCandidateCoverage(ctx, spatialReadPool, postalReadRelease, graphRelease)`
freezes an exact product-supported polygon union and its source identity from the
P04-derived synthetic postal read model. It requires `source_kind=synthetic` and
uses `maps_spatial` in a repeatable-read, read-only transaction. It cannot admit
an actual source, publish a release, read ingestion/private tables or mutate
coverage. Missing source metadata, empty coverage, invalid geometry or database
failure returns `COVERAGE_UNAVAILABLE`. Political display geometry is excluded.

`routing.CoveredCandidateHandler(pool, coverage)` exposes the calculation route
in a separate in-process engineering composition. The W02 smoke handler and
mounted product handler retain their existing behavior. No request, environment
variable or header activates the coverage candidate in `cmd/maps-routing`.
The separate contract is
`contracts/openapi/routing-covered-candidate-v1.json`; no browser or mounted
product API is widened. This composition has no capability-discovery endpoint;
W02's smoke capabilities retain their original scope.

Each request validates the W02 named coordinates, profiles/options and budgets,
pins graph/profile context, checks every requested location, calculates the
native route, then checks both endpoints of every leg and every segment of the
original decoded polyline6. `ST_Covers` includes outer edges, hole rings and
island edges; hole interiors and positive gaps fail. A union of adjacent
supported regions can cover a route spanning their shared edge. Covered vertices
alone cannot establish coverage of the connecting segments. Geometry is neither
clipped nor simplified for this decision. Numerical precision is the native
polyline6 output, 0.000001 degrees; there is no coverage buffer or tolerance.
The 50 m native search/51 m endpoint serialization bound does not expand coverage.

The pinned native [directions builder](https://github.com/valhalla/valhalla/blob/3.9.1/src/odin/directionsbuilder.cc)
copies the trip shape to its directions leg; the
[JSON serializer](https://github.com/valhalla/valhalla/blob/3.9.1/src/tyr/route_serializer_valhalla.cc)
emits that shape. The adapter requests polyline6 and never requests a display
simplification. The native fixtures retain the full returned path and original
source/configuration, including a hole lying between covered route vertices.
This precision describes candidate engine geometry, not survey accuracy.

The snapshot hash binds the source ID/hash, postal read release, coverage source
release, exact EWKB union, graph release and policy version. The in-memory union
cannot adopt later database edits; a new union/source/graph context gets a new
identity. A request can supply `coverage_snapshot` as well as `graph_release`;
a stale context returns 409 `RELEASE_MISMATCH`. Successful responses include
`coverage_snapshot`, `coverage_source_release_id`, `snapped_leg_endpoints` (the
start/end coordinates for each leg), and `coverage_validated=true`.
`production_admitted=false` remains mandatory. Coverage joins route identity;
computation time does not.

An outside requested point, snap or path returns 422 `OUT_OF_COVERAGE`. Only
native HTTP400/code442 becomes 422 `NO_ROUTE`; real disconnected components are
exercised. Engine failure/timeout stays 503 `GRAPH_UNAVAILABLE`; coverage query
failure stays 503 `COVERAGE_UNAVAILABLE`. No partial or zero-length success is
fabricated. Error messages contain no coordinates or native diagnostics;
caller-visible requested/snap/path evidence is retained by the owned test runner.

Water service admission uses explicit product polygons, including separately
authored water spans when appropriate. A land-only polygon does not silently
admit the water between islands. This implementation rejects unsupported ferry
options; actual ferry routing/exclusion/profile legality remains W04/W06.
The native disconnected fixture disables the optional connectivity grid and lets
actual pathfinding produce 442. That configuration participates in graph identity
and is not a production configuration recommendation.

Limits: 64 input product regions and 10,000 total canonical input vertices,
checked before union; 1 MiB serialized union; one-second snapshot load; read-only
queries use 750 ms statement and 250 ms lock timeouts. The existing four-second
request context includes coverage checks, graph checks and native routing.
One calculation per handler bounds capacity; cancellation propagates through
PostGIS acquisition/queries and native HTTP. Connection closure and recovered
capacity do not establish immediate preemption of arbitrary native CPU work.

```sh
python3 scripts/routingcoverage/probe.py
python3 scripts/routingcoverage/regressions.py
```

The native runner owns its labelled internal network, database volume and
containers; it retains commands, source acquisitions, manifests, sealed graph,
resource samples, HTTPS responses and first failures. Credentials stay in its
private runtime only. It imports coverage through the real P04 adapter before
copying the owned inactive read model with an operator fixture. Runtime checks
use a separate read-only role. It stops and restarts only its own database.
Snapshot L−1/L/L+1 structural SQL fixtures are labelled separately from acquired
source proof. No new rendered journey is claimed because no browser input changed.
Full source admission, actual India coverage, ferry/profile legality, authenticated
integration, original full scenarios and production acceptance remain open.
