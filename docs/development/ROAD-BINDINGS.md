# Road identity and graph bindings — P10-W02

`internal/roads` is an unmounted Go domain adapter. `make roads-test` runs the
bounded race/native/restart inventory; `python3 scripts/implementation/regress_roads.py`
runs affected database, CI, permission, control, metadata, area, lifecycle and
packaging checks. Reports retain commands, pinned images, binaries, exact inputs,
snapshots and artifacts under `evidence/P10/road-*`. Failed attempts are retained.

Create a durable road asset explicitly, then select graph catalog edges for its
sections. Unrelated roads may share a label. Only catalog edges assigned to the
same road UUID can form its grouping. A section keeps its UUID and road group
through immutable revisions. Geometry intersection, OSM way ID, road name,
confidence and proximity never establish a physical segment identity.

The trusted configured `Catalog` pins graph release, profile release, source hash,
directed decimal-string uint64 edge IDs and explicit physical segment keys,
canonical node IDs, canonical bounded polyline geometry (legacy endpoints retained), carriageway, level and optional
OSM evidence. Reverse edges can share a segment only with identical geometry,
nodes, road, carriageway, level and OSM evidence. Continuity uses exact canonical
nodes/endpoints; nearby or grade-separated coordinates do not join a path.
Catalog bytes and their SHA-256 must already exist in the routing-owned immutable
operator catalog. A service cannot insert or change that catalog.

The bounded [native bridge](NATIVE-ROAD-BRIDGE.md) connects explicit trusted
opposite-edge groups and curved native shapes/fractions to this catalogue.
General enumeration and missing-opposite/closed-loop forms remain open. Its tiny
self-authored graph establishes no actual-source admission or India coverage.
The rendered selector uses this exact retained catalogue through the unmounted
road HTTP adapter; browser requests do not trigger fresh native computation.

All fractions are **integer canonical-edge millionths**, from 0 through 1,000,000.
Forward traversal has `from_ppm < to_ppm`; reverse has `from_ppm > to_ppm`.
Section and interval scopes preserve ordered spans. Point scope has one span with
equal fractions and zero matching radius. Whole-road scope explicitly selects
every physical segment assigned to that road in this bounded catalog, with full
fractions; it is a collection and need not form a single continuous path.
Direction is `selected` or `both`. Both directions still require the same exact
physical segment/carriageway/level. A divided adjacent carriageway never inherits
another carriageway's partial-section binding.

Positive-length interval intersection excludes mere endpoint touches. Point
membership uses canonical `[lo,hi)`, including the terminal fraction 1,000,000.
Occurrence output uses path traversal orientation, retains its sequence and
section sequence, and preserves repeated traversals. `Match` computes only
binding occurrences; it does not fetch, publish or expose metadata. W05 owns
permission-filtered enrichment and record deduplication. Saved-route annotation
identity/revision persistence belongs to W04; W02 only requires a labelled pinned
path input. It does not carry annotations to another path revision.

Explicit `selected_edges` with matching start/end anchors can be `matched`.
Anchors use WGS84 coordinates with a documented 2-metre spherical endpoint check.
This check does not enlarge the matching scope. `noisy_trace` always records
`review_required`, even at confidence 1000/1000. An anchor mismatch also requires
review. There is no API to approve a noisy guess in this slice. Such candidates
are persisted privately but `Match` refuses them. Rebinding jobs/reviewer UI and
reviewed graph split/merge/realignment workflows belong to W06.

Every selection pins graph/profile/catalog identities. An old binding cannot be
used against a new context. Explicit revisions may retain a new graph's
review-required candidate; historic bytes and the durable road/section identity
remain unchanged. In-flight operations may keep using their explicitly pinned
old context. This is not coordinated active-release switching.

Migration 0016 introduces routing-owned actor/resource/grant/audit/retry/outbox
tables using the existing permission rules, plus assets, sections, immutable
revisions and graph catalogs. `access.NewRouting` chooses static routing SQL
qualification. Existing `access.Store{DB: ...}` callers retain spatial behavior;
domain effect transactions are never rewritten. Routing receives no spatial
private-table access and cannot provision or approve actors. A later identity
adapter must supply verified principals and operator-provisioned domain authority.

Writes use current actor/resource/road authority in one transaction, deterministic
actor/operation/key command IDs, durable hashed receipts, revision preconditions,
audit and outbox. Reads recheck both section and road access. Retries return a
receipt after current actor/resource authorization; they do not replay domain
payloads. A subsequent fetch rechecks related road grants. Failed delivery retains
acknowledged records. Heads must remain coherent private drafts; publication is
blocked. Historical rows have no service UPDATE/DELETE privilege.

Adopted inclusive limits: 1024 catalog edges, 128 selection/path spans, 65,536
serialized selection bytes, 128 ASCII identifier bytes, uint64 decimal-string
edge/OSM IDs and confidence 0–1000. Road labels permit 256 UTF-8 bytes. Existing
authority timeouts and caller cancellation bound transactions. These are tiny
engineering limits, not rated production capacity. The road HTTP adapter is mounted only by isolated fixtures. Default product
binaries expose no road mutation route. Source/India coverage, authenticated
product integration, physical devices and production acceptance remain open.
