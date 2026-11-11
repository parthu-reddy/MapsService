# Browser adapter and session lifecycle

Revision 5. These contracts are part of the [implementation plan](00-IMPLEMENTATION-PLAN.md).
Each requirement links to its detailed execution steps and acceptance examples.
Required outcomes remain pending actual owning implementation and integration evidence.

## BR-01 Adapter owner and namespace

Maps currently calls {base}api/v1/auth/session and
{base}api/v1/auth/logout. Its historical login/callback contract uses the same
/api/v1/auth/* namespace used by Java IdentityService.

The proposal is {base}api/v1/maps-session/* for the browser adapter, with
Java auth behind the server-side boundary. Return route ownership before either
agent changes paths. The Go adapter can reuse its existing opaque browser
session machinery as a credential relay. Java owns actual account, token and
person-session authority. If Java owns the browser adapter, supply its complete
cookie/schema/CSRF/current-check contract.

[Requirement and acceptance](requirements/BR-01/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-01/Implementation/README.md).

## BR-02 Existing browser session projection

The current BrowserSession schema requires boolean available, authenticated and
mfa. Authenticated responses include subject, UTC expires_at and session-bound
csrf. The existing CSRF schema length is 43 characters. The browser checks
availability, nonempty subject/CSRF and future expiry before reopening private
content. An anonymous available projection is shown below.

    {
      "available": true,
      "authenticated": false,
      "mfa": false
    }

Return the agreed authenticated schema. Keep credentials and internal session IDs
out of unnecessary browser fields. Define account/session generation changes and
preserve authority isolation in the projected subject.

[Requirement and acceptance](requirements/BR-02/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-02/Implementation/README.md).

## BR-03 Sign-in and credential storage

Reuse Java OTP/challenge and session methods. The inspected controller has OTP,
session creation/refresh, administrator-session and logout/session-management
routes. Return current schemas, challenge purposes, expiry, retry/rate limits,
errors and isolated test controls.

The browser receives an opaque cookie. Keep JWT/refresh credentials server-side.
Specify Secure, HttpOnly, SameSite, host/path scope, lifetime, rotation, fixation
prevention, cross-tab behavior and invalid-cookie handling. Production browser
transport requires HTTPS.

No tokens in URLs, view links, redirects, Referer, localStorage, sessionStorage
or ordinary errors/telemetry. Return paths must remain under the configured base.
Reject external origins, scheme-relative URLs and encoded redirect escapes.

### Relay storage and replicas

Return where the opaque cookie maps to the server-held credential, how that
state is protected, its TTL and its behavior on restart or replica change.
The current historical Go BFF is process-local. A distributed deployment needs
a reviewed relay-store/routing decision or explicitly loses that browser relay
on restart and requires sign-in again. Java person-session authority remains
the source for current validity.

Bind refresh to the same actor/person session and the current relay generation.
Concurrent refresh or a late result cannot overwrite a later logout/account
swap. Define concurrency and compare/update behavior in the returned adapter.

### Relay concurrency and protected storage

A slow verification for one browser must not hold a process-wide session lock
and stall unrelated users or logout. Concurrent results must remain bound to the
same relay generation. One request may reuse its own verified session for
principal and CSRF checks; another request must obtain current verification.

Retained bearer credentials require bounded encrypted server-side storage,
restricted access, explicit TTL/eviction and key custody. A hash of the opaque
cookie can index the relay; a hash cannot replace a bearer credential that the
adapter needs to present. A stale relay snapshot cannot recreate a deleted relay.

[Requirement and acceptance](requirements/BR-03/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-03/Implementation/README.md).

## BR-04 CSRF and origin

Every cookie-authenticated mutation needs session-bound CSRF and exact origin
validation. The current Go mutation guard checks configured PublicOrigin and
X-CSRF-Token. Preserve its properties during adaptation.

Return handling for missing/hostile Origin, absent/malformed CSRF, another
session's CSRF and credentialed preflight. Separate public wildcard asset CORS
from private credentialed CORS.

[Requirement and acceptance](requirements/BR-04/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-04/Implementation/README.md).

## BR-05 Current lifecycle

For every case, identify the method, transition, persistence, propagation bound,
response and test.

| Case | Required property |
| --- | --- |
| Token/absolute session expiry | Denial at the documented time boundary |
| Refresh | Same actor/current session, bounded absolute lifetime |
| Logout one | That session unusable across instances |
| Logout all | All affected credentials denied within the defined bound |
| Remote revoke, disable or suspension | Previously valid clients lose private access |
| Entitlement changes | Current rules checked without self-granting Maps permission |
| Account swap | Old pending work/results cannot reach the new actor |
| Identity/Redis/database failure | Protected work unavailable, public browsing independent |
| Restart | Persistence/invalidation explicit, no stale-cache revival |

### Logout state machine and failure handling

An explicit sign-out keeps private UI closed until a deliberate new sign-in.
Periodic polls, visibility changes and delayed refresh cannot undo that intent.
Distinguish local private-state clearing, server relay invalidation and confirmed
Java person-session revocation. A failed network response proves none of the
remote transitions by itself.

Local relay invalidation must remain possible during a Java outage, using the
existing relay binding, exact Origin and session-bound CSRF. Confirmed removal
must survive replica change under the selected store model. Other sessions are
revoked only by the explicit logout-all operation.

[Requirement and acceptance](requirements/BR-05/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-05/Implementation/README.md).

## BR-06 Freshness and rendered data

A visible responsive document currently polls every five seconds, with a
three-second session/resource deadline and an eight-second clear bound.
Hidden/offline hooks clear immediately. Suspended processes cannot promise
timer execution. Server authorization must be current independently of polling.
Return the actual server revocation bound. Delivered bytes cannot be recalled.

Maps clears private layers, forms, search results and route/area panels on
direct denial or unverifiable scope. Delayed responses are generation-fenced.
An exact uncertain-write command may stay hidden in its original account's tab
for explicit retry or discard. Same-command retry retains method/body/key and
precondition. Another actor cannot inherit it. The gateway must avoid automatic
mutation retries and preserve those inputs exactly.

### Passive checks, activity and freshness

The five-second freshness poll is passive verification. Its ability to renew an
idle session must be an explicit D04 policy; the proposed Maps relay keeps it
read-only for idle and privileged-challenge freshness. It never invokes token
refresh merely to determine whether the session remains current.

Count all registered resource probes and bound concurrent network work. A full
poll cycle, including queue wait, session validation, resource probes and decoding,
must finish within its existing three-second deadline or hide the affected
private state. A queued probe cannot be reported successful before it completes.

[Requirement and acceptance](requirements/BR-06/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-06/Implementation/README.md).

## BR-07 Privileged sessions

The Java ADMIN OTP purpose does not establish an agreed Maps MFA meaning.
Return factors, strength evidence, freshness, session binding, step-up renewal
and failures. Privileged actions need both Maps permission and sufficient
authentication strength. Return ordinary editor capability separately.

[Requirement and acceptance](requirements/BR-07/Requirement/README.md) ·
[Implementation steps and source](requirements/BR-07/Implementation/README.md).
