# BR-04 Implementation — CSRF and origin

## Implementation target

A third-party site cannot use a user's cookie to mutate private Maps state or direct the browser to an attacker-controlled return URL.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J2, J3. Contract decisions
D04, D05 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [mutation.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/mutation.go>) | Current exact-origin and session-bound CSRF mutation guard |
| [CommonSecurityConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/CommonSecurityConfig.java>) | Servlet default-deny and runtime filter composition |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [Session.tsx](</Users/parthureddy/Documents/MapsService.nosync/apps/web/src/Session.tsx>) | Current Maps browser refresh/generation and cleanup behavior |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Composition dependencies

Apply the [BR-03 implementation](../../BR-03/Implementation/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Preserve AuthorizeMutation Origin/CSRF semantics using the same request-local verified relay context as principal resolution; do not repeat the external check.
3. Configure Java/gateway forwarding so Origin and the agreed CSRF header retain their meanings.
4. Treat servlet CommonSecurityConfig's disabled CSRF as a service-local choice and place browser protection at the agreed cookie boundary.
5. Test actual preflight, callback/return rules and encoded path handling.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Dedicated browser security policy composes with service authentication. Single responsibility keeps CSRF checks at the cookie boundary and grants in the domain.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [contract-testing.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/contract-testing.md>)
- [ApiGateway_RBAC_Sync.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/ApiGateway_RBAC_Sync.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)
- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Missing, hostile or another session's CSRF proof denies mutation.
- Credentialed wildcard CORS is refused.
- Absolute, scheme-relative and encoded external return targets cannot escape the Maps base.

Required fault checks

- Unverifiable session/origin causes zero domain write effects.
- Gateway normalization cannot turn an invalid return into an allowed redirect.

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
