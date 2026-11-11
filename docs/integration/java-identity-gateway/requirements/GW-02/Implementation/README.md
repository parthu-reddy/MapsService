# GW-02 Implementation — Header sanitation and alternate paths

## Implementation target

External callers cannot spoof a Maps identity or bypass current verification through headers, URL credentials or alternate paths.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J3. Contract decisions
D01, D03, D05 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [IdentityTokenService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning/src/main/java/com/fooddelivery/common/security/IdentityTokenService.java>) | Shared signed identity tuple and trust-material implementation |
| [SecurityContextFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/SecurityContextFilter.java>) | Shared signed-header verification and request-scoped caller publication |
| [FeignSecurityInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>) | SERVICE versus current caller propagation and header clearing |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Composition dependencies

Apply the [GW-01 implementation](../../GW-01/Implementation/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Extend the Maps branch of GlobalJwtAuthFilter using current header constants and tested filter ordering.
3. Exclude the legacy incoming internal-signature shortcut and query-token fallback on Maps routes.
4. Specify duplicate/mixed-case headers and signed-path normalization.
5. Configure Go backend peer verification so direct listener access cannot manufacture authority.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

A single ingress sanitization responsibility precedes authentication. The downstream adapter validates an explicit trusted contract rather than arbitrary transport fields.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [InternalApiSecurityPractice.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/InternalApiSecurityPractice.md>)
- [waiter-dining-api-gateway-2026-10-30.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/waiter-dining-api-gateway-2026-10-30.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Copied legacy HMAC headers from an external request cannot authorize Maps.
- Query credentials are rejected without exposing their values.
- Encoded routes, duplicates and conflicting credential mechanisms cannot bypass the selected policy.

Required fault checks

- Malformed routing/security input is refused before backend domain work.
- An unknown authenticated peer still lacks the right to invoke protected operations.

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
