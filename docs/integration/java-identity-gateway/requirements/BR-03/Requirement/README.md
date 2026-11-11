# BR-03 Requirement — Sign-in and credential storage

## Outcome

Users sign in through the existing Java challenge/session authority using a secure opaque browser cookie and bounded server-held relay state.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D04, D05, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-05](../../BR-05/Requirement/README.md), [FL-02](../../FL-02/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Complete the permitted Java challenge and session flow.
2. Rotate the opaque cookie and protected relay generation.
3. Snapshot relay state and release its lock before current validation.
4. Compare generation and construct one request-local verified context.
5. Apply cookie, retention and replica lifecycle policy.

## Flow diagram

```mermaid
flowchart TD
  N1["Complete the permitted Java challenge and session flow"]
  N2["Rotate the opaque cookie and protected relay generation"]
  N3["Snapshot relay state and release its lock before current validation"]
  N4["Compare generation and construct one request-local verified context"]
  N5["Apply cookie, retention and replica lifecycle policy"]
  N1 --> N2
  N2 --> N3
  N3 --> G{"Required conditions verified"}
  G -->|Yes| N4
  N4 --> N5
  G -->|No or unavailable| R["Refuse the dependent result and retain the exact remaining condition"]
```

The diagram is the required behavior flow. Exact protocol, component and
configuration choices are defined by the agreed contract.

## Detailed contract constraints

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

## Observable acceptance examples

- Browser storage, links and errors contain no JWT or refresh credential.
- A pre-login relay cannot fixate the authenticated session.
- Restart and replica behavior matches the documented re-login or shared-store policy.

- A held external check for actor A does not stall B or local logout; principal and CSRF consume one validation in that request.

## Failure and recovery examples

- Challenge failure creates no authenticated relay.
- Unavailable relay/identity storage cannot restore stale signed-in state.

- A late validation/refresh cannot recreate a removed relay or overwrite its newer generation; exhaustion is bounded.

## Result the other agent must return

State existing_verified, existing_unverified, can_implement,
supported_with_constraints, cannot_support, needs_decision or not_applicable.
Give the exact reason, current source/test evidence, supported alternative and
the affected acceptance example for any limitation.

Link actual non-secret schemas, time/error rules and passed/failed/blocked
results. The [Java response form](../../../09-JAVA-AGENT-RESPONSE.md) contains
this stable ID and the associated decision rows.

[Implementation plan](../Implementation/README.md) ·
[Requirement index](../../README.md)
