# Bounded inactive ingestion jobs

`maps-jobs` wraps the existing Go acquired GeoJSON staging adapter. It has no
public endpoint, admission/promotion operation or serving-table write grant.
Plain OSM, postal-domain and engine build job adapters remain separate future
integrations; this command does not run national builds or import actual India.

Use an operator-private, writable, initially empty workspace on a local durable
filesystem supporting advisory file locks, atomic rename and file/directory
fsync. Keep originals read-only outside it. One owner identity initializes it:

```sh
maps-jobs init --workspace /private/operator/jobs --owner operator
maps-jobs run --workspace /private/operator/jobs --owner operator \
  --release 00000000-0000-4000-8000-000000000401 \
  --root /private/operator/acquired --manifest manifests/source.json \
  --dsn-file /private/operator/ingest-dsn
maps-jobs status --workspace /private/operator/jobs --owner operator \
  --release 00000000-0000-4000-8000-000000000401
```

DSNs are read from private files and require verified database TLS. Only isolated
fixtures use `--local-insecure`. No credential belongs in commands or reports.
The owner name is workspace ownership metadata, not product authentication/RBAC.

The acquired manifest/source hashes, candidate UUID, adapter version, format and
compression pin identity. Changed bytes/config under the same candidate reject.
`--steps 1` pauses after one new durable checkpoint. Resume the same command to
continue acquisition → parsed → staged. Each attempt rechecks original bytes;
accepted parser output is hash-checked and reused, without replaying its parse.
Immutable numbered events preserve interruptions/failures and attempts. A killed
worker is recorded interrupted at next resume. Reconciliation of the exact
PostGIS features handles a database commit whose checkpoint/response was lost.

Per workspace: 32 candidate histories and two concurrent worker slots. Per job:
eight attempts, 64 events, 8 MiB default scratch (131,072 bytes minimum, 16 MiB
maximum), at most 20 seconds overall and five seconds parsing by default
(`--parse-timeout`, at most 20 seconds). Existing parser limits still apply: 1 MiB
acquired, 2 MiB expanded, 1,000 features and 10,000 vertices. Scratch accounting
includes retained history, a 64 KiB failure reserve and atomic-write overlap;
acknowledged logical bytes written and peak logical scratch are recorded.
Observed partial writes are included; writes lost before a process-killed
checkpoint and filesystem allocation overhead are not recoverable counters. Deploy workers with an outer
memory/CPU/PID/scratch-volume cap; the reusable fixture uses 256 MiB/one CPU/64
PIDs. These are tiny engineering limits, not national capacity estimates.

SIGTERM/interrupt cancels the worker and SQL; the overall deadline also cancels.
Cancellation is cooperative during bounded JSON parsing, and PostgreSQL work
uses pgx cancellation plus connection close. Failure releases file/database
locks and reserved space. Failed attempts never trigger automatic retries.

```sh
maps-jobs cleanup --workspace /private/operator/jobs --owner operator \
  --release 00000000-0000-4000-8000-000000000401
```

Cleanup requires failed/cancelled status, the exact owner and an exclusive job
lock. It deletes only `parsed.json`, `write.tmp`, and `reserve.bin`. It retains
events and identity; a cleaned candidate cannot resume. Paused/running/succeeded
jobs reject cleanup. Unknown entries/symlinks reject before any deletion. It
performs no recursive deletion or SQL deletion. Original, prior, active and
unrelated objects belong outside these private candidate directories. Exhausted
history/candidate quotas require a separately reviewed operator archival policy;
this command never removes histories to make room.

Reusable native tests: `make ingestion-jobs-test`. These are integration probes,
not rendered browser journeys. Existing browser evidence is unchanged.
