# Foundation request telemetry

Run `make telemetry-test` for isolated native HTTP/privacy acceptance. It copies
the pinned Go module and first-party sources to an owned workspace, runs race
tests and starts three loopback service processes. Commands, binary/input/output
hashes, first failures, logs, response observations and metrics are retained in
`evidence/P03/telemetry/`. An independently owned synthetic Docker volume verifies
preservation; it is removed only after its ownership label is checked.

Each request starts a fresh random correlation/trace ID. `X-Request-ID` in the
response and typed error envelope matches the structured request record and its
child handler span. Client request IDs, traceparent and baggage cannot choose
correlation. Cross-service propagation is deliberately not implemented until a
trusted internal transport exists; the current edge does not proxy domain work.
Database/engine spans and a remote collector remain later integration work.

## Dependency failure diagnostics

The public release pool records safe `release_transport` failures for admission,
context/projection, unsupported representation, range input and backend refusal.
Context readiness adds finite graph/tile/search probe, final admission and active
publication stages; callbacks and registry errors remain private. Each record
contains a code-owned stage/cause, elapsed time and the response
`X-Request-ID`; standalone hosts generate a fresh ID and never trust caller IDs.
Paths, release hashes, origins, headers, payloads and raw adapter/registry errors
are excluded. The existing pool HTTP regression verifies correlation and privacy
canaries alongside native public transport. Responses retain their existing error
bodies and do not add retries.

Road metadata export/import/binding correction use the same safe sink for
operation, immutable record read/integrity and explicit review stages. Template
admission keeps its owning current-authority/definition diagnostics. Correlation,
elapsed time and allowlisted causes remain available without content, SQL,
resource identities or arbitrary driver text. No response detail or retry is added.

The routing-template foundation uses the same safe diagnostic sink for operation,
current-authority lookup, definition read, insert, head and integrity stages.
Database failures retain only allowlisted SQLSTATE/classification and context
state; definition names, fields, values, actor/resource IDs and SQL stay absent.
Snapshot/enrichment joins distinguish an absent row from dependency failure and
keep generic response contracts. The existing telemetry privacy/fault test covers
all six new finite stages and HTTP request correlation. Native output stays with
the owning run. This adds no retry or template HTTP/product mount.


The user required actionable system logs on 24 October 2026. New or changed
failure boundaries must record the operation/stage, server-generated request ID
or owning run ID, elapsed time and a safe error classification. Diagnose from
observed events; keep possible contributors and unknown causes explicit. Retain
the first failed run and link selective retries. Do not log credentials, raw SQL,
connection strings, private geometry/metadata, arbitrary exception text or stack
values. Keep existing time/resource bounds and response contracts.

Area validation now emits an additional JSON `dependency_failed` record for
unavailable configuration/context, transaction acquisition/settings, coverage
queries, topology, measurement, encoding, round-trip verification and repair.
`stage`, `error_kind`, allowlisted `sqlstate`, `context_state` and
`duration_seconds` distinguish statement timeouts, lock failures, exhausted
connections, cancellation and other dependency errors. A native call writes JSON
to stderr retained by its owning run; an HTTP call uses the existing telemetry
sink and shares the generated request/trace IDs. SQLSTATE 57014 is classified as
`statement_timeout` only for PostgreSQL's exact statement-timeout message;
otherwise it remains `query_canceled`. Raw database messages/details are omitted.
Responses remain generic and metrics gain no per-request labels.

Authority page reads emit safe `authority_page` dependency diagnostics for parent
acquisition/authorization/guard, candidate query/scan, current grant recheck,
projection and commit. The road metadata list holds its parent and child authority
in one transaction; no nested pool checkout is needed. Logs share HTTP request
correlation, and native stderr is retained with its owning fixture run. Canceled
contexts preserve their safe classification; resource IDs, cursors, SQL and private
values remain absent. These events add no response detail or automatic retry.

Permission/control fixture runners write live `progress.jsonl` stage records to
stderr and their evidence directory. Records include run ID, command stage,
start/completion, duration, exit status and retained stdout/stderr paths. Provider
discovery separately records its unchanged 75-second budget, attempts, last safe
HTTP/error category and elapsed time. Its response bytes are hashed, never logged.
Provider logs and exact command outputs remain in the original run directory.

Two JSON records per completed request go to stderr: a request/server span and
its child handler span. They contain only time, level, fixed message/event names,
allowlisted service/operation/method/code, status, duration and generated IDs.
No URLs, query strings, headers, bodies, addresses, coordinates, user/resource
IDs, metadata keys/values, raw errors or panic values/stacks are captured. A panic
before headers returns a correlated generic 500. A panic after a partial response
closes that response without logging its value or appending another envelope.
Unknown methods/operations/services/failure codes collapse into fixed categories.

Internal `GET /metrics` exports request counts and elapsed-seconds sums. Its only
labels are service, operation, method, status class and safe code, all finite
enums. IDs never enter labels; counters retain no per-request data or span queue.
The exporter rejects queries and unsupported methods. It shares the internal
service listener; both generated and example public proxies explicitly reject
this path with 404.
Keep internal service ports private. This endpoint is operational telemetry,
outside the public product OpenAPI. Metrics reset when the process restarts.

Compose caps each container's JSON logs at two 5 MB files. Direct local process
stderr has the operator's terminal/file retention policy; this implementation
adds no persistent collector or sensitive diagnostic mode. Keep retained
engineering evidence separate from production logs. Request IDs belong in
bounded-access logs, never metrics. Existing domain handlers run synchronously;
code-owned `Observe` must run before handler work and not from detached goroutines.

Acceptance uses synthetic privacy canaries, actual local HTTP and pinned native
tools. It establishes the current foundation boundary only. Future identity,
database/engine clients, exporters and proxy access paths need their own privacy
and propagation regressions. It establishes no source admission, India coverage,
physical-device performance or production readiness.

Opt-in public workspace transport emits safe `public_release` diagnostics with
`context_transport`, `context_response`, `service_transport`, `response` or `pin`
stage, allowlisted cause, measured `elapsed_ms` and bounded `request_id` (null when
unavailable). It never logs request URLs/queries, POST bodies, search text, route
geometry, cookies or raw network exception strings. Explicit caller cancellation
is classified separately and does not automatically replace the release.
