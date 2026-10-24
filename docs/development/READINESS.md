# Foundation readiness and dependency recovery

Run `python3 scripts/implementation/probe_readiness.py` for the reusable native
dependency integration. It creates a uniquely owned, bounded PostGIS/Valkey
fixture, uses an unprivileged database login for authenticated `SELECT 1`, and
checks cache `AUTH`/`PING`. It stops/restores each dependency, checks actual HTTP
liveness/readiness responses, rejects bad credentials, cancels the poller and
verifies a persisted sentinel. Only that run's fixture resources are removed.
Logs, exact commands, binary/image/input hashes and every phase observation
remain under `evidence/P03/readiness-recovery/<UTC run>/`. Failed attempts remain.

This is infrastructure/HTTP adapter integration. Its injectable readiness gate
does not establish a ready domain release or identity stack, and is not a
rendered user journey. The real postal handler still returns typed 503 even
when the test adapter reports its infrastructure ready. Full P03-T008 remains
open. W03's stated infrastructure acceptance is locally verified; W04 is next
and W06 still follows W04/W05. No application UI changed in this work.

The exact tracker puts identity implementation P05-W01 after W03 and actual
data staging P04-W01 after W04, which itself follows W03. Requiring a ready
identity/data product to accept foundation infrastructure would create a
dependency cycle. The earlier progress note introduced that extra gate; this
continuation corrects it without changing the tracker dependency graph or
claiming the later scenarios passed. OG04 remains unfinished with no lessons
file until its applicable whole-unit acceptance is complete.

## Application behaviour

`server.Run` starts one process-owned readiness monitor. Requests read its
snapshot; they do not initiate dependency queries. One round has a one-second
total budget and runs at most once per second after the previous round finishes.
Positive results expire after three seconds. Startup, failed/expired rounds and
cancellation fail closed. There are no retries within a round, overlapping
rounds or user-controlled ready switches. The next scheduled round attempts
recovery. This is a bounded readiness poller, not a domain request retry policy.

`/healthz` reports process liveness. `/readyz` returns `NOT_READY`/503 unless all
required process-owned checks have a fresh successful result. An injected usable
checker returns `{ "service": "spatial", "status": "ready" }`/200 according to
OpenAPI; the actual runtime retains the unimplemented domain-release check.
Edge also retains an unavailable identity check. HTTP success from dependencies,
a file claiming a release, or an environment flag cannot activate a domain.
Capability flags, geographic data and graph responses remain unavailable.

Service probes accept only the configured service's exact JSON ready response.
Liveness, wrong service, duplicate/unknown fields, redirects, HTML, oversized
bodies, untrusted TLS and timeouts cannot satisfy the check. Environment HTTP
proxies are disabled for these internal probes. Public errors contain no
connection strings, credentials, dependency addresses or raw driver errors.

## Private configuration for later domain integration

The defaults are unconfigured/fail closed. Do not give application services the
bootstrap database credential. W04 owns service database grants and secret
provisioning; this work's fixture role is local integration setup only.

| Variable | Purpose |
|---|---|
| `MAPS_DATABASE_DSN_FILE` | Ignored/private mounted file containing a complete PostgreSQL DSN; spatial/routing only |
| `MAPS_CACHE_ADDRESS` / `MAPS_CACHE_USER` | Configured cache host:port and optional ACL username; routing only |
| `MAPS_CACHE_PASSWORD_FILE` | Ignored/private mounted cache password file; routing only |
| `MAPS_SPATIAL_READINESS_URL` / `MAPS_ROUTING_READINESS_URL` | Exact internal ready endpoint; edge only |
| `MAPS_LOCAL_INSECURE_DEPENDENCIES=true` | Explicit development-only allowance for the isolated plaintext network; not a readiness override |

Database connections use the checksum-pinned `github.com/jackc/pgx/v5 v5.11.0`
pool, bounded to two connections with authenticated queries. Pool construction
alone is not a successful connection; see the [pgx pool documentation](https://pkg.go.dev/github.com/jackc/pgx/v5@v5.11.0/pgxpool).
The secure default requires certificate and hostname verification, including
all configured database fallbacks. Cache code supports verified TLS internally,
but this scaffold exposes only the explicit local plaintext cache configuration;
production cache TLS configuration remains to be supplied by its owner.

Application builds use project-local Go caches, read-only modules and `go.sum`.
Local CI additionally runs `go mod verify`. Identity/OIDC verification, actual
usable graph/data admission, domain request load shedding, production trust
material and production recovery remain separate implementation/acceptance work.
