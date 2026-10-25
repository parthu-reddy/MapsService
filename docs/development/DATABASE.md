# Forward migrations, service roles and synthetic fixtures

P03-W04 provides a Go operator command in `cmd/maps-db`. It is independent of
application startup: starting an API never acquires operator credentials, runs
DDL, seeds data, or marks a domain release ready. The current migration creates
only explicitly named `engineering_fixtures` tables. Product tables, source
admission, identity/grants and API persistence follow their owning work packages.

## Routing-template forward migration — 24 October 2026

The current catalogue contains 26 migrations. Migration 0026 adds routing-owned
private template heads/immutable definitions and exact definition foreign keys on
road metadata revisions. It changes no existing canonical document or earlier SQL
file. Routing alone receives SELECT/INSERT and narrow head-update privileges;
spatial, Martin and PUBLIC receive no new access. Template heads cannot become
public or alias a metadata record, and referenced definitions cannot be deleted.
The application adapter still controls typed admission and current grants; this
migration enables no product HTTP template mount or production data admission.

## Reusable integration check

```sh
python3 scripts/implementation/probe_database.py
```

This builds the pinned Go client/command, creates a uniquely named, labelled,
resource-capped PostGIS fixture with no published ports, and authenticates four
independent login identities. It retains commands, stdout/stderr, source/binary/
image hashes and every failed attempt in `evidence/P03/database-runs/`. Inputs
are checked for changes during the run. Only this run's owned resources are
removed, after label verification. Existing database volumes and previews are
preserved. The current local default uses native ARM64 Go and PostgreSQL 18 /
PostGIS 3.6. Earlier reports explicitly retain their emulated AMD64 database
configuration. See [native image restoration and verification](NATIVE-POSTGIS.md);
this establishes neither national capacity nor native AMD64 application proof.

The six integration cases cover operator bootstrap, two overlapping real CLI
migrations under a controlled lock barrier, repeat invocation, deterministic
fixture contents, transactional failure/drift recovery, actual service credential
permission denial, cancellation and reserved-role/schema collisions. The full
local CI also compiles integration-tagged tests without executing dependency
tests, runs ordinary race tests, checks module integrity and API contracts, and
builds the browser. Run `python3 scripts/dev/ci.py` for those regressions.

## Operator command contract

Build with the recorded Go toolchain (no dependency changes are needed):

```sh
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go build -trimpath -buildvcs=false -o .tools/maps-db ./cmd/maps-db
.tools/maps-db --dsn-file /absolute/private/operator-dsn bootstrap
.tools/maps-db --dsn-file /absolute/private/migrator-dsn migrate
.tools/maps-db --dsn-file /absolute/private/migrator-dsn --synthetic fixtures
```

These are operator steps for a dedicated development database, not commands to
run against existing previews or a production database. DSN files contain an
explicit PostgreSQL URL with username, host and database; keep them outside
tracked documents in a private directory. Contents are read with an 8 KiB bound
and never included in command arguments or output. Verified TLS is required by
default, including fallback connections. `--local-insecure` explicitly permits
plaintext in the isolated local fixture network. The command has a 45-second
total deadline, 3-second connect timeout, 5-second lock wait and 20-second SQL
statement budget, and handles SIGINT/SIGTERM cancellation. Failure output is a
generic JSON error without raw SQL, credentials or driver diagnostics.

`bootstrap` requires the database operator. It creates four NOLOGIN capability
roles (`maps_migrator`, `maps_spatial`, `maps_routing`, `maps_martin`), rejects
unsafe pre-existing reserved roles or unexpected schema owners, prepares
schemas and PostGIS, removes PUBLIC database/create privileges, and disables
implicit PUBLIC access to future migrator functions. It does not provision
passwords. Deployment-specific LOGIN identities must be provisioned privately
and granted exactly one capability role; the integration harness proves that
model with independent authenticated credentials. No application process gets
the operator or migrator identity. This bootstrap is for a dedicated installation,
not a general repair/reconciliation tool for an arbitrary existing database.

`maps_migrator` owns `maps_migrations`, `spatial`, `routing` and `tiles_public`.
Only it can apply DDL/history or seed fixtures. `maps_spatial` has row CRUD on
the spatial engineering table; `maps_routing` has row CRUD on its routing table.
Neither can read/write the other domain or publish to the public schema.
`maps_martin` can SELECT only the explicitly granted public engineering table;
it cannot read either private table or write any of these tables. Serving roles
cannot create tables, use the migration ledger, create temporary objects, assume
the migrator role or grant themselves membership. Future tables have no implicit
service grants, and future functions have no PUBLIC EXECUTE. Every future
migration must include its narrowly reviewed explicit grants. Application-level
identity/resource authorization remains separate.

## Transaction and recovery rules

Bootstrap, migrations and fixtures share a transaction advisory lock. An empty
database creates its version ledger under that lock, then records each embedded
SQL filename/version/SHA-256 in the same transaction as its DDL. Versions must
be contiguous and existing history an exact prefix of the current build.
Unknown future versions or edited applied SQL reject. Every pending migration
in one invocation commits atomically; failures/cancellation roll back DDL,
history and data changes and release the lock. There is no destructive down or
automatic reset. Use compatible expand/migrate/contract changes; SQL files must
remain transactional and must not contain transaction-control statements or
nontransactional DDL. The CLI accepts only embedded reviewed migrations, never
an arbitrary SQL path.

For a failed pending migration, retain the failed run and prior state, correct
the not-yet-applied migration, rebuild and retry. Never rewrite an applied file
or edit the ledger to bypass a mismatch: restore the matching build or create
a compatible forward migration. The native failure test injects DDL, a write,
then division by zero; it verifies the prior schema, ledger and acknowledged
fixture survive and the unchanged valid build can resume.

Fixtures require `--synthetic`. Three fixed IDs outside the actual India sample
contain an integer-coordinate area, path and public area labelled `synthetic`.
Their canonical projection SHA-256 is
`d7202be034f5d3246f338d7d2d943e74e4c02d494b7a7067e12751abd6a7c7b7`.
Repeat seeds preserve those values and unrelated acknowledged rows. Conflicting
reserved fixture contents cause an atomic error; they are never overwritten.
Resolve such conflicts in an isolated development fixture instead of deleting
acknowledged user state. No seed creates source admission, a production account,
publication permission, release activation or a usable routing graph.

The implementation follows PostgreSQL 18's [transaction advisory lock
semantics](https://www.postgresql.org/docs/18/explicit-locking.html#ADVISORY-LOCKS),
[object privileges](https://www.postgresql.org/docs/18/ddl-priv.html) and
[default privilege rules](https://www.postgresql.org/docs/18/sql-alterdefaultprivileges.html).
W06 owns the remaining complete development lifecycle commands and persistence
acceptance. This command and dependency integration suite do not close OG04.
