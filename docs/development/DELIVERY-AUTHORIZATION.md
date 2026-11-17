# Shared representation authorization

`make delivery-test` runs the Go delivery handler over HTTPS with real isolated
BFF sessions and least-privilege PostGIS. Owning domain integrations supply
`delivery.Domain` projections. The current native fixture supplies tiny SQL
documents, revision rows and canonical polygons; it is not a P08 editor, national
dataset, rendered user journey or active release. Default binaries keep these
domain routes unmounted. `edge.HandlerWithResources` explicitly composes a
trusted adapter in the same process as the BFF; no unsigned cross-service user
headers or network identity delegation are accepted.

Supported shared routes: `GET /api/v1/resources`, `GET /api/v1/search/resources`,
`GET /api/v1/resources/{uuid}`, suffixes `/export`, `/history`,
`/tiles/{z}/{x}/{y}.mvt`, `POST .../{uuid}/export-jobs` (empty body),
`GET /api/v1/resource-jobs/{uuid}` and its `/download` suffix.
The only machine route is `POST /api/v1/machine/resource-jobs/{uuid}/execute`.
The owning integration must document its domain schema/OpenAPI before exposure.

Every projection is buffered under shared current actor/resource locks and
committed before emitting protected bytes. This is the response authorization
point. Revocation committed before that point denies; authorized snapshots may
finish after a later revoke. All new reads recheck current authority. There is
no shared response cache or conditional 304 bypass; all responses, including
errors and tiles, use `private, no-store`. Public documents/exports/tiles require
an explicit safe projection. Historical content requires owner or read grant
even when the current resource is public. Domain adapters are trusted bounded
transactional code and cannot emit responses or external effects.

Lists select visible rows before limit, then recheck grants under resource
locks. A grant change that wins a candidate lock fails the page without content;
a fresh request uses the new visibility rather than silently dropping later rows. Search sees only authorized summaries. There is no unfiltered count.
AES-GCM cursors expire after five minutes, bind exact actor, query, path and
limit, and disclose no row IDs. Process restart invalidates cursors. Limits are
1–50, query bytes 0–128, summaries at most 16 KiB and responses at most 1 MiB;
search scans at most 100 authorized batches and fails explicitly if exhausted.
UUID paths and z/x/y (z=0–22) are validated; unknown/repeated query parameters,
encoded path aliases, client role/owner fields and arbitrary catalogue/functions
have no authority. Public identifiers/origins/keys never become private grants.

Job enqueue requires a current BFF session, its CSRF proof and exact origin.
The queue stores server-captured actor/expiry, never browser role claims. The
worker rechecks that actor and current export grants at execution under the
resource lock. Poll/download additionally require the queue creator's current
session and export grant. Downloads recheck resource epoch; an old artifact
cannot survive a grant or content/publication epoch change. No public file link
or static artifact directory is created. Retries at the same epoch reuse the
committed result. General audit/outbox/idempotent mutation semantics belong to
W04; logout/recovery fencing and client clearing remain W05/P13 obligations.

Operators provision 32 random bytes encoded as 64 hex characters, store only
their SHA-256, and specify expiry, current client status and `jobs:execute`.
There is no credential provisioning HTTP route. Rotation creates another token
for the same client; client quota (1–600/minute) is shared across both tokens.
Credential and client rows stay locked through execution. Expired/revoked keys
fail on the next check. Machine credentials cannot read user resources, list,
history, job status or downloads, or mix with cookie authentication. Spatial
service credentials cannot provision tokens or change scopes, expiry, revocation
or client limits. Martin, ingestion, routing and PUBLIC have no table access.

Actual feature adapters, private overlays, global product OpenAPI, browser
clearing, production identity and restored-security reconciliation remain with
their owners. Source and publication gates remain open; this shared boundary
does not activate protected content, engine catalogues or any data release.


## Current Java-backed resource sharing

`POST /api/v1/resource-grants/{kind}/{uuid}` uses the current protected session,
exact Origin and CSRF, and one `Idempotency-Key`. The accepted kinds are `area`,
`saved_route` and `metadata`. An approved owner supplies `action` (`grant` or
`revoke`), a same-issuer user UUID in `subject`, and the current `revision`.
A grant replaces that subject's permissions with the supplied `read`, `edit`
or `export` set. A revoke takes no permissions. Permission changes increment
the security epoch and commit with the audit and idempotency receipt. The
response contains the resulting revision, epoch and event identifier.
Permissions on a dependent resource still require access to its parent when
the owning domain specifies it.

## Current Java-backed person exports — 6 November2026

The explicitly configured saved-area handler enables CurrentPersonJobs. The
historical machine path remains unmounted and this handler independently refuses
it. POST resource-jobs/{uuid}/execute is an explicit person's action through the
fresh Java guard, Origin/CSRF and current export grant; it uses that request's
principal, never a persisted authority snapshot. Exact private gateway policies
also admit the existing download path. A different current session for the same
issuer/subject may deliberately request execution. No background delegation or
stored Java credential is introduced.

In this person-only mode, the stored expires_at is a15-minute job retention
limit, not identity authority. Every enqueue/execute/status/download request has
its own current decision; execution holds resource/job locks through projection,
checks final current identity at commit and refuses expired jobs. Downloads bind
the current resource security epoch. Browser exports use usePrivateScope, clear
on current-resource/identity loss and fetch again when Download is chosen; a
previously read Blob is not a reusable permission bypass. Legacy fixture worker
coverage remains separate from current Java/person proof. Publication/machine
modes remain outside the ordinary-OTP contract.

Migration 0033 adds the append-only export job audit. Queue and completion
receipts commit with the corresponding job write and record the job UUID,
hashed initiating issuer/subject, resource revision, authorization epoch and
event time. The spatial service can insert audit events. Operators can inspect
them. Re-execution at the same completed epoch returns the existing result
without appending a duplicate event. The native fixture worker checks its credential, consumes quota, and commits
its result and audit in one transaction.

### Java-backed scoped executor in the owned synthetic review profile

Migration 0034 records the initiating browser relay digest on newly queued
jobs when `reviewed_machine_exports` is explicitly enabled. Existing jobs
remain available through the current-person path. They have no relay digest
and delegated execution refuses them. The digest identifies a server-side
relay record. Browser cookies and Java credentials stay out of the job row.

The Gateway admits a single scoped bearer on the exact empty POST execute
operation. The edge requires its authenticated Gateway peer and admits only
an active `jobs:execute` credential. The worker reserves quota before resolving
the initiating session with Java. It holds no database checkout during
that validation. It then rechecks the worker credential and initiating
authority and commits the export and its audit under the current resource
authorization and job locks. The worker response carries only completion
status. An artefact download still requires the initiating subject and
current Maps export permission at the result epoch.
