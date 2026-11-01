# Local physical backup and recovery

Run a fresh owned drill with:

```sh
python3 scripts/recovery/probe.py --output evidence/P15/backup-runs/UNIQUE-RUN
```

Choose an unused output basename. The runner uses the pinned local ARM64
PostgreSQL/PostGIS image, current migrations and actual Maps area, metadata,
saved-path, revision, grant, audit and outbox stores. Fixed fixture principals
support these native domain calls; they do not establish Java authentication or
an editor browser journey. Existing services, volumes and datasets are preserved.

The runner takes a real `pg_basebackup` tar backup with SHA-256 manifest checks,
archives the required WAL and seals both with `maps-backup-object`. It restores
three independently recorded checkpoints into isolated databases and compares
every spatial/routing table hash with the original pre-backup/write observations.
It also reads the saved path and metadata through the actual domain stores and
checks that a revoked grant remains denied.

The backup object format uses Go's standard AES-256-GCM implementation with random
nonces. Each bounded frame authenticates the random object header, object role,
frame position and final marker. This refuses substitution, tampering, reordering,
truncation and appended bytes. The reader requires the expected sealed-object
SHA-256 as well. Objects are limited to 256 MiB and frames to 1 MiB. This is a
bounded local operator tool, not a general backup service or a production key
management system. A successful authenticated open publishes its new output only
after complete validation; a failed open removes its private partial output.

The 32-byte key file must be a private regular file. The drill creates fixture
keys in its private runtime, simulates recovery to another private file, removes
the initial key, and proves that missing/wrong keys fail before restore. Keys and
credentials never enter evidence. Successful private runtime cleanup destroys
the fixture recovery key; retained encrypted test objects are evidence of the
executed restore, not a durable recoverable production backup. Real key custody,
off-host retention, rotation and incident recovery remain deployment obligations.

## Restore and fallback procedure

1. Keep protected product serving closed. Validate the exact object manifest,
   expected digests and recovered private key before opening any backup object.
2. Open the base, PostgreSQL backup manifest and required WAL into a new owned
   private staging directory. Never overwrite an existing restore directory.
3. Extract the base and run `pg_verifybackup`. Tar verification uses
   `--no-parse-wal`; the actual PostgreSQL recovery separately proves WAL replay.
4. Configure the explicit named recovery target with `hot_standby=off`. Mount
   only the selected archived WAL read-only. Accept no database connections before
   PostgreSQL reaches its target. The drill's internal network has no host port.
5. Verify `pg_is_in_recovery()=false`, the exact configured target, every original
   table hash and the saved-path/metadata/grant domain assertions. Record actual
   acknowledgement and incident timestamps, data loss and recovery duration.
6. A corrupt object must leave no published plaintext restore output. A missing
   required WAL segment must fail recovery before the configured target and must
   never become healthy. Preserve both failures and the native error evidence.
7. Restore the previously verified older point from intact saved objects. State
   exactly which acknowledged writes are absent and remeasure its data-loss and
   recovery windows. A fallback is never labelled zero-loss or complete recovery.

The RPO comparison uses the existing adopted, unrated engineering 15-minute
bound. Incident-to-latest-recovered acknowledgement is measured separately from
the latest-acknowledged versus recovered-acknowledged lag. Each acknowledgement's
request start and observed response times remain recorded. Restore timing includes
staging, extraction, backup verification, database startup, WAL replay and actual
data/domain checks. The broader incident window includes decryption and earlier
failed attempts. These are local data-recovery measurements, not full environment
RTO or production durability guarantees.

Reopening protected serving requires the independent recovery epoch and current
security/identity reconciliation described in
[the architecture contract](../implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md).
The drill mounts no protected product service and does not grant that authority.
Whole-environment restore, lost security updates, real Java identity/keys, graph
compatibility, failover, deployment and operator acceptance retain their original
separate procedures.

## Reuse, evidence and cleanup

`--reuse-prerequisites PRIOR-REPORT.json` reuses only successful crypto-unit and
compiled-binary stages after exact current source, toolchain, artifact and binary
checks. The database, roles, private key, acknowledged writes, actual backup,
encrypted object, restore and fault cases always execute fresh. No completed
unrelated browser or release matrix is rerun by this drill.

Every command records its stage, run correlation, elapsed time and safe failure
class. Raw fixtures contain no private real-world data; credentials are redacted
from retained output. Encrypted objects, original/checkpoint hashes, source
snapshots, native recovery logs and first failures remain under the new evidence
directory. On completion, failure and normal cancellation, cleanup removes only
containers/networks/volumes bearing the exact owned run label. Successful scratch
is removed after input-closure verification; failed scratch remains for diagnosis.

PostgreSQL references: [continuous archiving and PITR](https://www.postgresql.org/docs/18/continuous-archiving.html),
[pg_basebackup](https://www.postgresql.org/docs/18/app-pgbasebackup.html), and
[pg_verifybackup](https://www.postgresql.org/docs/18/app-pgverifybackup.html).
