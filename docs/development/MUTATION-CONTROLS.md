# Mutation audit, retries and request controls

`make controls-test` runs bounded actual Keycloak/HTTPS BFF/PostGIS integration
with isolated owned SQL documents. It is not a rendered feature journey.
Ordinary race tests include compressed/expanded L−1/L/L+1, exact CORS policies,
pre-parser rejection, bounded limiter state and a real short-window reset.

Forward migration 0007 leaves prior migrations and events intact. Every new
permission audit insertion atomically inserts one outbox row under the same
event UUID. Its fixed fields are resource ID, pseudonymous actor hash,
operation, revision/epoch and timestamp; no bodies, private coordinates,
credentials, CSRF or idempotency keys are copied. These hashes are identifiers,
not a promise of anonymous personal data. The service cannot update/delete
audit or receipts, or change outbox event fields. Other service roles have no
access. Existing legacy Create/Apply/Grant/Revoke callers also gain the trigger;
they are not implicitly idempotent. New HTTP mutation adapters must use Mutate.

`access.Store.Mutate` accepts a trusted complete command and bounded original
domain bytes, with an actor-scoped 16–128 character idempotency key. It hashes
the command and body and serializes the actor/key under a transaction advisory
lock, then current resource/actor locks. Exactly one domain effect, audit,
outbox and immutable receipt commits; any failure rolls all four back. Retries
must pass current action authority before the existing receipt is returned.
Changed commands conflict, expired/inactive/unapproved actors fail closed,
and resource/grant revocation prevents result replay. Receipts hold only the
original event/resource/revision/epoch, never a cached domain response. Domain
fetches require their own current authorization; adapters must not attach cached
private output. Keys stay durable until a reviewed operator archival policy.

`Store.Dispatch` locks at most 100 pending rows per call with SKIP LOCKED. Its
process-owned sink must enforce a deadline and deduplicate the event UUID. A
failed sink keeps the row pending and records its attempt. A delivery followed
by commit/connection failure may redeliver that same UUID: delivery is at least
once. No real external sink is configured or contacted by these tests. Receipt
identity supports invalidation/reconciliation; richer consumer contracts belong
to their owning integrations.

`httpapi.Controls` runs before identity lookup, JSON or workers at configured
auth and shared resource boundaries, including provider discovery/retries.
Default wire and expanded maxima are independently inclusive 4,096 bytes for
current scaffold requests. Identity/gzip bodies are streamed with limit+1,
complete gzip integrity is checked, and excess returns 413 without truncation.
Malformed compression returns 400; unsupported encoding returns 415 (compressed request bodies are accepted again since the 3 December 2026 decision; handlers that read their own body use `httpapi.ReadBounded`, which limits wire and decompressed bytes alike). The common
JSON decoder uses the same bounds. Feature owners must explicitly adopt their
larger frozen geometry/metadata budgets when those endpoints are implemented;
the 10,000,000 area limit is not claimed by this tiny request adapter.

Credentialed CORS reflects only an exact operator-configured origin; the
constructor defaults to the public application origin. Additional exact HTTPS
read origins may be supplied by the owning host adapter. Cross-origin writes
are denied. Preflight permits only the requested allowed method and fixed
Content-Type/X-CSRF-Token/Idempotency-Key headers. Every cookie mutation must
also call BFF.AuthorizeMutation: exact application Origin plus the current
session-bound CSRF proof. The CSRF proof is reusable within its session; it is
not an idempotency key. Foreign-session, missing and logged-out proofs fail.

Default service API dispatch also admits the network budget before public
scaffold routes; health/metrics remain independent. Default single-process fixed windows admit 600 network requests/minute,
60 login/callback/logout requests/minute/network (session polling uses the
network budget), 240 requests/minute/verified actor and
60 expensive requests/minute/actor. Writes, exports, search and history count
as expensive. Buckets use the socket peer IP without its port, never forwarded
headers, browser role/keys or connection identity. Actor keys use verified
issuer+subject. Denials return 429 and Retry-After. The map holds at most 4,096
pseudonymous buckets, expires old windows, and fails closed when full. Tests
use an explicit 80 ms window and wait on actual time; this is not a production
capacity measurement. The real-provider protocol fault suite explicitly uses
a 600/minute identity fixture budget because it intentionally sends many invalid
flows; default budget exhaustion is tested independently. Machine-worker per-client durable quotas remain W03.

A proxy shares one network budget; trusted original-client IP integration and
multi-replica/shared quotas need deployment-owned policy before scaling. Current
public scaffold data endpoints retain their existing bounded parsers; public
tile/asset quota and cross-origin hosting integration belong to P06. W04 adds no
feature endpoint, publication, granted identity or active data release. Native
evidence supports the shared audit/control boundary; full scenario, browser
private-state recovery, source rights and production acceptance stay open.
