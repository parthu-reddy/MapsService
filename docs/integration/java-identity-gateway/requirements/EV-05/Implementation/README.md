# EV-05 Implementation — Supply chain and architecture

## Implementation target

The delivered Java runtime has reproducible dependencies, declared license/support findings and functional evidence for its intended immutable architecture.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1, J3, J4, J5, M2. Contract decisions
D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/pom.xml>) | Reactive gateway dependency surface |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/pom.xml>) | Servlet/shared module dependency surface |
| [IdentityTokenService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning/src/main/java/com/fooddelivery/common/security/IdentityTokenService.java>) | Shared signed identity tuple and trust-material implementation |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Use actual resolved IdentityService/ApiGateway/IdentitySigning/CommonLibrary artifacts and the intended runtime profile.
3. Include build/plugin dependencies and native platform identities in the Java owner return.
4. Preserve unresolved findings and link approved exceptions by authority and scope.
5. Run the relevant functionality on the selected runtime and record emulation/native limits.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Reproducible artifact identity and policy-as-code checks support the existing service boundaries. Use the current build and scanner tooling before adding another governance layer.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [testing-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/testing-standards.md>)
- [package-structure.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/02_ServiceAnatomy/package-structure.md>)
- [known-issues.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Microservices/CommonLibrary/known-issues.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Image tags or platform descriptors alone cannot prove immutable runtime compatibility.
- Unresolved mandatory critical/high findings prevent launch without an adopted explicit exception.
- Maps Caddy/build/database inventory cannot substitute for Java service inventory.

Required fault checks

- Missing SBOM or unknown dependency identity remains an explicit gate.
- A new candidate with unresolved findings is not promoted by version name alone.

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
