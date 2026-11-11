# EV-01 Implementation — Reuse existing tests and add distinct missing checks

## Implementation target

Every distinct security and integration assertion has relevant existing or new evidence, with real runtime filters exercised where needed.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1, J3, J4, J5, M2. Contract decisions
D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [EndpointAuthorizationCoverage.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-test/src/main/java/com/fooddelivery/common/test/EndpointAuthorizationCoverage.java>) | Shared endpoint authorization/resource-binding coverage helper |
| [CommonSecurityConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/CommonSecurityConfig.java>) | Servlet default-deny and runtime filter composition |
| [SecurityContextFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/SecurityContextFilter.java>) | Shared signed-header verification and request-scoped caller publication |
| [IdempotencyFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/IdempotencyFilter.java>) | Redis duplicate marker and narrow route bypass behavior |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse EndpointAuthorizationCoverage and inspect AuthService, Feign identity, person-session and revocation tests.
3. Keep generated contract-test behavior separate from the real security filter profile.
4. Add only distinct missing cases and reuse fixtures/helpers.
5. Bind source, dependency and runtime identity to each claimed result.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Contract tests and actual security integration tests cover different boundaries. Reuse the shared test fixtures and require meaningful behavioral assertions.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [testing-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/testing-standards.md>)
- [contract-testing.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/contract-testing.md>)
- [waiter-dining-api-gateway-2026-10-30.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/waiter-dining-api-gateway-2026-10-30.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)
- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- No required endpoint is covered only by a total-count threshold.
- A missing/forged identity fails through the real filter chain.
- Zero selected tests and a mocked filter's empty 200 cannot count as authentication proof.

Required fault checks

- Input drift makes the run ineligible for current reuse.
- A failing first attempt remains visible when a selective retry passes.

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
