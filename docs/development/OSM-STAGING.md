# Regional inactive PostGIS staging

`maps-osm-stage` consumes completed preparation and projection bundles read-only.
The original small `maps-osm-prepare` tables and limits remain separate.

```sh
maps-osm-stage --prepared /inputs/UUID --projection /projections/UUID \
  --release UUID --budget /policy/osm-staging-budget.json \
  --dsn-file /private/ingest-dsn
```

Run forward migrations with the migration role first. The worker uses an ingest
login, verified TLS by default, no serving privileges and no source admission.
`--local-insecure` is for an owned local engineering database. Keep credentials
in private files. The preparation/source/policy/config and projection hashes are
checked before database mutation and before completion. The dedicated database
connection holds a release-specific session lock, released on process death.

Each transaction inserts at most 1,000 features / 4 MiB of input and commits its
row count, byte offset and exact prefix hash atomically. Individual lines are
bounded at 2 MiB. Resume with the identical command; committed raw rows and the
source prefix are rehashed before accepted work is skipped. A lost commit reply
is reconciled from the database checkpoint. A completed retry verifies integrity
without replacing rows or completion state. `--chunks-per-run N` pauses after N
new durable chunks. Partial rows remain absent from `ingest.osm_regional_completed`.
All candidate rows remain inactive and `production_admitted=false`.

The explicit policy caps rows, input bytes, accounted row/index storage and each
invocation's duration. Storage charges actual PostgreSQL row sizes plus 2,048
bytes per row for index/page overhead; this is an engineering accounting bound,
not a hard filesystem reservation or a national capacity estimate. A quota or SQL
failure rolls back the current chunk. Earlier chunks remain resumable. Database
statement/lock deadlines and context cancellation preserve the checkpoint. Disk
errors refuse without activating a release. No automatic source repair or retry.

`make osm-staging-test` reuses hash-verified immutable regional and actual
Bengaluru projection fixtures. It runs native SQL assertions, real process kill
and database restart, independent geometry/payload checks, quotas, cancellation,
concurrent ownership and role restrictions under a 256 MiB/one-CPU client cap.
Native engine jobs, national source admission/builds, publication, India coverage,
operator/device/production and whole-unit acceptance remain separate work.
