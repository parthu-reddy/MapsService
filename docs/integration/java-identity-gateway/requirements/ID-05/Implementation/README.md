# ID-05 Implementation — Authenticate internal boundaries

## Implementation target

Only authorized gateway and adapter peers may invoke internal Maps and validation operations.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1. Contract decisions
D03, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [FeignSecurityInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>) | SERVICE versus current caller propagation and header clearing |
| [ServiceIdentityRequestInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/ServiceIdentityRequestInterceptor.java>) | Explicit outbound SERVICE identity interceptor |
| [SecurityContextFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/SecurityContextFilter.java>) | Shared signed-header verification and request-scoped caller publication |
| [CommonSecurityConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/CommonSecurityConfig.java>) | Servlet default-deny and runtime filter composition |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/pom.xml>) | Reactive gateway dependency surface |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/pom.xml>) | Servlet/shared module dependency surface |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Select scoped peer authentication using existing Java capabilities or the proposed mTLS transport.
3. Reuse the Java service interceptor only within its documented mesh trust boundary.
4. Keep servlet filters out of the reactive Gateway unless compatibility is demonstrated.
5. Configure Go listener trust and service-identity rotation through the narrow adapter.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

An anti-corruption adapter converts the agreed Java trust contract to the existing Go principal boundary. Trust responsibilities stay owned by their services.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [InternalApiSecurityPractice.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/InternalApiSecurityPractice.md>)
- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [package-structure.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/02_ServiceAnatomy/package-structure.md>)
- [business-platform-audit-database-free-startup-2026-10-03.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/business-platform-audit-database-free-startup-2026-10-03.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- An external request with copied identity headers is denied.
- An authenticated service with the wrong scope cannot call Maps validation.
- Valid calling-service identity never auto-grants user resource permission.

Required fault checks

- Expired or unknown peer credentials deny the request.
- Unavailable peer trust configuration exposes no protected backend.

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
