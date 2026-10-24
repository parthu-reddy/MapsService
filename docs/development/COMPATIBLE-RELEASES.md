# Compatible release sets

P13-W01 provides an unmounted Go domain in `internal/releases`, hosted by the
spatial capability. It has no API or browser journey. `make releases-test` runs
ordinary race tests and a capped, labelled, isolated PostGIS fixture with real
backend interruption, database stop/start and a new recovery process. Existing
sources, serving releases and user content are never imported or changed.

`platform.release_artifacts` is an operator-owned immutable registry. Each
canonical descriptor is addressed by SHA-256 and pins a separate payload hash.
The database constrains both actual byte hashes. Spatial can read the registry
but cannot admit, replace or delete artifacts. Payloads are bounded to 1 MiB;
this engineering store is not national graph/archive storage. The native fixture
registers synthetic payload bytes and independently authored dependency descriptors.
These tests establish checksum and release-contract behavior, not actual engine,
tile/style decoder compatibility, source rights, India coverage or admission.
Source adapters and independently established QA must populate this boundary
before real publication; a caller's descriptor alone is never source admission.

A manifest requires all 21 components: coverage/postal/map/search sources,
coverage, postal, adjacency, tile schema and tiles, glyphs, sprite JSON and PNG,
style, profiles and graph, templates and metadata, bindings and controls, search
and POI. Each reference names an exact release and descriptor hash. Required
empty metadata/control snapshots must be explicit; changing graphs cannot silently
drop them. Mandatory dependency edges pin compatible versions, including:

- Adjacency → postal/coverage; postal → source/coverage.
- Tiles → source/schema/coverage; style → tiles/schema/glyphs/sprites.
- Graph → source/profiles/coverage; bindings → graph/profiles/metadata;
  controls → graph/profiles/bindings; metadata → templates.
- Search and POI → search source/coverage.

All four UTC source times remain distinct. A manifest explicitly records maximum
source skew in seconds and its review evidence hash; there is no implicit allowed
skew. The engineering ceiling is seven days, and zero means exact simultaneity.
Duplicate/unknown JSON fields, unknown/missing components, missing mandatory
edges and nonmatching identities reject. The manifest is bounded to 32 KiB and
eight token depths. No URLs, storage locators, credentials or private user rows
belong in this contract. See `contracts/schemas/release-set.schema.json`.

`Prepare` resolves every descriptor/payload and freezes the set without activating
it. `Review` requires a distinct current approved MFA publisher and explicit QA
proof. `Switch` rechecks the complete set and compares the current active revision.
One transaction changes the whole pointer and appends a durable receipt, event
and outbox row. A rollback target must have been previously active and remain
admitted and resolvable. Rejection atomically clears a matching active pointer;
re-admission requires a separate explicit publish. Only an operator can register
artifacts; operators must reject affected sets before withdrawing registry
admission and must obtain fresh review before re-admission.

Every command rechecks current actor authority, even an exact receipt replay.
Keys are actor-scoped, hash the operation/body/preconditions, and reject conflicting
reuse. Locks and statement/request deadlines bound work. Candidate quotas are
128 per author and 1,024 globally; events cap at 8,192. There is no automatic
history cleanup to evade quotas. Shared artifact locks retain checked bytes and
admission through commit. `Current` returns a complete immutable request context;
W03 owns actual cross-service pools, client release pinning, cache keys and headers.

The trusted host explicitly constructs `Engineering: true` for synthetic-only
fixtures. Default mode refuses synthetic artifacts, and mixed modes reject.
Neither mode waives real source/operator/production gates. Default services do
not mount this store. No user table, saved path, template revision or authority
ledger is rolled back by release switching. Outbox delivery, build orchestration,
real component adapters, W03 pools/client pinning, W04 rebinding jobs, W05 rolling
schema/application upgrades and W06 recovery/retention drills remain separate.
