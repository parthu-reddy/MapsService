# Maps protected response recovery fence

`internal/recoveryfence` is an opt-in trusted Go composition boundary. It does
not validate identity, reconcile a restored database by itself, or expose a
network endpoint for reopening. Default product services do not mount it.

Create a new fence for every restored process. Its configured scopes start
closed, with a fresh process identity. Never persist/reload an open flag from
the restored data, copy a ticket to another process, or select a scope from
request headers, query strings or user content. Mount immutable public assets
through their independent verified release handler, outside this protected
wrapper. Mutable publication, private overlays, resource search/export/history,
jobs, road metadata and policy-dependent routing belong behind their owning
fixed scopes; a public URL alone does not qualify for the immutable exception.

The handler buffers a bounded response and publishes it only while the same
scope and recovery generation remain open. Closing the fence cancels protected
request contexts and increments the generation. It discards old response bodies
and private headers even if a handler ignores cancellation or a newer generation
has already reopened. An already-started final network write finishes before
`Close` returns. The owning HTTP server must impose a write deadline; this
non-streaming wrapper deliberately supplies no flush or hijack capability.
Response bytes, header bytes, active response count and aggregate retained
payload capacity are bounded. Capacity/overflow failures return typed 503
`RECOVERY_SECURITY_FENCED`, with private no-store caching. A fence does not
replace the downstream current resource/grant, publication, graph or control
checks, and an interrupted write can have an uncertain outcome requiring the
existing exact idempotent retry protocol.

Reopening has two explicit trusted paths:

1. `Reconcile` requires the owning history reconciliation callback, affected
   identity/key/cache/job invalidation callback, and effective current-state
   verification callback, in that order. Missing/failed/canceled checks leave
   the scope closed. History must be independently durable beyond the restored
   database's lost-write interval. RPO compliance or absence of a restored
   revocation cannot establish its completeness.
2. `Reapprove` requires an explicit current administrator resource/scope decision,
   invalidation and verification. It is never selected automatically after a
   failed history review. The caller must prove the decision covers every
   resource in the scope being reopened; otherwise keep that scope closed and
   leave unresolved resources inaccessible. This package supplies no substitute
   administrator or credential parser.

Callbacks must honor their bounded context and be idempotent. There is no
automatic retry. Reviews of one scope cannot overlap, including across a close/new generation
while a canceled callback is still unwinding. This prevents older callback
effects from landing after a newer scope has been verified and reopened. Repeating a successful release within the same generation is
idempotent. A close, restart, canceled review or obsolete ticket cannot release
a newer generation. Each replica needs its own current review and shared
independent security history; process-local success is not fleet reconciliation.

Structured diagnostics contain operation, fixed stage/scope, random correlation,
elapsed time and safe failure class. They omit URLs, identities, resource IDs,
geometry, payloads, credentials, SQL and exception text.

Run the bounded contracts with the pinned project Go toolchain:

```sh
go test -race -count=1 ./internal/recoveryfence
```

The existing owned saved-area runner also executes a native stale-grant
simulation through the real export/read handlers. It acknowledges a revoke,
deliberately recreates the earlier grant, witnesses its actual effect, and
proves that a closed fence blocks it until reconciliation or explicit fixture
reapproval. The fixture invalidation callback is deliberately labeled; it is
not Java session/key invalidation, a human rehearsal or a physical PITR result.

The [physical backup drill](BACKUP-RECOVERY.md) now verifies lost grants and
publication/control withdrawals from actual named PITR using independently
retained history and fixed fixture principals. Original P15-T031/XC-T020 still
need real credential invalidation, current authority on reopened resources,
admitted graph compatibility, the deployed replica/cache/job response paths
and independent administrator reapproval when history is missing.

## Review against main — 11 November 2026

CP-018 and CP-044 apply. The buffered-response regression checks synchronous
fence closure, stale-response suppression, and preservation of the inbound
request deadline and context values. The existing request context remains the
parent so downstream timeouts and request-scoped identity propagate normally.
The product saved-area handler and browser model tests separately cover the
same-read export revision, exact bytes, private headers, and denied reads.

The affected Go race packages, integration-tag compile, web build and
selected pinned Chromium projection checks passed locally. The browser runner
uses the owned mock authentication endpoint and reported 13 passing cells.
The existing real-Java P06-T027/T028/T029 and P11-T007 receipts still describe
their earlier build. All four fail exact-input audit on this branch and need
fresh product runs on the merged sources. No original acceptance credit was
added. Real restored-process mounting and Java-backed reconciliation remain
open.
