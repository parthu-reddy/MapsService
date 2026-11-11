# PM-01 Implementation — Authentication and Maps authorization

## Implementation target

A current Java actor can access only the Maps resources and actions allowed by current Maps approvals and grants.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches M1, J3, J4. Contract decisions
D02 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [access.go](</Users/parthureddy/Documents/MapsService.nosync/internal/access/access.go>) | Current Maps actor/resource authorization interface and transaction boundary |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |
| [DefaultOrganisationAccessPolicy.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/organisation/DefaultOrganisationAccessPolicy.java>) | Strict current checks versus cached/stale organisation policy |
| [EndpointAuthorizationCoverage.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-test/src/main/java/com/fooddelivery/common/test/EndpointAuthorizationCoverage.java>) | Shared endpoint authorization/resource-binding coverage helper |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse access.Store and existing parent/child scope checks.
3. Keep Food Delivery role parsing separate from Maps grant establishment.
4. Use the Java endpoint coverage helper for actual Java-owned surface checks.
5. Prove two-editor, grantee and revoked-grantee cases through real combined transport.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Domain authorization is an application policy beside the resource transaction. Dependency inversion lets it consume a verified principal without importing Java token logic.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [organisation-access-and-transaction-guards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/organisation-access-and-transaction-guards.md>)
- [known-issues.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Microservices/CommonLibrary/known-issues.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- A valid Food Delivery ADMIN or SERVICE identity cannot self-grant Maps ownership.
- Editor B cannot view A's private area/route/metadata.
- Current revoke takes effect even when the browser holds a previously valid session.

Required fault checks

- Unknown resource and foreign protected resource follow the approved masking policy.
- Authority unavailable cannot reuse a stale positive resource decision.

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
