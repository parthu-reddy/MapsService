# 11 — Detailed test strategy, fixtures and boundary oracles

**Revision:** 1.2, 19 October 2026. All application scenarios in this package are **planned**, not implemented or executed. Scenario catalogues specify observable outcomes; they do not replace real test code, admitted source data or evidence.

No finite suite proves every possible input, browser, road, failure interleaving or future dataset. The engineering target is explicit coverage of every identified requirement, work package and relevant failure class, supplemented by generated/property-based/fuzz tests and post-release regression cases. A missing required capability, source, command or oracle remains an open gate.

## Scenario records and execution layers

Each machine-readable case has a stable `Pxx-Tnnn` or cross-service `XC-Tnnn` ID; owning phase; category; R/U/work-package mappings; preconditions; ordered actions; observable expected assertions; intended evidence; `status: planned`; and core/future applicability. The scenario counts and traceability are checked separately from application execution. Use the [coverage index and cross-service procedures](TEST-SCENARIO-COVERAGE.md) to navigate the cases and inspect the complete linkage map.

| Test layer | Purpose | Evidence needed before claiming a pass |
|---|---|---|
| Unit/property | Parsers, limits, canonicalisation, scope/time/value semantics and algorithms | Deterministic assertions, independent expected values and failing seeds preserved |
| Spatial fixture SQL | Exact relationships, geometry quality, coverage and metric calculations | Known geometry inputs, database/tool versions, exact classifications and independently checked metrics |
| Contract | HTTP schemas, status codes, permissions, encoding and engine adapters | Concrete request/response or decoded payload; no mock-only runtime claim |
| Integration | Real DB/cache/identity/Martin/Valhalla/local geocoder and worker interactions | Actual service versions, active releases, trace and persisted state assertions |
| Browser/E2E | Complete public/editor/publisher workflows and real map rendering | Browser/device identity, API/canonical-feature assertions, screenshots/traces and accessibility checks |
| Performance | Declared workload/cold/warm/hotspot/stress/soak and device budgets | Raw histograms, arrival/dropped-work accounting, correctness samples and resource measurements |
| Security/recovery | Alternate access paths, abuse, revocation, faults, backup restore and release rollback | Actor/request/effect proof, injected failure/crash point, actual restore integrity and recovery timings |
| Source/legal admission | Actual source identity, terms, quality and applicable operator review | Original resource/hash/terms and reviewed acceptance; software tests cannot invent this evidence |

Use existing source-independent fixtures first. Repeat relevant suites on the actual admitted India releases before acceptance. A synthetic six-square graph is useful for correctness, but cannot establish India postal completeness or national routing capacity.

## Shared fixture registry

Fixture IDs below are specifications for later test assets, not a claim those data files already exist. Freeze their exact bytes/configuration and hashes when implemented. Keep fixture data separate from production originals and label synthetic geography clearly.

| Fixture family | Required contents | Independent oracle |
|---|---|---|
| FX-ACTOR | Anonymous, viewer, approved editor A/B, publisher, revoked editor, expired session, scoped machine client | Explicit actor×operation×resource visibility matrix, including each alternate data path |
| FX-POSTAL | Edge/corner/gap/overlap/hole/multipart/tiny-edge/island/invalid cases below | Known topological relationship, entity identity, symmetry and metric reference |
| FX-COVERAGE | Polygon with hole, boundary, island and disconnected components; border-route and ferry/water policy cases | Full shape/path coverage under documented boundary semantics |
| FX-ROAD | Directed two-corridor graph, parallel service road, grade-separated crossing, split/merged graph releases and partial edges | Legal admissible path/intervals under known weights and controls |
| FX-META | Template-free arbitrary fields; unrelated construction/inspection/name records; null/false/0/empty/nested/Unicode/large-ID cases | Exact preserved types/values, ownership, subject/path revision and effective-time semantics |
| FX-TIME | Fixed clock and explicit UTC/offset departure inputs, expiry boundaries and withdrawal versions | Half-open interval and pinned-request context; no wall-clock/flaky sleeps |
| FX-ASSET | Tiny vector tiles with known IDs/layers/quadrants, matching styles/glyphs/sprites and a small immutable archive | Decoded feature/schema/XYZ identity and exact archive-byte ranges |
| FX-DEM | Flat field, known ramp, no-data patch, declared vertical datum and route sample points | Expected profile samples/units/order; no-data distinct from zero elevation |
| FX-SEARCH | Reviewed exact PIN/coordinate/name/address/POI corpus with scripts/typos, unknowns and private records | Reviewed relevant results, source/coverage state and per-language metrics |
| FX-RELEASE | Compatible G1/G2, postal/adjacency/style/search/control combinations and deliberately incompatible manifest | Explicit allowed combinations and prior known-good release; in-flight version pinning |
| FX-FAULT | Reproducible DB/cache/identity/engine/object-store/network/disk/clock and worker crash points | Acknowledged-write durability, no privacy loss and honest unavailable/recovery behaviour |

## Exact postal geometry examples

Use SRID 4326 and the following literal coordinate definitions for topological fixtures. Geographic fixture context is synthetic. Derive exact WKT/GeoJSON bytes once and record the fixture checksum; never derive expected relationships by calling the same production helper under test.

| ID | Definition | Pair oracle against A unless stated otherwise |
|---|---|---|
| A | Square `[77.00,12.00]` to `[77.01,12.01]` | Canonical reference polygon |
| B | Square `[77.01,12.00]` to `[77.02,12.01]` | Shared vertical edge at longitude 77.01; positive line length |
| C | Square `[77.01,12.01]` to `[77.02,12.02]` | One corner only; not default edge neighbour |
| GAP | Rectangle from longitude `77.01000001` to `77.02`, latitude 12.00–12.01 | Positive gap remains no exact contact, regardless of being below 3 m |
| OVERLAP | Rectangle from longitude `77.00999999` to `77.02`, latitude 12.00–12.01 | Interior overlap; defect rather than neighbour |
| TINY | Rectangle longitude 77.01–77.02, latitude `12.00999999`–12.02 | A tiny positive shared line; edge neighbour without hidden minimum business length |
| HOLE | Outer square `[77,12]`–`[77.03,12.03]`, inner hole `[77.01,12.01]`–`[77.02,12.02]` | Against a polygon filling that exact hole: shared inner ring, valid edge relationship |
| MULTI | One piece shares A's east edge; a second disconnected piece is remote | One logical pair, not duplicated by piece joins |
| ISLAND | Remote valid polygon inside declared synthetic coverage | Complete empty neighbour set differs from unavailable geometry |
| INVALID | Bow-tie ring with crossed edges | Rejected/quarantined until an explicitly reviewed repair; no fabricated exact relation |

For B's common edge compare geodesic distance between the known endpoints using an independent trusted implementation, with an explicit numerical tolerance documented in the fixture. Do not equate `0.00003` degrees with 3 m or use a buffered nearby border as an exact shared length. Repeat metric fixtures at several latitudes. Do not round before testing positive shared length.

Additional generated cases include ring reversal, coordinate-order errors, duplicate vertices, repeated closing vertex, zero-area collapse, GeometryCollection repair output, very long rings, holes touching outer rings, multipart duplicates, containment/identical polygons and boundaries exactly coincident with coverage. Final relations use canonical shapes rather than tile simplification.

## Routing and control oracles

FX-ROAD contains two directed admissible corridors from S to T with independently assigned objective costs, for example 200 cost units on one corridor and 300 on another. Applying a validated factor to a known segment can make the second corridor preferable. These are **objective cost units**, not invented travel-time or distance measurements. Verify legal edge membership, declared objective and reported revision rather than insisting equal-cost alternatives have identical geometry.

Add a road crossing with different OSM node IDs/level, a parallel service road, a one-way segment, a turn restriction, a truck dimension restriction, a ferry choice, a disconnected component and an outside-coverage detour. A strong preference factor must never override hard access/one-way/turn/vehicle legality. An exclusion that removes every legal path returns a declared no-route state, not an illegal or silently uncontrolled fallback.

Policy application has a deterministic contract:

- Arbitrary descriptive attributes never execute as rules. Only separately approved typed controls enter the routing adapter.
- Validate values before forwarding to an engine that might clamp or ignore them. Unsupported required controls produce 422 `UNSUPPORTED_ROUTING_CONTROL`; invalid finite control values produce 422 with a typed issue; syntactically invalid JSON/NaN is 400.
- Hard road legality and hard exclusions dominate soft preferences. Conflicting controls are rejected at approval with 409 `CONTROL_CONFLICT`, unless a documented non-conflicting composition/precedence rule applies. Equal priority cannot silently select a random winner.
- Evaluate approval/withdrawal at request acceptance; evaluate each control's `[from,to)` effective interval at the pinned explicit `depart_at`, not accidentally at request wall clock. Per-edge traversal-time applicability requires a separate documented ADR and tests; it is not implied. Pin graph/profile/control revision and time context per accepted request. In-flight output identifies that snapshot; new requests resolve current approved state. Snapshot pinning never freezes private-content access rights. Urgent live-closure cancellation is a separate feature.
- Cache keys include graph/profile/control version and relevant time context. A metadata-description edit invalidates enrichment; a control edit invalidates affected route computations. A stale event cannot restore a withdrawn rule.

Test invalid factor range, negative/zero where unsupported, infinity/NaN representation, malformed polygons, huge rule sets, opposing direction, overlapping intervals, conflict, same-edge partial scope, future departure, midnight/offset changes, and concurrent approval/withdrawal. Engine evidence must distinguish preference cost from ETA and true safety/legal restrictions.

## Metadata value and revision oracles

- For custom attributes, missing key, JSON null, empty string/object/array, `false` and numeric `0` remain distinct values. Specify JSON Patch `add`/`replace` (including null) and explicit `remove`, or an equivalent set/remove contract; do not use Merge Patch's null-as-delete semantics. Typed required envelope fields may reject null independently.
- Reject duplicate JSON object keys with 400 `DUPLICATE_KEY` before ambiguous parsing. Preserve accepted Unicode text and custom keys without silent transliteration or field rename; invalid control characters/type violations are explicitly rejected.
- Interoperable JSON integer values are limited to `[-(2^53-1), 2^53-1]`; larger IDs and exact precision values use strings or an explicitly typed representation. Check every numeric token before lossy decoding: bare NaN/Infinity tokens are 400, whereas valid literals `1e309`/`-1e309`, unsafe exponent/fraction-encoded integers and out-of-contract numeric values are 422 `UNSAFE_NUMBER`. Engine IDs already travel as strings. Test exact thresholds and adjacent values; post-conversion rounding cannot prove original safety.
- Exact decimal values requiring guaranteed precision use an explicit decimal/string representation; ordinary numeric fields follow their declared schema. Avoid rounding money-like custom data in the browser and calling it the original submitted value.
- Template definitions are immutable revisions. A rename/type/delete affects a new template revision; existing record revisions retain their original values/schema reference. A stale conditional update returns 412; a missing required `If-Match` returns 428 `PRECONDITION_REQUIRED`.
- Validate effective interval ordering/timezone. Preserve conflicting sourced/editor-authored records and their provenance rather than silently replacing one with another. Publication/withdrawal and visibility govern derived map/route/search/export projections.
- Template-free records remain first-class. Construction, condition, local name and unrelated custom fields must all work without construction-specific required columns.

Boundary-test bytes, fields, nesting, vertices, parts, holes, candidate counts, pages, waypoint count and input arrays at `limit-1`, `limit`, `limit+1`. Use configured limits recorded with evidence; 10 MB means 10,000,000 bytes when that decimal limit is selected, while 64 KiB means 65,536 bytes. Do not confuse compressed size with uncompressed parse budget or split UTF-8 characters incorrectly at a limit.

## HTTP, geometry and concurrency oracles

| Trigger | Expected outcome |
|---|---|
| Malformed JSON, duplicate key, type or format | 400 with typed safe issues; no expensive query or mutation |
| Request bytes/uncompressed body over limit | 413 `PAYLOAD_TOO_LARGE` |
| Parsed geometry/candidate/computation or explicitly requested inline-output over budget | 422 `TOO_COMPLEX`, explicit remedy; no summary/simplified/links-only silent fallback |
| Invalid topology | 422 `INVALID_GEOMETRY`; repair only through explicit accepted preview |
| Unknown code vs known code without geometry vs incomplete data | Distinct typed states; incomplete does not become complete empty |
| Cursor from incompatible release | 409 `RELEASE_MISMATCH`; no mixed geometry/adjacency page |
| Missing conditional-write precondition / stale revision | 428 / 412 respectively |
| Same actor + idempotency key + same canonical body after lost response | Same committed effect/revision, reauthorised response, no duplicate audit/outbox effect |
| Same actor + key + different body | 409 `IDEMPOTENCY_CONFLICT`; no second mutation |
| Same key used by different actors/operations | Independent correctly scoped identities; no response/data leakage |
| Quota / dependency unavailable | 429 / 503; never false success or fabricated empty data |

Crash-point tests interrupt before transaction commit, after commit but before response, before outbox claim, after claim but before effect, and after effect but before acknowledgement. Also replay duplicate/reordered events and race edit/delete, publish/withdraw, revoke/retry and competing active-manifest switches. Invariants: one acknowledged write, no lost authorised revision, no resurrected withdrawn content, current ACL before response, and active manifest compare-and-swap or equivalent serialisation.

Mutation commit revalidates grants/authorisation epoch under the same serialisation protocol as revocation. Test both valid orderings: write commits before revoke, or revoke linearises before pending write and the write fails. Define the sensitive-response authorisation linearisation point and check current grants there; never treat a pinned graph/control revision as permission to return revoked private records. Already delivered bytes cannot be recalled, and offline clients cannot be promised immediate clearing. Stored private attributes use separate private records under baseline record-level visibility, not an implicit field-ACL system.

For login, test the actual OIDC/BFF callback transaction: session-bound state/nonce as applicable, PKCE verifier, one-time code consumption, account/session mix-up and redirect allowlist. A valid JWT test does not prove that the login transaction is bound correctly. Failed callbacks issue no application session and never log credentials/codes/verifiers.

For recovery, deliberately restore before a security revoke/withdrawal in the lost-write window. The fresh recovery fence must remain active until current authority/security history is reconciled; if history is unknown, invalidate recovered credentials and require affected-resource reapproval. Do not expect a rolled-back grant table or its rolled-back outbox to remember a later revoke. RTO includes this safety gate. Prove public immutable map continuity separately from protected/mutable-content reopening.

Neighbour `include_geometry=true&format=geojson` returns real inline canonical features for the requested bounded page. Links may supplement, not replace, that response. Clarify target-versus-neighbour counts, page ordering, empty results, release date, corner option and shared length. Cancellation and complexity errors do not alter the canonical adjacency table or its cache.

## Hosting protocol and browser oracles

FX-ASSET should prove exact z/x/y orientation using known distinct quadrant IDs. Test invalid negative/out-of-range/overflow/decimal/malformed tile coordinates and zoom boundaries. MBTiles internal TMS row conversion must not mirror the served XYZ map. Verify TileJSON bounds/zoom/layers/attribution against style and actual decoded tiles.

For immutable archives test first/last byte, interior/suffix range, unsatisfiable range/416, stale `If-Range`, `If-None-Match`/304 body, HEAD semantics, truncation/checksum mismatch and object replacement at an immutable URL. PMTiles byte ranges must not be transparently recompressed. For MVT test actual encoding bytes, negotiated `Content-Encoding`, `Vary`, representation-appropriate ETag and no double gzip.

Exercise public anonymous second-origin requests and protected-cookie/scoped-machine requests separately. Wildcard public CORS does not authorise private credentials. Test proxy external host/protocol/base-path, redirects, missing glyph/sprite/font, font fallback/scripts, missing `source-layer`, dense/empty tiles, tile cancellation, style swaps, token expiry, WebGL context loss, device pixel ratio and resize/orientation.

Run a browser matrix with keyboard/touch, colour-independent relation labels, high contrast/large text, reduced motion, location denied/timeout/out-of-coverage, geolocation accuracy and safe URL sharing. No default background tracking or private payload/token in links. A headless pass is not a real-device GPU/performance certificate.

## Coverage dimensions and combinatorial approach

| Dimension | Required partitions |
|---|---|
| Actor and visibility | Anonymous/viewer/editor A/editor B/publisher/machine/revoked/expired × public/private/granted/revoked/draft/published/withdrawn |
| Geometry | Valid/invalid/empty/boundary/hole/multipart/gap/corner/overlap/tiny edge/outside/too complex |
| Version | Current/stale/mixed/unknown/candidate/rolled-back × graph/postal/adjacency/style/search/template/control |
| Request timing | Before/at/after validity; duplicate/lost response/out-of-order/cancel; in-flight update or revocation |
| Cache/dependency | Warm/cold/miss/negative/evicted/unavailable/stampede × healthy/slow/down/recovering source dependency |
| Client | Independent integration/main UI; supported browser/device; DPI/network/locale/permissions/failure states |
| Source | Synthetic/admitted/missing/unlicensed/stale/changed/malformed/partial/void/insufficient precision |
| Load | Normal/rated/burst/hotspot/saturation/soak; tiny/typical/max/over-limit payload |

Exhaust the security-critical actor×operation×visibility matrix and boundary/validity transitions. Use pairwise covering arrays for broader non-critical combinations, then add targeted higher-order cases for known risks such as revoked private content + stale cache + retry, graph rebuild + control expiry + in-flight route, or publication failure + client old assets + rollback. Property tests and fuzzing supplement these examples; save every failing seed as a permanent regression.

Useful metamorphic properties include symmetric postal relationships, no self/duplicate neighbour pairs, stable classification under ring rotation/reversal, consistent cached/uncached summaries, unchanged descriptive metadata meaning after render/export, same-revision retry idempotency, and release rollback preserving user state. Do not assume route reversal yields an identical path on a directed network or simplified display geometry preserves exact topology.

## Final acceptance and honest limits

Before core launch, the final dependency closure must include every mandatory core work package, including final version lock, CI/secret checks, developer validation commands and area E2E/abuse checks. Scenario mappings must cover all identified R/U/work packages; a mapping alone is not a passing execution result. Future country/imagery scenarios stay marked as future activation rather than falsely blocking or passing core launch.

External source terms, actual Indian data quality, engine-specific controls, source completeness, rated hardware, security review and restore outcomes remain facts to prove during implementation. Every material remaining assumption is kept in the decision/gate register. New source or production failures extend the regression corpus; this final planning audit does not freeze reality permanently.
