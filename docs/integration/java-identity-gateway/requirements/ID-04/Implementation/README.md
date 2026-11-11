# ID-04 Implementation — Cryptographic and time rules

## Implementation target

Credentials and assertions are accepted only for the agreed issuer, audience, key, algorithm and time window.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1. Contract decisions
D01, D03 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [IdentityTokenService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning/src/main/java/com/fooddelivery/common/security/IdentityTokenService.java>) | Shared signed identity tuple and trust-material implementation |
| [TimeConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/java/com/fooddelivery/common/time/TimeConfig.java>) | Existing injectable Java clock configuration |
| [PersonSessionVerifier.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/security/PersonSessionVerifier.java>) | Existing person-session shape/expiry matching |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Composition dependencies

Apply the [ID-03 implementation](../../ID-03/Implementation/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Extend the Java-owned Maps credential profile or endpoint verification policy without broadening legacy defaults.
3. Reuse IdentitySigning only where its trust scope and signed fields meet the selected design.
4. Inject the shared Java Clock into new time decisions and use fixed clocks in tests.
5. Implement matching Go key/time/result validation from the frozen contract.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Configuration-driven verification reuses maintained cryptographic libraries. The verifier has one security responsibility and explicit clock/key dependencies.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [time-and-timezones.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/03_Architecture/time-and-timezones.md>)
- [known-issues.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Microservices/CommonLibrary/known-issues.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Wrong algorithm, issuer, audience, signature or key ID is denied.
- Expiry and skew tests cover before, equality and after.
- Revoked signing material is rejected on every involved instance within the agreed bound.

Required fault checks

- Missing/corrupt key policy closes protected verification.
- Key-source failure cannot accept a caller-selected key or algorithm.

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
