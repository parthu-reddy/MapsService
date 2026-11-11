# BR-05 Implementation — Current lifecycle

## Implementation target

Login, refresh, logout, revocation and account disable converge on one current person-session state across the enabled deployment.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J2, J3. Contract decisions
D01, D04 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [PersonSessionVerifier.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/security/PersonSessionVerifier.java>) | Existing person-session shape/expiry matching |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [Session.tsx](</Users/parthureddy/Documents/MapsService.nosync/apps/web/src/Session.tsx>) | Current Maps browser refresh/generation and cleanup behavior |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse Java current session/account transitions and freeze separate local relay invalidation and upstream person-session revoke acknowledgements.
3. Implement sign-out intent and pending/local/confirmed states so polling, reload, cross-tab events and late refresh cannot reopen private UI.
4. Invalidate the local relay with its own cookie-generation/Origin/CSRF checks even when Java is unavailable, and define bounded upstream reconciliation.
5. Coordinate refresh/logout with atomic generation comparisons and verify actual Java revoke/refresh ordering across instances.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Logout state machine and failure handling

The current browser logout clears its session, then keeps the periodic refresh
loop running. After a failed logout request, that loop can accept the still-valid
cookie again. The historical Go logout also calls current before deleting local
state, so an external authority outage can prevent local invalidation.

Use explicit browser states: active, sign_out_pending, locally_signed_out and
signed_out_confirmed. Set the sign-out intent before aborting/clearing all private
work; ordinary refresh cannot transition out of it. Preserve a bounded retry path
for the original logout operation, separate from ordinary private commands.
An optional persisted intent flag or cross-tab notification contains no credential
or private data and confers no authentication. Handle reload, back/forward cache
and another visible tab; server enforcement remains authoritative.

At the relay, first validate local Origin/CSRF and cookie generation without
requiring an active Java response. Atomically invalidate the relay or record its
revocation generation and expire the browser cookie. Acknowledge local invalidation
separately from the Java logout result. Call Java's owned, session-specific logout
with authenticated service context and the bound user session; specify the safe
reconciliation/retry mechanism if Java is unavailable. Retain only the protected
minimal credential reference needed for that bounded operation. Never report global
or upstream logout as successful solely because the cookie was cleared.

Refresh/logout ordering must have a single winner in the selected relay store;
a late token refresh cannot recreate local state. Java must separately prove its
refresh-versus-revoke behavior across instances. If the entire logout request
never reaches the relay, the browser stays closed and reports unconfirmed sign-out;
it cannot claim the HttpOnly cookie or Java session was remotely invalidated.

Extend the current session recovery journey with a lost logout request, a lost
logout response, Java unavailable after local deletion, periodic polling after
failure, reload and late refresh. Assert exact local/upstream states and that
only deliberate fresh login reopens private UI.

## SOLID and design pattern application

Use explicit session state transitions within the existing authority. Keep credential lifecycle, browser projection and resource permission responsibilities separate.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [organisation-access-and-transaction-guards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/organisation-access-and-transaction-guards.md>)
- [time-and-timezones.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/03_Architecture/time-and-timezones.md>)
- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [token-renewal-and-long-lived-connections-2026-10-05.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Frontend/token-renewal-and-long-lived-connections-2026-10-05.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Refresh cannot extend the absolute lifetime or revive a revoked session.
- Logout on one instance denies the old credential on another within the agreed bound.
- Surviving Maps grants cannot authorize a disabled Java identity.

- Local relay invalidation succeeds under the selected store model while Java is unavailable; local and upstream acknowledgements stay distinct.

Required fault checks

- Missing person-session data denies access.
- Redis/database outage cannot turn absence of revocation into proof of active status.

- Lost logout requests/responses, reload, periodic polling and late refresh cannot undo explicit sign-out intent.

## Performance and capacity acceptance

Measure login/refresh/revoke contention and expiry bursts while preserving the same person session and absolute lifetime.

[Detailed performance implementation plan](../../GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md).

## Compatibility and delivery controls

Record the active profile, resolved module/JAR or Go binary identity, route and
schema changes, timeout/cancellation budget and affected caller list. Keep the
default Food Delivery contract under its compatibility tests. A reactive
Gateway change must use compatible runtime components.

For a failed candidate, leave the dependent scope fenced, retain the first
failure and return a specific correction or supported alternative. Any runtime
rollback must retain current session/resource revocation and acknowledged
domain mutations. Use owned isolated fixtures and measured host resources.

## Evidence and readiness exit

Return source/configuration and artifact SHA-256, exact safe command, UTC
start/finish, nonzero named assertions, raw evidence, first failure/retry links
and remaining affected cases. Keep credentials in the approved runtime
mechanism. Report the actual capability status in the
[response form](../../../09-JAVA-AGENT-RESPONSE.md).

Exit is this requirement's verified behavior in the returned contract and
profile. Original work-package or full procedure completion also requires the
[delivery and acceptance mapping](../../../08-DELIVERY-AND-ACCEPTANCE-MAPPING.md).
