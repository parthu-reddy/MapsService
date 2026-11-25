# Custom-area geometry validation — P08-W02

`areas.NewCandidateValidator` and `Validator.Validate` provide an unmounted,
read-only Go validation composition. One instance pins a synthetic product
coverage snapshot from the existing postal read model. Reuse that instance so
its two validation slots bound SQL/GEOS/geodesic work. This is a server-domain
building block for W03/W04; there is no new HTTP route or editor journey.

Run `python3 scripts/areageometry/probe.py` for the native inventory and W01
draft regressions. Every run retains commands, failed and passing output,
input/oracle/image/binary/artifact hashes and ownership-checked cleanup under
`evidence/P08/geometry-runs/`. The harness owns a disposable, unpublished,
labelled PostGIS database and a read-only 256 MiB/one-CPU Go client. Principals
in the W01 regression are fixed native fixtures, not a login journey. The
independent fixture generator uses the existing pinned GeographicLib 2.1
environment and lock at `experiments/P02/topology/requirements-oracle.lock`.

The input is the strict W01 `Document`: EPSG:4326, Polygon or MultiPolygon,
longitude/latitude pairs only. No Feature/FeatureCollection, arbitrary CRS,
altitude, string/null coordinates, clamping or implicit ring closure is
accepted. Coordinates must be finite and within ±180 longitude/±90 latitude;
each ring has at least four submitted positions and identical first/last
positions. Split antimeridian-crossing edges (longitude jumps over 180°) into
explicit parts before validation. Empty/collapsed/invalid topology is rejected.
Nonfinite JSON syntax is malformed; overflow/underflow retains the W01 numeric
error. Valid JSON with out-of-range geographic coordinates is invalid geometry.

The adopted inclusive limits are 25,000 positions including ring closure, 100
polygon parts, and 100 holes in total across all parts. Linear preflight counts
the complete structure before SQL/GEOS. Above-limit input returns 422
`TOO_COMPLEX`; input is never truncated. W01 byte/nesting/duplicate-key/Unicode/
metadata/safe-number limits apply first. An HTTP owner must additionally refuse
any `Content-Encoding` and bound request admission before exposing this building block.

PostGIS validates OGC topology using
[ST_IsValidDetail](https://postgis.net/docs/ST_IsValidDetail.html). A
`GeometryIssue` identifies status, code, field, reason and an optional topology
location. Malformed coordinate structure returns 400 `MALFORMED_REQUEST`;
parsed invalid geometry returns 422 `INVALID_GEOMETRY`. There is no automatic
`ST_MakeValid`, snapping, simplification, hole filling, part union or clipping.
Explicit repair preview/consent remains W03 work.

The entire shape must be covered by the exact union of `product_supported`
coverage. Outer/hole-ring/island boundaries are included; hole interiors,
unsupported components and gaps between supported vertices are excluded.
Political-display coverage cannot admit a shape. A shape outside the snapshot
returns 422 `OUT_OF_COVERAGE` with a whole-geometry diagnostic. Missing or
unsupported context returns 503 `COVERAGE_UNAVAILABLE`, never an outside result.

The constructor accepts only the inactive synthetic source kind. It reads
source release, coverage release, source ID/hash and exact coverage-union EWKB
in one repeatable-read transaction. It requires 1–64 supported regions and at
most 10,000 total coverage positions before union work, and bounds the resulting
snapshot to 1 MiB. The snapshot hash binds those identities, exact bytes and
validation policy. Later operator read-model edits do not mutate an existing
instance; construct a new one for a new context. No active pointer or release is
changed, and no source-admission path is introduced.

Valid geometry normalizes only exterior/interior ring orientation using
[ST_ForcePolygonCCW](https://postgis.net/docs/ST_ForcePolygonCCW.html). It retains
Polygon versus MultiPolygon, parts, holes, closure and every binary64 position.
The authoritative fixed-little-endian EWKB has a SHA-256 identity. GeoJSON uses
Go's shortest round-trip encoding of those exact doubles, followed by a native
EWKB equality check. Display decimal rounding cannot replace this output.
Equivalent opposite orientations with the same start vertices have the same
identity. Ring start positions and part/hole ordering remain significant: this
is canonical byte identity, not a universal topological equivalence hash.
Input decimals follow IEEE-754 geometry semantics rather than arbitrary
precision decimal survey coordinates.

`Validation.Summary()` reports the bound context, shape hash, position/part/hole
counts, WGS84 spheroidal m² and perimeter metres. The
[area](https://postgis.net/docs/ST_Area.html) and
[perimeter](https://postgis.net/docs/ST_Perimeter.html) computations use canonical
geography, including subtraction of hole area and hole-boundary perimeter.
The independent Python GeographicLib oracles cover latitudes 12° and 28°,
with a frozen tolerance of max(0.002 m², 1e-9 relative) and 0.00001 m perimeter.
These tolerances compare algorithms on owned fixtures, not source accuracy.

The SQL stage has a two-second parent-derived deadline, 750 ms statement timeout,
250 ms lock timeout, read-only repeatable-read transactions and `maps_spatial`
role. Two calls can hold work slots; another returns 429 `VALIDATION_BUSY`.
Cancellation and dependency errors return 503 `VALIDATION_UNAVAILABLE`, release
slots and roll back. A killed connection may make its first request unavailable;
a separate caller retry can recover after pool replacement. No automatic retry
or mutation is concealed by the validator.

`Validation` copies returned bytes and is not a permission token or saved
revision. Existing W01 drafts remain unvalidated and unpublished. W04 must bind
validation to the selected coverage and current authority/concurrency/idempotency
transaction before acknowledging a usable canonical revision; W03/W05 own UI,
export, overlays and authenticated integration. No original scenario is closed
by this domain inventory. Actual source rights/India coverage, editor/device,
complete identity/product and production acceptance remain open.
