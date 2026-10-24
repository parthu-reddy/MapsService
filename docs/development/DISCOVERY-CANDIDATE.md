# Public search and POI candidate

`internal/discovery` is the P11-W02 inactive public maps composition. It is
not mounted by the product edge/spatial services. The independent native suite
is `python3 scripts/discovery/probe.py`; source/product/full work-package and
original scenario acceptance remain open.

Go owns parsing, candidate preparation, read-only queries, native adaptation,
pagination and HTTP. The Python runner creates self-authored fixtures, invokes
Go/native engines and retains commands, hashes, failures, logs and resources.
No public geocoder, runtime download, active pointer or private-content read
is used. Source follow-up remains parked; no new human resource is needed.

## Request contract

The engineering handler uses these first-party shapes:

| Operation | Candidate request |
|---|---|
| Submit search | `GET /api/v1/search?q=...&limit=1..50` |
| Reverse | `GET /api/v1/reverse?lon=...&lat=...` |
| Public details | `GET /api/v1/features/osm:node:101` (also way/relation) |
| Bounded POIs | `GET /api/v1/pois?category=amenity:cafe&bbox=w,s,e,n&limit=1..50&cursor=...` |
| Nearby POIs | Same POI path with `lon`, `lat`, `radius_m` instead of `bbox` |

Query strings reject duplicate/unknown keys and malformed percent escapes.
Queries are at most 128 UTF-8 bytes before trimming; invalid UTF-8, control
characters and empty text fail. No source URL or native-engine parameters
are accepted. Literal SQL/HTML/wildcard-looking text is bounded data, and SQL
uses parameters. No ordinary telemetry captures query text, locations or IDs.
All candidate responses are `private, no-store` and buffered under 1 MiB.
Each handler has four nonqueued in-flight slots, an eight-second deadline,
a three-second read transaction and two-second statement timeout. Busy work
returns 429; cancellation propagates to SQL and native HTTP. Runtime database
pools remain bounded by the composing operator.

Coordinate grammar is explicitly `lonlat:77.6,12.98` or
`latlon:12.98,77.6`, with signed decimal components and optional spaces.
Bare numeric comma pairs return `AMBIGUOUS_COORDINATES`; values are never
swapped by inference. Nonfinite numbers, exponent notation in this grammar
and out-of-range coordinates fail explicitly. Six ASCII-digit PINs, or
`pin:` followed by six digits, remain text with leading zeroes. Postal lookup
returns the existing known/no-geometry/unknown/incomplete states. PIN and
coordinate dispatch do not contact the geocoder. `content:` returns
`PRIVATE_SEARCH_UNAVAILABLE`; its ACL product integration is deferred.
`place:`/`address:` and other text use the local forward engine.

## Sources, geometry and release context

The operator-only candidate builder matches exact acquired P04 OSM bytes and
configuration to a verified sealed W01 index. It copies the owned projection
into independent release-scoped public tables in one transaction. The runtime
has SELECT access through `maps_spatial`, with no ingest/private/migration or
publication capability. Repeating an occupied candidate ID fails. The source
hash, prepared projection hash, index identity and postal coverage reference
are returned. Effective dates remain null when the source has none.

Only a bounded union of `product_supported` coverage is frozen: at most 64
input regions and 10,000 aggregate input vertices. Political display geometry
cannot expand admission. Forward/reverse IDs must intersect the same owned
inventory/source; canonical geometry is fetched from that inventory rather
than accepting arbitrary engine addresses or coordinates. Complete geometries
must satisfy native `ST_Covers`; outside results are filtered. Reverse inputs
are checked before the native query. These are synthetic geometry checks,
not actual-source coverage admission or W03's complete confidence/language
contract. Reverse never claims an independently verified delivery address.

Details preserve typed OSM identities, unknown optional names/addresses and
explicit unavailable relation geometry. A known relation with unsupported
canonical geometry has `supported_coverage=false`, null geometry and
`geometry_status=unsupported_relation`. No representative polygon is invented.
Raw source tags and arbitrary engine attributes are not returned.

## POI limits and pagination

The initial explicit categories are cafe, library, hospital, school and pharmacy
under `amenity:`, supermarket under `shop:`, museum under `tourism:` and park
under `leisure:`. Unknown categories fail before querying. This is an owned
subset; every result page says `exhaustive=false`.

A request chooses exactly one bbox or centre/radius. Bboxes cannot cross the
antimeridian, exceed one degree on either axis or exceed 2,500 square kilometres
of native spheroidal area. Bbox membership uses canonical intersection and
full coverage. Nearby radii are positive and at most 25,000 metres; native
PostGIS geography uses spheroidal metres. Radius membership is inclusive with
an explicit 1 mm numerical allowance at the boundary; returned distance is
unaltered. Independent GeographicLib values check the distance and +/-1 cm
membership. These tolerances are engineering defaults, not surveyed accuracy.

GiST geometry/geography and release/category/typed-ID indexes bound the query
shape. Pages sort by typed feature ID in C collation; ordering is stable and
not a nearest-first ranking. A page fetches at most limit+1 records and never
exposes an unfiltered total. Five-minute AES-GCM cursors bind the complete
query, page size, immutable release and index, and last typed ID. Tampering,
expiration, changed limits/query or another release fails instead of combining
pages. Publishing/relevance/language/browser selection remain their owning work.

## Native fixture and remaining acceptance

The runner pins native arm64 Nominatim 5.3.2 with PostgreSQL 16/PostGIS 3.4.
It uses a two-GiB/one-CPU/256-PID, network-disabled owned container, separate
native-index and application databases, an actual sealed snapshot and real
HTTPS handlers. Test-only Unix trust stays inside that disposable container;
actual runtime connections use a non-superuser SELECT login. This configuration
is not deployment configuration. The PostgreSQL 18/PostGIS 3.6 application
migration regression is recorded independently by the standard database suite.

Synthetic engine/source interoperability does not establish actual India
coverage, rights, source completeness, an exhaustive POI index, the reviewed
1,000-query relevance corpus, private ACL integration, rendered map/route
selection, physical devices, amd64 support or production readiness. No browser
source changes in this slice, so no new rendered journey is claimed.

## Parallel-safe shared regressions

`python3 scripts/discovery/frozen_regressions.py` copies local source into an
owned verification directory and invokes the existing full CI, lifecycle and
packaging suites there. Toolchain/cache subdirectories are reused; dependency packages are copied
privately, and runtime directories are physical and independently owned.
No test assertion is removed. Actual command cwd, original reports and source
bytes are retained; Go copies receive `.go.snapshot` suffixes after compilation
to keep them out of normal Go discovery. Remapped reports change only input
paths, and retain the original unmodified report/hash. The source copy excludes
private/local configs, uploads, raw data, active runtime and previous evidence.
Shared MapLibre/AJV/type-generator dependency canaries must remain byte-identical.
`tests/testing/test_discovery_isolation.py` reproduces actual npm-ci cleanup in
a tiny private copy and proves the shared sentinel survives; root dependency
symlinks are rejected. macOS `.DS_Store` metadata is excluded from test evidence.

The runner verifies the copied discovery, index, postal, ingestion, database and
HTTP primitives still match the current workspace. CI/lifecycle/packaging prove
the frozen source composition. Concurrent unfinished routing code is not thereby
certified as current. This separates reproducible shared-boundary verification
from a current whole-workspace acceptance claim.

## P11-W03 presentation and coverage policy

`python3 scripts/discoverypolicy/probe.py` reuses the complete W02 native/API
inventory and adds independently authored W03 cases. Product routes remain
unmounted; no new browser journey or reviewed relevance corpus is claimed.

All candidate routes accept optional `lang`, an ordered comma-separated list
of at most three language tags and at most 47 ASCII bytes. Tags use a bounded
subset: a two/three-letter primary language, optional four-letter script and
optional two-letter/three-digit region. Tags are case-insensitive; whitespace,
quality weights, wildcards, duplicate tags and malformed values fail with
`INVALID_LANGUAGE`. This presentation preference does not enable a language's
search corpus or change native relevance ranking.

Each feature has a `label` with text, nullable language and explicit basis.
Preference order wins, with exact tag then progressively shorter parent tags;
then the original source name, a deterministically ordered alternate language
name, or `Unnamed feature (typed ID)`. Source names, addresses, identity and
canonical geometry remain unchanged. The fallback is nonempty even without a
name. Clients must render these source strings as text. POI cursors bind the
normalized language preference, so changing it requires a new page sequence.

Each feature page includes `interpretation`: the query method, unassessed
confidence, `address_verified=false`, unresolved ambiguity and the full
canonical-geometry coverage rule. Reverse adapts the nearest suitable native
source candidate, intersected with the owned inventory; it does not infer
address components, a delivery address, a calibrated probability, or unique
boundary membership. Nominatim documents this nearest-object limitation in its
[official reverse API](https://nominatim.org/release-docs/latest/api/Reverse/).
Effective source dates remain unknown when absent, and release source identity,
exact hashes and admission state accompany all feature pages.

Reverse inputs and nearby POI centres must be covered. Bbox POI requests must
intersect supported coverage; individual complete canonical geometries still
must be covered, including line segments and polygon interiors. Holes and gaps
remain excluded, boundary contact is inclusive and adjacent supported regions
are unioned. Political display geometry never expands supported coverage.
Coordinate/PIN dispatch retains its explicit postal coverage and ambiguity
states and remains independent of native geocoding. These checks establish
synthetic policy behavior; actual India admission and corpus evaluation remain
open.
