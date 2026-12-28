# Foundation request telemetry

The opt-in recovery fence logs fixed scope/stage, generated run correlation,
elapsed milliseconds and safe closed/review/capacity/superseded/write classes.
Its review callbacks never log exception text. Saved-area discovery/export and
road-section direct failure/reopen diagnostics use the same bounded fields and
omit query text, labels, documents, geometry, keys, references and ETags.

Run `make telemetry-test` for isolated native HTTP/privacy acceptance. It copies
the pinned Go module and first-party sources to an owned workspace, runs race
tests and starts three loopback service processes. Commands, binary/input/output
hashes, first failures, logs, response observations and metrics are retained in
`evidence/P03/telemetry/`. An independently owned synthetic Docker volume verifies
preservation; it is removed only after its ownership label is checked.

Each request starts a fresh random correlation/trace ID. `X-Request-ID` in the
response and typed error envelope matches the structured request record and its
child handler span. Client request IDs, traceparent and baggage cannot choose
correlation. The Maps Java adapter propagates that opaque ID over its directly authenticated
mTLS authority hop. Java retains one valid 32-lowercase-hex ID only after peer
authorisation; malformed/repeated IDs refuse. Browser IDs remain untrusted.
Domain work stays in process rather than forwarding a claimed human header.
Database/engine spans and a remote collector remain later integration work.

Ordinary routing worker contention records the fixed `ROUTING_BUSY` completion
class in request logs, spans, and bounded metric labels. The class carries no
request input or engine details.

## Dependency failure diagnostics

The configured public host emits `public_startup` operation records with a
generated run correlation, finite configuration/database/publication/descriptor/
graph/tile/search/warm/activation/web/listener stages, elapsed seconds and safe
configuration/dependency/context/listener failure categories. Raw configuration,
DSNs, keys, URLs, SQL, descriptors and native error strings are excluded. The
existing public pool still owns correlated runtime admission/readiness/transport
failures. A refused startup exposes no serving listener or partial release.

Native graph-upgrade binding failures record `graph_upgrade_native`, finite
source/target binding, release-pin and native-proof stages, a generated request ID,
elapsed time and safe mismatch/unavailable/cancellation classifications. Exact
raw native/registry errors, graph/catalogue/subject identities and geometry remain
absent. The queue runner records run-correlated build/native/restart/retirement
stages with separate attempt directories. The native binding fault test checks
private canaries and the structured diagnostic contract.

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

An area command whose body never fully arrived is logged as operation `area_mutation`, stage `request_body_read`,
never as `area_revision_write` or `area_publication_write`. This covers saved create, archive, restore and repair,
replacement, and publish/withdraw. A dropped connection gives `context_canceled` with 499. A stream cut while the
client is still connected is the client's 400 `MALFORMED_REQUEST`, with no dependency diagnostic. Routes that decode
through `httpapi.DecodeObject`/`BoundBody` answer body-read errors themselves and emit no dependency diagnostic.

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
Each client startup stage logs `operation=startup`, `stage`, a generated
`run_id`, `elapsed_ms` and `error_kind` (null on success). `stage=startup` is the
startup document, with its `request_id`; a refusal adds a finite `step`
(`transport`, `decode`, `document`, `context_identity`, `route_capabilities`,
`search_options`, `attribution`, `assets` or `features`) and `error_kind`
`unavailable`, `invalid`, `request_cancelled` or a context error code. An absent
404 bootstrap on an unconfigured foundation is expected and stays quiet.
`style_verify`, `asset_verify` and `map_load` share the map's `run_id`:
`style_verify` once per checked style; `asset_verify` when the map has loaded,
with the number of other `files` checked; `map_load` once, on the load event or
with `graphics_unavailable`/`resources_unavailable`. `map_tiles` has the same
`run_id`: `tiles_missing` when tiles in view still fail after their retries, null
when none is missing any more; never an address or a count. A retried or refused file
logs its stage with `step` `asset_name`, `resource_transport`, `bounded_body` or
`integrity`, never its name or URL. The server side logs under
`operation=release_bootstrap` with the request ID and `duration_seconds`: one
`release_bootstrap_completed` record (`stage=complete`, status 200 or 304) per
served document, or `release_bootstrap_failed`/`release_bootstrap_degraded` with
a finite stage and `error_kind`.

The opt-in graph adapter emits `release_graph` failures with finite `context`,
`native_proof`, `native_identity`, `capabilities` or `projection` stages, safe
cause, elapsed seconds and correlation. The coordinator carries its trusted
response ID in a private context through readiness callbacks and service calls;
nested graph logs use that same ID. Constructor/direct probes generate an ID
when no request exists. Caller IDs, native errors, profile/resource identities,
URLs and geometry are never logged. Owning validation responses do not trigger
an extra native probe.


Actual-PBF preparation emits code-owned `osm_pbf_prepare` operation records for
acquisition/validation/database/bundle/staging/completion with a generated run ID,
elapsed seconds, allowlisted cause and finite issue code. The response shares
its run ID. No path, DSN, native error, source tag, geometry or arbitrary exception
text enters these diagnostic records. The OSM native runner reuses correlated
fixture-stage diagnostics, preserving each attempt and command duration.

Regional PBF workers emit `osm_pbf_stream` operation records for arguments,
acquisition, preparation, snapshot, decode, checkpoint, references and completion.
Generated run correlation, elapsed seconds, durable block count and finite
invalid-input/budget/conflict/cancellation/disk-full/dependency categories are safe.
No path, source identity, tags, geometry, DSN or arbitrary exception text is logged.
The native runner preserves the killed process, resumed run, fresh comparison and
actual ENOSPC attempt separately, including resource peaks and ownership checks.

Regional public-feature projection uses the existing `osm_pbf_stream` generated
run correlation and safe classification. Finite `projection_input`, coordinate/
feature-pass/checkpoint and completion stages include elapsed time and block
counts. Raw source paths, config values, geometry, tags and filesystem exceptions
are excluded. The command diagnostic test includes projection-input refusal;
native process/disk failures retain their first attempt logs separately.

Regional PostGIS staging emits `osm_regional_staging` records for finite arguments,
input/configuration, connection, ownership, initialization, checkpoint verification,
chunk/checkpoint and completion verification stages. A generated run ID matches
the command response; elapsed seconds, committed row counts and safe cancellation,
lock/query-timeout, disk-full, constraint/conflict or dependency classifications
exclude DSNs, source paths, raw driver text, SQL arguments, tags and geometry.
Actual killed-process and retry diagnostics remain distinct in the native receipt.

Bounded native engine jobs emit `native_engine_build` operation records with a
fresh run correlation, finite input/policy/engine-identity/checkpoint/configuration/
native-build/build-verification/completion stages, elapsed seconds, attempt number
and allowlisted refusal/cancellation/timeout/disk/dependency codes. Native tools'
stdout/stderr are suppressed except bounded generated configuration captured in
memory; paths, source tags/geometry, private arguments and arbitrary native errors
never enter worker logs. A generic native exit does not prove ENOSPC; the native
fixture separately retains filesystem free-byte observations. Failed attempts and
selective retries remain distinct. These logs activate no serving/publication.

Planetiler tile jobs reuse the same `native_engine_build` correlation, stage,
attempt, elapsed-time and safe error contracts. Engine-resource/source admission
refusals occur before output creation. Hash-pinned native output remains sealed
engineering state; full archive QA is recorded separately by the native harness.
A logical sparse-file quota refusal, physical ENOSPC and OOM remain separate
observations; no generic Java exit is classified from hidden native error text.

Durable search jobs reuse the native worker's generated run ID, attempt, elapsed
seconds and safe failure code. The pinned native recipe leaves only a finite
stage marker; Go maps it to search_postgres, search_import, search_index,
search_qa, search_snapshot or search_shutdown. Aggregate storage refusals count
private PostgreSQL scratch as well as output. Native stderr remains excluded
from application logs. Owned synthetic fixture runs retain native setup logs and
failed database archives separately, including failures before import starts.


### Public postal release adapter

`public_postal_failure` uses operation `release_postal`, stage `model` or `projection`, trusted coordinator request correlation, elapsed seconds and safe `model_unavailable`/`context_unavailable` causes. It logs no postal code, geometry, native/SQL text, source strings or credentials. Startup and context readiness retain their owning stage/correlation logs. Actual regional tooling records run/stage/command exit/timing, separate readiness attempts and explicit resource measurements in inactive owned evidence.


Selected postal preparation emits `postal_source_adapter` operation/stage/run ID,
elapsed seconds and fixed error classifications, with stdout reserved for the
derivative result. Postal import now emits equivalent `postal_import` diagnostics
for source root/validation, database configuration/connection and inactive staging.
The actual graph-to-catalogue bridge uses the existing graph diagnostic sink with
finite candidate binding/current review/catalogue resolution stages and safe
authority/admission/pin/stale/dependency causes. No original rows, geometry,
reasons, locators, SQL, credentials or arbitrary exception text enters these logs.


Public release context decoding now emits `context_decode` and identity checking
emits `context_identity` under `operation=public_release`. Records retain bounded
request correlation, elapsed milliseconds and finite code-owned causes. They
contain no raw body, source URL, geometry or exception text. The original thrown
error, callback policy, cancellation and first-pin semantics remain unchanged;
invalid contexts never establish a pin. The existing release model privacy test
covers malformed JSON, invalid UTF-8, overflow, contract/source skew and exact
allowed diagnostic fields.


Approved analysis policy failures reuse the correlated diagnostic sink.
`routing_control_compile` identifies acceptance/unsupported-policy failure;
`routing_analysis_match` and `routing_analysis_isochrone` identify computation or
proof failure, with safe dependency/context classification and elapsed time.
The correlated HTTP record retains its finite response code. No native text,
policy/resource identity, geometry, request options or source tags are logged.

## Public discovery and retention inventory continuation — 28 October 2026

Browser `public_search` failures report only operation, finite request/response/decode stage, code-owned cause, elapsed_ms and validated X-Request-ID correlation (or null). Cancellation/timeouts, service rejection and invalid response are distinct; no query, location, response bytes, URL or exception text is logged. Streams stop at10s/1MiB and cancel/unlock on failure.

Saved-reference acquisition uses the existing `release_retention_inventory` record with `stage=saved_references`; finite dependency/context/reference-limit causes retain run correlation/duration. RetireWith uses `release_retention` retirement_action diagnostics and existing bounded context/busy classification. No SQL arguments, private references, paths, metadata or raw driver text enters those failures.


The database-backed configured host has a `schema_compatibility` startup stage
and finite `schema_unsupported` refusal before publication/native setup. The
independent operator check emits `application_schema` / `compatibility`, generated
run ID, duration and the same safe classification. It does not emit ledger SQL,
DSNs, schema values or private content. Native compiled baseline/candidate
fixtures verify exact allowed log fields and no serving listener after refusal.
This class means the build cannot admit the observed schema; it does not claim
a lower-level connectivity cause when schema verification is unavailable.

Schema consumer connections emit `application_schema` records for compiled-window,
consumer-fence, catalogue and previous-hook refusals, with generated run identity,
elapsed seconds and finite safe causes. The operator records a contract-fence
refusal without driver text, SQL, role/DSN, migration bytes or user values.
Existing HTTP dependency boundaries retain response/request correlation for the
failed serving operation; schema setup has its own connection/run correlation.


30 October2026 public-error correction: after the final live admission check, an empty503from a direct adapter becomes the existing public RELEASE_UNAVAILABLE JSON envelope. Its release/contract/request headers and no-store policy remain; safe release_transport/projection/backend_unavailable telemetry contains no native text or payload. Direct adapter refusal and populated owning error envelopes remain unchanged. Existing transport regression covers correlation/privacy. Current original18checkpoint retains the complete failure and verification limits.

The optional read-only source-freshness projection emits `source_freshness`
operation, finite durable-checkpoint stage, generated request correlation,
elapsed seconds and `source_unavailable`. Job reasons, workspace paths, DSNs,
source geometry and arbitrary exceptions are not logged or returned. Dashboard
and capabilities label source age independently from acquisition/activation and
failed update attempts. The owned regression verifies private-error canaries
and exact request/log correlation; source admission remains separate.


## Bounded asset verification failures — 1 November 2026

A refused map asset logs the `style_verify` or `asset_verify` startup line described
above (`step` and `error_kind` only; no URL, resource name, response text, token or
exception). A cancelled request logs nothing. `tests/map/assets.test.mjs` checks
correlation, the field allowlist and the absence of URL/body canaries.

Release component admission now emits safe `release_admission` operation records
with generated run ID, finite manifest/component-query/native-retirement/
compatibility stages, elapsed time and code-owned input/gate/integrity/context/
dependency causes. SQL/arguments/descriptors/payloads are excluded. Ordinary
public graph admission records correlated capacity refusals while preserving
one active worker, the current bounded queue, cancellation and current-close fences.

## Correlated public-load diagnosis — 2 November 2026

The public release coordinator carries its trusted response `X-Request-ID` through
initial acquisition, backend calls and the final live database check. Release
read observations keep their separate generated operation `run_id` and also carry
this request ID; direct native calls leave request ID empty. Only32lowercase
hexadecimal characters cross the private read-context setter. Incoming request
headers never set this context. This is in-process correlation; distributed trace
propagation and a remote collector are not implemented by this change.

`public_release_observation` uses operation `release_acquire` or
`release_response`, fixed stage names, numeric phase seconds, total seconds,
context state and a finite cause. Acquisition distinguishes preflight queue,
initial fresh snapshot, eligibility, lease queue and selected check. Response
work distinguishes lease lock, validation, backend, final admission, projection
and response write. Failed acquisitions are recorded; successful operations
below100ms remain quiet. At most one fixed-size detail record is created per
such operation, with no asynchronous queue or per-request metric labels. The
existing specific failure record keeps its safe refusal cause. Existing container
log rotation applies. Diagnostic thresholds do not waive acceptance latency limits.

The owned Node24.16.0 load generator retains UTC window start plus monotonic
scheduling and header/body/verification durations. Bounded aggregates record
event-loop delay p95/p99/max, active/idle/utilization, CPU user/system deltas, and
evidence-writer rows/total/max/failure counts. Progress snapshots occur every30s;
the first failure is captured before pending work is cancelled. Its record keeps
only operation/stage/run/request correlation, sequence, kind, finite cause, lag,
pending count and numeric diagnostics. Arbitrary response-ID text is excluded.
No URLs, payloads, coordinates, SQL, tokens or raw exception text enter these new
diagnostics. Full owned fixture raw response rows remain retained separately.

A20ms post-window drain lets the event-loop histogram observe a final stall
before disposal. It is excluded from workload duration and request latency; the
required window itself uses the monotonic clock because a timer can wake early.
Monitoring is disabled in `finally`. Writer failure aborts further offers, drains
bounded pending work and returns a failed evidence result. The CLI emits a safe
classified failure if execution/output cannot finish; it cannot report clean capacity.

Investigate retained runs in this order:

1. Read `first_failure` before interpreting the cancellation cascade. A late
   generator offer and an incorrect/failed HTTP response are different observations.
2. Join its trusted request ID with `public_release_observation`,
   `release_read_observation` and existing graph/transport failures. Unsent work
   has no server ID. UTC window start plus monotonic offsets align samples;
   do not assume host clocks identical.
3. Compare phase durations with owned database waits and cgroup samples. A
   transaction-begin duration includes connection acquisition; it alone cannot
   establish slow SQL execution or locking.
4. Compare event-loop delay/utilization, CPU delta and writer timing. Event-loop
   utilization is not CPU use. A delay alone cannot identify GC, host load,
   Docker scheduling, storage or a database as its cause. Keep unknowns explicit.
5. Preserve the failed run, exact inputs and selective retry separately. All
   original rate/deadline/correctness/latency/isolation assertions still apply.

Coverage extends `internal/releases/read_observation_test.go` and
`tests/performance/mixed-public-load.test.mjs`. Distinct delayed initial/backend/
final HTTP phases and finite causes use existing helpers in
`internal/releasepool/observation_test.go`. API reference:
[pinned Node24.16.0 performance hooks](https://nodejs.org/download/release/v24.16.0/docs/api/perf_hooks.html).


The My areas browser adapter emits safe JSON at its refresh failure boundary:
`operation=private_projection`, `projection=private_areas`, `stage=refresh`,
random `run_id`, measured `elapsed_ms` and finite `error_kind=access_unavailable`.
It emits no actor/resource name, geometry, raw response or exception text.
Normal retired-effect cancellation is consumed after its request is aborted;
it cannot publish an old projection or clear the replacement account's work.


Saved-area browser persistence emits bounded JSON at changed read/mutation and
reopening failures: `operation=saved_area`, finite `action` where applicable,
`stage=read|mutation|session_refresh|resource_read`, random `run_id`, measured
`elapsed_ms`, and `error_kind=cancelled|access_denied|operation_unavailable|access_unavailable`.
No raw error/response text, resource/account identifiers, draft JSON, geometry,
idempotency key or ETag is logged. An uncertain command may remain hidden in tab
memory only for same-account recovery; that is not ordinary diagnostic output.


Metadata editor failure boundaries emit finite `private_projection` JSON with
`projection=metadata_editor`, read/mutation/reopen stage, bounded code-owned
action (history revision numbers are collapsed to `revision`), random `run_id`,
measured `elapsed_ms` and finite safe `error_kind`. Raw exception/response text,
private fields, identifiers, reason strings and idempotency material are excluded.


Saved-route edit/reopen failures emit `operation=saved_route`, finite
`stage=mutation|reopen`, random `run_id`, measured `elapsed_ms` and
`error_kind=cancelled|access_denied|save_unavailable|access_unavailable`.
Route creation retains its existing `route_save` context. Logs never include
route/name/annotation content, path geometry, resource/account IDs, keys, ETags,
raw error bodies or arbitrary exceptions. Numeric denial status comes from a
safe typed transport error; display messages remain bounded declared text.

## Maps Java current-identity diagnostics

The adapter/client/resolver/reconciler emit finite `maps_identity` events with
operation, stage, cause, generated request/run correlation and elapsed milliseconds.
They use the owning request sink where present and bounded JSON stderr otherwise.
No credential, actor/session/relay ID, cookie, CSRF, raw body/error or address is
logged; correlation never becomes a metric label. Pending-row quarantine logs a
finite cause and marks the row without claiming upstream revocation. Receipt CAS
failures remain observable. Direct Java requests preserve IDs only after exact
peer authorisation; an unrelated certificate cannot choose log correlation.

Operation `renew` records a fresh decision taken through `access.Current` when a
request's decision expired during its work: a client-paced upload, a lock wait or
a slow write (a Java decision lives at most one second). Every copy of the
principal shares the renewed decision. Renewals have no count cap: each waits until
250 ms (`renewalSpacing`) after the previous Java check, and the request's deadline
bounds the total.
Its stage is the `currentRelay` step reached (`relay_load`, `current_authority`,
`relay_recheck`). Cause `inactive` means the relay, subject or session no longer
matched, so the request is 401. Cause `dependency_unavailable` means Java could
not answer, so the request is 503 and nothing is committed.

Operation `upload` records one event per request body: how its upload phase ended,
with `elapsed_ms` measured from the first body read. A body is bounded by progress,
not by a fixed total: 2 s with no bytes, or an average below 128 KiB/s once those
2 s have passed, is too slow. ApiGateway applies the same rule first.

| stage | cause | response |
| --- | --- | --- |
| `body` | `completed` | the domain answers; processing gets `javaOperationLimit` (3 s) from now |
| `body` | `too_slow` | 408 `UPLOAD_TIMEOUT`, sent by the edge; a later domain write is dropped |
| `body` | `aborted` | the client or a hop ended the body early; the domain answers |
| `admission` | `overloaded` | 429: all 32 per-edge upload slots are in use (`maxUploads`) |
| `identity_rejoin` | `overloaded` | 429: no identity slot came free within 500 ms of the body's end |

During the upload, a request holds an upload slot instead of an identity slot. A
`domain/request` summary of 408 or 429 without a matching `upload` event did not
come from these limits. A gateway 408 or 504 never reaches the edge, and a gateway
504 `UPSTREAM_TIMEOUT` means the route's `maps.processing-timeout` ran out after the
body ended (see CP-060). A gateway 502 `UPSTREAM_UNAVAILABLE` means the edge was lost before the
response was committed: it refused on every resolved address, reset, or closed early. The gateway logs
`maps upstream unavailable` with `operation=maps_upstream`, the route, the Maps operation, the cause class and
`elapsed_ms`. Find the edge side in that replica's logs, if it lived long enough to write any. Domain handlers that read a body time their own work with
`httpapi.ProcessingBudget`, which starts at the end of the body, so a domain 504 such as
`AREA_TIMEOUT` is processing time, never upload time. An `upload body/aborted` event
followed by `request_body_read deadline_exceeded` is the signature of a fixed timeout
that still counts the upload.

## Public tile load shedding — 18 December 2026

The public tile service admits at most 32 Martin reads at once, and up to 32 more may wait for 200 ms each. Any other
tile is answered at once with 503 `TILE_BUSY`, `Retry-After: 1` and `no-store`. The body echoes the request ID only when
it is the gateway's generated UUID. One refusal per tile would flood the log, so the service writes one `public tile
load shed` record for each 10 s window that refused anything. The record carries:
- `operation=public_tile`, `stage=admission`, `error_kind=tile_busy`;
- `refused_queue_full` and `refused_queue_deadline`;
- `in_flight_peak`, `in_flight_limit`, `active_limit`, `queued_wait_peak_ms` and `window_ms`;
- `first_refused_request_id`, which correlates with the gateway's request.

A client that leaves while queued is not counted. No tile address, client address or header value is logged.
Guards: `internal/publicmaps/admission_test.go`; planted defects in `internal/publicmaps/admission_mutations.json`.

## Public tile read failures — 28 December 2026

A tile the public tile service cannot read from Martin is answered 503 with `no-store`. The service writes at most one
`public tile read failed` record for each 10 s: the first failure after a quiet interval at once, later ones summed and
written by the next tile read after the interval. The record carries:
- `operation=public_tile`, `stage=read`, `error_kind=tile_unavailable`;
- one count for each cause: `failed_martin_unreachable`, `failed_martin_status`, `failed_unexpected_encoding`,
  `failed_too_large`, `failed_read_failed`, `failed_not_gzip`, `failed_empty_answer` (a 200 with no bytes; Martin answers
  204 for an empty tile) and `failed_deadline`;
- `window_ms` (since the first failure it counts), `slowest_elapsed_ms` and `first_failed_request_id`.

A client that leaves is not counted. No tile address, URL or error text is logged. Guards:
`internal/publicmaps/tile_failures_test.go`; planted defects in `tests/foundation/mutations/tile_recovery.json`.

## Proxy load shedding — 18 December 2026

The front proxy (Caddy with `proxy/admission`) bounds each class of gateway request before the gateway sees it:

| Class | Paths | Active | Queued | Wait | Refusal code |
|---|---|---|---|---|---|
| tiles | `/terrain/`, `/public/<release>/`, `/assets/<release>/` | 96 | 96 | 100 ms | `PROXY_TILE_BUSY` |
| session | `/api/v1/maps-session/` | 16 | 16 | 100 ms | `PROXY_SESSION_BUSY` |
| api | every other `/api/` path | 48 | 48 | 100 ms | `PROXY_API_BUSY` |

Sign-in and session requests have their own slots since 21 December 2026, so a flood of routes or searches cannot refuse them.

Any other request is answered at once with 503, the class's code, `Retry-After: 1`, `no-store` and the error envelope.

- **Request ID:** the envelope's `request_id` is Caddy's own per-request UUID, the one its access log carries. A client's
  `X-Request-ID` is never echoed.
- **Summary record:** one `proxy load shed` record for each 10 s window that refused anything. It carries:
  - `operation=proxy_admission`, `stage=admission`, `class`, `error_kind=busy` and `code`;
  - `refused_queue_full` and `refused_queue_deadline`;
  - `in_flight_peak`, `active_limit`, `queued_limit`, `queued_wait_peak_ms` and `window_ms`;
  - `first_refused_request_id`.
- **Not counted or logged:** a client that leaves while queued is not counted. No path, client address or header value
  is logged.
- **Guards:**
  - `proxy/admission/admission_test.go`, with planted defects in `proxy/admission/admission_mutations.json`;
  - `tests/deploy/test_proxy_admission.py`, with planted defects in `tests/deploy/mutations/p14_t006_front_door.json` and
    `tests/deploy/mutations/p14_t006_session_class.json`;
  - `proxy/cmd/caddy/caddyfile_test.go`, which runs the deployed gateway block in Caddy and fills one class at a time.

## Tile hop times — 22 December 2026

Added for [MapTileLatency Phase 1](../implementation-plan/MapTileLatency/Phase1_Attribution/plan.md). Always on. The
proxy and the public tile service each write one `INFO` record for each 10 s window that answered a tile.

| Record | Written by | Fields |
|---|---|---|
| `proxy tile time` (`operation=proxy_tile_time`, `stage=admission`) | proxy, `tiles` class only | `count`, `p50_ms`, `p95_ms`, `max_ms`, `window_ms` |
| `public tile time` (`operation=public_tile`, `stage=timing`) | public tile service, national and live tiles | `count`, `p50_ms`, `p95_ms`, `max_ms`, `upstream_count`, `upstream_p50_ms`, `upstream_p95_ms`, `upstream_max_ms`, `window_ms` |

- **What is timed:** `p50_ms`, `p95_ms` and `max_ms` run from arrival, queue wait included, until the next handler
  returns (proxy) or the answer is written (public). `upstream_*` is the Martin request and body read alone, without
  decoding or the client write; it includes failed reads.
- **What is not:** refused requests (the shed summaries count them), a client that left while queued, and every class
  but `tiles`. In the public service also snapshot files, `OPTIONS` and the startup read. The proxy's `tiles` class
  includes `/terrain/`, `/assets/` and snapshot files, so its count is not strictly the public service's.
- **Values:** whole milliseconds, rounded up, from 1 ms buckets; nearest rank. A percentile beyond 2 s reports the maximum.
- **Windows:** a request belongs to the window in which it ended. A record is written by the first tile that arrives
  10 s or more after the window began, so `window_ms` is longer after a quiet spell and the last window before traffic
  stops is not written. A window that answered nothing writes nothing.
- **Time between the two:** the proxy's time minus the public service's is the time in the gateway and the links. It is a
  difference between two distributions, not a per-request value, and must be reported as such.
- **Privacy:** no path, tile address, client address, header value or request ID.
- **Format:** the proxy's record is Caddy's JSON log; the public service's is its default text log.
- **Cost:** two clock reads and two atomic updates per proxied tile; the public service reads the clock twice more
  around the Martin request.
- **Guards:** `proxy/admission/admission_test.go` and `internal/publicmaps/admission_test.go`, with planted defects in the
  two `admission_mutations.json` files.

## CPU pressure in the load sampler — 22 December 2026

The per-second sampler of the load controllers (`scripts/performance/oracle_load.py`, `SAMPLER`) also reads the `some`
total of `cpu.pressure`: the time in which something was ready to run and had no CPU.

- A `p <microseconds>` line holds the host's total (`/sys/fs/cgroup/cpu.pressure`), and `stall_usec=` on each container
  line holds that container's.
- A file that is missing or unreadable is written as `unavailable`, never as zero.
- The stage summary reports `stall_ms_per_s` (mean and maximum) for the host and for each role. It is null when there is
  no reading; a role with several containers, such as the generator, is read only when all of them answered.
- The Oracle VM's kernel provides these files (checked 22 December 2026).
- `scripts/performance/tile_hops.py RUN` collects the tile hop records of a run; `--waits` summarises both.

## Service process

`operation=service_run`, `stage=serve`, message `service stopped unexpectedly`: a service could not open its listener or
stopped without a signal. `error_kind` is `address_in_use`, `address_unavailable`, `permission_denied` or `serve_error`,
with `run_id` and `duration_seconds` since the start. The error text is never logged, because it holds addresses.
