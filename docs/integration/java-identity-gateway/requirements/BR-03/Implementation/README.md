# BR-03 Implementation — Sign-in and credential storage

## Implementation target

Users sign in through the existing Java challenge/session authority using a secure opaque browser cookie and bounded server-held relay state.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J2, J3. Contract decisions
D04, D05, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [AuthController.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/controller/AuthController.java>) | Existing Java auth HTTP contract and challenge/session entry points |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |
| [Session.tsx](</Users/parthureddy/Documents/MapsService.nosync/apps/web/src/Session.tsx>) | Current Maps browser refresh/generation and cleanup behavior |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse Java challenge/session authority and freeze the protected relay store, cookie namespace, generation, lifetimes and replica model.
3. Snapshot relay state under a short lock, release it for external I/O, and compare the generation before accepting the current result.
4. Build one immutable request-local verified context for principal and CSRF checks; coordinate refresh per session with bounded waiters.
5. Implement secure cookie rotation, protected credential storage, bounded retention/eviction and explicit restart recovery without resurrecting deleted state.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Relay concurrency and protected storage

Inspect [bff.go](../../../../../../internal/identity/bff.go): current holds b.mu
while calling AccountActive, which can perform external database work. Copying
this shape around a Java network call would serialize all sessions. Its prune
also scans the complete bounded map on lookups. These source observations identify adaptation work; actual contention
measurement remains required.

Implement the following lifecycle in the Maps relay:

1. Under a short lock or atomic store operation, read the cookie-keyed record,
   credential reference, expiry and monotonically changing relay generation.
2. Release the lock before waiting for an HTTP pool, Java, Redis or a database.
3. Validate using the operation deadline and the snapshotted credential. No
   caller-controlled principal fields enter the trusted result.
4. Compare the original generation and current local state before accepting the
   result. Logout, refresh replacement, account swap, expiry or recovery fence
   makes a late result unusable. Never recreate missing state from that result.
5. Build one immutable request-local verified context. Resolve and the mutation
   guard consume that same context for that exact request; CSRF remains checked
   against its relay record and Origin. Any new retry is a new request and check.

Use a per-session compare/update for credential refresh; bound same-session
waiters and do not introduce a distributed lock unless the chosen shared store
needs it. Reuse the original 1,024-session/256-pending limits only as recorded
local defaults, not a rated scale result. Measure prune/eviction cost before
replacing it. Eviction causes explicit reauthentication, never stale recovery.

The historical BFF stores OIDC-derived session fields, not a Java token relay.
Add only the selected adapter state; do not repurpose provider-specific discovery
or MFA logic as if the Java service already implements OIDC. Freeze relay data
protection, backup exclusion or recovery invalidation and encryption-key rotation
under D04/D10.

Keep duplicate-cookie rejection. If root and subpath deployments coexist on one
host, explicitly choose distinct cookie names or another non-overlapping scheme;
a root cookie and same-name subpath cookie can both be sent on subpath requests.
Cookie Path alone is not a security boundary between same-origin applications.
Test stale cookies from the previous namespace during migration.

Extend existing BFF/session tests with a held external check for actor A while B
and local logout progress, late completion after logout, concurrent refresh,
request-local single-validation count and store-cap exhaustion. A cross-request
positive cache is not a substitute for this change.

## SOLID and design pattern application

A browser facade reuses the Java session application service. Relay state has an explicit lifecycle and dependency interface suited to the selected deployment.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [organisation-access-and-transaction-guards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/organisation-access-and-transaction-guards.md>)
- [token-renewal-and-long-lived-connections-2026-10-05.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Frontend/token-renewal-and-long-lived-connections-2026-10-05.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Browser storage, links and errors contain no JWT or refresh credential.
- A pre-login relay cannot fixate the authenticated session.
- Restart and replica behavior matches the documented re-login or shared-store policy.

- A held external check for actor A does not stall B or local logout; principal and CSRF consume one validation in that request.

Required fault checks

- Challenge failure creates no authenticated relay.
- Unavailable relay/identity storage cannot restore stale signed-in state.

- A late validation/refresh cannot recreate a removed relay or overwrite its newer generation; exhaustion is bounded.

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
