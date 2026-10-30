# Database upgrade and application rollback rehearsal

`make database-upgrade-test` runs P13-W05 in a uniquely labelled, capped,
portless disposable PostGIS database. It never targets existing previews or
production databases. Inputs, fixture SQL, test executable/image hashes, raw
commands and first failures stay under `evidence/P13/upgrade-native/`.

The SQL in `internal/platform/database/upgrade_fixture/` is embedded only in
integration tests. It is not an installed migration. Migrations 0001–0024 and
all application startup behavior remain unchanged. The rehearsal appends fixture
versions to the actual transactional migration runner in its disposable database.
Two independent child processes implement explicit old/new SQL consumer
contracts. They are test consumers, not historical product binaries or HTTP APIs.

The rehearsal checks additive expansion, atomic DDL refusal under a held read
lock, old/new writes with current owner/revision checks, preservation of unknown
JSON fields, a two-row checkpointed backfill, process kill before commit,
concurrent editing, retry/replay, and contract refusal while a legacy consumer
holds a session lock. A completed backfill and absence of old consumers permit
contract. A minimum-app floor then rejects an old consumer before it handles
content. The unchanged actual embedded migrator rejects the future fixture
ledger instead of removing schema or changing its history.

The fixture DDL/backfill lock budget is 250 ms; statement work is bounded to one
second for each backfill batch. Tests allow two seconds for observing refusal
and 1.5 seconds for an independent editor operation. These are engineering test
budgets, not rated deployment latency or capacity targets. The fixture consumer
has a 30-second lifetime and the test inventory has a 95-second deadline. Its
session lock releases when the process/connection dies; there is no guessed TTL
that could admit contract while a consumer still runs.

A second native inventory uses the actual release, area, metadata and saved-route
stores with current fixed-principal authorization. It activates two synthetic
sets, acknowledges new private content and grant/revoke events after the second
activation, then reverts the complete release pointer. Independent sorted JSON
hashes of every spatial/routing base table must remain exact. Reads, revoked
access, immutable selected path and idempotent receipt replay are rechecked.
A real database stop/start and fresh process verify the contracted rehearsal
content, history and compatibility floor survive restart.

For a real deployment, pin the actual old and new application binaries and their
supported schema/API/data-format ranges, rehearse against an owned retained
copy, and record the overlap and rollback window. Expand first, use bounded
idempotent batches, verify all required rows and current ACL/history invariants,
and drain every old consumer before a reviewed contract step. Keep compatible
old release artifacts throughout the adopted recovery window. Application/data
rollback switches compatible binaries and release pointers; it does not restore
an old user-state snapshot. A version unable to interpret current content must
stay blocked. Restore a compatible build or apply a reviewed forward fix, with
no guessed field deletion, history edit, destructive down migration or reset.

Production startup schema negotiation, distributed consumer inventories/draining,
actual prior/current product binaries, full API/browser compatibility matrix,
large backfills and operator recovery/retention remain separate open acceptance.
Fixed identities, synthetic sets and route observations do not prove product
login, native source/catalog admission, India coverage, devices or production
readiness. This validation change introduces no new user journey.


## Application startup schema check — 30 October 2026

The configured database-backed `maps-release` host now checks its exact embedded
forward migration catalogue before reading publication or opening native
providers. Migration0031 exposes only version/name/SHA-256 through a SELECT-only
view to maps_spatial; that role still cannot read/write the private ledger or
lock its rows. Missing, pending, unknown, renamed or checksum-different history
refuses startup with safe `schema_compatibility` / `schema_unsupported` logging.
The check is read-only and adds no migration on startup.

Operators can check the actual compiled artifact with:

```sh
maps-db --dsn-file /absolute/private/service-dsn schema-check
```

Use the intended deployment service identity and verified TLS. The existing
`--local-insecure` switch is only for isolated local fixtures. This conservative
build permits exactly its embedded catalogue. It does not infer additive
compatibility, negotiate a rolling-version window or audit unknown DDL outside
the migration ledger. Drain services before incompatible schema migration;
previously built unguarded artifacts are not made safe retroactively.

If a downgrade fails, retain acknowledged user data, grants, history, active
publication and the newer migration ledger. Restore the compatible application
whose embedded catalogue matches the database, verify its `schema-check`, then
rehearse its full provider readiness before serving. Alternatively ship a
reviewed forward fix with its own migration/application closure. Do not truncate
new fields, edit the ledger, run guessed down migrations or restore an old
user-state database merely to make an older binary start.

`python3 scripts/dbupgrade/probe.py --schema-downgrade --retain-candidate` uses the existing capped
owned database harness. Its derived candidate changes the real release-pointer
column and its SQL, writes real domain content, then proves compiled baseline
refusal, compatible candidate publication reads, unchanged content and actual
DB/process restart. Candidate sources are retained as inert snapshots. Missing
native descriptors deliberately remain unavailable in that isolated gate test;
configured native serving recovery is a separate required smoke.

For the complete native recovery check, pass that successful report to
`python3 scripts/releasecomposition/probe.py --startup --project chromium-desktop --schema-candidate-report REPORT`.
This verifies exact production/candidate inputs, reuses the two compiled
applications and the sealed tiny native fixture, then proves compatible serving
and process restart. After its owned consumer exits,
`python3 scripts/dbupgrade/retire.py --report REPORT` removes the two retained
applications with a separate receipt. Without `--retain-candidate`, the upgrade
runner cleans verified successful executables and copied candidate source itself;
failed outputs and inert evidence snapshots remain.

## Active area-schema backfill recovery — 30 October 2026

`python3 scripts/dbupgrade/probe.py --active-backfill` reuses the capped owned
upgrade harness with 65,536 area heads/revisions plus actual store-created drafts.
An integration-only additive revision representation/index and trigger keep old
area-store writes coherent. A 256-row UUID cursor and values commit together;
250ms lock and1s statement limits bound each batch. The rehearsal kills a real
worker before commit, resumes in a fresh process, checks every value against the
independent authority revision, replays without effects and verifies actual
area-store editing, revoked ACLs and immutable original revisions. It also
aborts expansion under a held read lock and checks normal store reads remain
usable, then repeats value/checkpoint and full domain checks after DB restart.

These fixture SQL/worker sources are embedded only with the integration build;
no installed migration or normal application behavior changes. This measures a
bounded local scale workload. Supported old/new application overlap, distributed
consumer draining and deployed workload/capacity remain separate procedures.

## Compiled compatibility windows and live SQL consumers — 30 October 2026

`internal/platform/database/schema_window.json` is embedded at build time. The
repository default remains exact installed-schema support. An explicitly reviewed
old build can pin contiguous future additive migration version/name/SHA values;
minimum and consumer levels are bounded, and unknown/changed history still
refuses. This is not a runtime JSON override or an inference that SQL is additive.
Review all actual readers/writers and the exact source/migration artifact before
adopting a wider window.

The configured Go host installs `database.ProtectPool` before creating its SQL
pool. Each actual SQL connection takes a shared session advisory lock for its
compiled consumer level before checking the window or running a previous
connection hook. A killed connection loses both its transaction and lock; a
replacement must recheck. A separate heartbeat or elapsed TTL cannot authorize
contract while an actual serving connection remains. Failed connection setup
closes its session. A normal application shutdown drains requests and closes its
connections; idle live connections conservatively continue blocking contract.

Reviewed contract rules embedded with the migrator bind migration version to a
minimum compatible consumer level. Inside the existing serialized migration
transaction, exclusive advisory try-locks fence every lower level before contract
SQL runs. A connecting incompatible app either holds its shared lock first and
blocks contract, or loses to the exclusive fence and refuses before its hook or
domain SQL. After contract commits, its unsupported catalogue check refuses.
Contract SQL must independently gate complete backfill and preserve immutable
user/history data. Failed locks/preconditions abort the whole migration; no down
migration, automatic consumer termination or guessed TTL is used.

Connection fencing covers cooperating guarded SQL connections and reviewed
contract migrations. It does not retrofit unguarded binaries, cover arbitrary
operator DDL outside the migrator or register services not yet integrated with
this pool boundary. Private product mounting still waits for Java integration;
the current public host uses the spatial role. Any future additional domain role
must receive a reviewed SELECT-only schema-identity grant before using this
check; this change widens no database grants.

Reusable actual application/client rehearsal:

```sh
python3 scripts/dbupgrade/probe.py --rolling-applications \
  --prior-client-source evidence/P13/rolling-applications/20261030T031737.016596Z/before/sources/apps/web/src/map/release.ts.snapshot
```

The owned fixture derives three compiled applications with explicit schema
31/32/33 windows and changed actual area-store SQL. It expands while the old app
serves, tests old/new reads/writes during checkpoint backfill, verifies exact
live-consumer and incomplete-backfill contract refusals, rolls application/data
back before contract with all acknowledged user-table hashes, drains/kills exact
incompatible processes, contracts, then restarts the compatible application and
refuses unsupported builds. Actual prior/current TypeScript clients use unchanged
native HTTP bytes through an instrumented bridge; synthetic dimensional payloads
isolate field/unit/error semantics. Fixed Go principals and native private-domain
HTTP are not Java authentication or a rendered private user journey.

The rollback window ends at a contract that removes fields required by an older
build. Before that step, retain both compatible applications and release sets,
acknowledged user content/grants/history and the tested operator rollback path.
Afterward restore a supported build or reviewed forward fix. Preserve the newer
user-state database; do not restore an old user snapshot or truncate new fields.
Production/deployed topology, representative workload and operator adoption stay
separate from these local native application compatibility procedures.

The same fixture now varies public contract versions as well as application
builds: the baseline admits contract1, and the confined expanded/contracted builds
admit1/2 at the compiled `MaxPublicContract` boundary. Current product admission
and client defaults remain1. The current typed ReleaseClient can explicitly
select reviewed contract2; it validates exact versioned context/service URLs and
response contract headers. Unsupported prior-API2 and unknown API3 return426
with CLIENT_UPGRADE_REQUIRED; the current client classifies this as reload
required before pinning. Five supported actual client/API cells and three
unsupported variants are recorded. Synthetic dimensional responses isolate this
contract mapping; it is not admission of contract2 for general native geography,
assets or deployment. The agent-prepared local matrix is
`docs/development/remaining-168/application-version-matrix.local-native.json`.
