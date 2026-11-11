# FL-02 Implementation — Rotation and replicas

## Implementation target

Key rotation, certificate expiry, restarts and multiple replicas preserve current revocation and compatible verification.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J2, J5. Contract decisions
D03, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [IdentityTokenService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning/src/main/java/com/fooddelivery/common/security/IdentityTokenService.java>) | Shared signed identity tuple and trust-material implementation |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse current Java signing/session stores and configure scoped key/peer rotation.
3. Make verifier cache TTL, emergency revocation and startup readiness explicit.
4. Define browser-relay replica/restart behavior and current validation on restored state.
5. Record mixed-version compatibility and safe profile rollback tests.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Explicit credential generations and bounded verifier caches support controlled rotation. Deployment orchestration changes versions while the authority service owns validity.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [time-and-timezones.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/03_Architecture/time-and-timezones.md>)
- [resilience-and-timeouts.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>)
- [business-platform-audit-database-free-startup-2026-10-03.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/business-platform-audit-database-free-startup-2026-10-03.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- An old revoked credential remains denied after a replica restart.
- Only documented overlap keys are accepted.
- The same current user cannot regain private access through a stale instance.

Required fault checks

- Missing trust material keeps protected readiness closed.
- Certificate/key-source failure cannot bypass verification.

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
