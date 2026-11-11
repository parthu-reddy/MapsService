# ID-03 Implementation — Proposed current-validation endpoint

## Implementation target

Every protected operation obtains a current user decision from the existing Java authority within a bounded deadline.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1. Contract decisions
D01, D03, D06 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [AuthController.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/controller/AuthController.java>) | Existing Java auth HTTP contract and challenge/session entry points |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [FeignSecurityInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>) | SERVICE versus current caller propagation and header clearing |
| [ServiceIdentityRequestInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/ServiceIdentityRequestInterceptor.java>) | Explicit outbound SERVICE identity interceptor |
| [PersonSessionVerifier.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/security/PersonSessionVerifier.java>) | Existing person-session shape/expiry matching |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Expose the authenticated validation operation through a thin Java controller reusing current account/person-session authority and explicit accepted-credential scope.
3. Keep SERVICE caller authentication separate from the human credential and enforce audience eligibility rather than echoing caller assertions.
4. Create one strict request-bound result with nonce, completed-check time, explicit decision age and Principal expiry under D06; freeze in-flight revoke semantics.
5. Perform external validation outside Maps row locks/pool checkouts, reject stale admission and reuse the result only in that exact request.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Validation lifetime and in-flight operations

Record four instants in safe test evidence: Java current decision, Maps admission,
Java revoke acknowledgement and Maps commit/response. Define the decision's
consistency source and replica visibility. The result checked_at represents the
completed required current checks, not just request receipt time. A nonce binds
the response to this request; it does not revoke a stolen bearer credential or
make Java and Go atomic.

The request's audience is a requested validation context, not proof that a
credential was issued for Maps. The inspected Java token method does not emit
the proposed Maps issuer/audience/key-ID profile. D01/D03 must explicitly define
which existing credential types may be validated for Maps, how the authority
enforces that policy, and how unrelated credentials are rejected. Echoing the
requested audience is insufficient. Do not accept legacy HMAC/JWT values on the
basis of proposed fields that the current issuer does not produce.

For the synchronous authenticated endpoint, keep the expected nonce in this
request's local context and accept only its matching response before cancellation
or expiry. That does not require a new distributed nonce database. If the owner
chooses independently transferable signed assertions instead, freeze their
separate replay-storage and request-binding design under ID-04.

Use an unexported immutable request context carrying the verified actor/session,
relay generation, current-check metadata and local deadline. Convert its lifetime
to the existing Principal expiry as the minimum of credential/session expiry,
relay expiry, agreed verification freshness and remaining operation lifetime.
Apply verified privileged freshness as an additional limit when needed. Use
monotonic elapsed time locally and the agreed bounded UTC skew for cross-service
values; reject clocks/results outside that policy.

Complete external identity work before taking Maps row locks or holding a domain
pool connection. Immediately before admission reject an old result; after queue
wait obtain a new current check outside the transaction if necessary. The existing
access.Store commit checks principal expiry and retains local grant locks. It
cannot detect a Java revoke that happened after validation without an additional
protocol. If the adopted requirement needs stronger cross-service ordering, return
that exact gap and design its fencing/acknowledgement protocol before enabling the
scope; do not silently substitute an unagreed stale window.

Long jobs require their own execution-time delegation check. Cancellation requests
stop owned work and prevent stale UI publication but cannot undo a transaction that
already committed. Preserve exact receipts and explicit uncertain-write recovery.

Extend the current time/authority tests with held admission, expiration while
waiting, revoke before validation, revoke after validation but before commit,
response loss and replica lag. State which side of the agreed boundary each
outcome exercises. Success must not be inferred from an HTTP status alone.

## SOLID and design pattern application

Application service orchestration composes existing authority operations. A typed result maps active, inactive and unavailable outcomes explicitly.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [InternalApiSecurityPractice.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/InternalApiSecurityPractice.md>)
- [feign-client-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/feign-client-standards.md>)
- [resilience-and-timeouts.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>)
- [business-platform-audit-database-free-startup-2026-10-03.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/business-platform-audit-database-free-startup-2026-10-03.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- SERVICE caller A validating user B returns the verified B subject, never A's service name.
- Revoked B cannot receive active=true even if the caller is trusted.
- Oversized, duplicate-field, redirected or stale results are refused before domain work.

- Held admission/commit observes the agreed decision age, expiry and in-flight revoke boundary; unrelated credential types are rejected.

Required fault checks

- Identity/Redis/database failure returns unavailable without stale positive fallback.
- Queue saturation produces finite overload within the operation deadline.

- A caller-supplied audience, nonce replay or previously positive request cannot grant authority to a new request or job.

## Performance and capacity acceptance

Count actual current-validation calls and dependency operations per protected request. Agree the normal-success p95/p99 allocation separately from the two-second failure cutoff.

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
