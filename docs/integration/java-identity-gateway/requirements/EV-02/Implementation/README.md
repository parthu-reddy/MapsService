# EV-02 Implementation — Isolated runtime

## Implementation target

The combined fixture is reproducible, resource-bounded and owned, with truthful startup/readiness/fault/cleanup behavior.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1, J3, J4, J5, M2. Contract decisions
D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/pom.xml>) | Servlet/shared module dependency surface |
| [pom.xml](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/pom.xml>) | Reactive gateway dependency surface |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |
| [CommonSecurityConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/CommonSecurityConfig.java>) | Servlet default-deny and runtime filter composition |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Return exact Java startup/readiness/fault/teardown commands with secret file roles.
3. Select compatible CommonLibrary modules and actual-profile auto-configuration.
4. Measure JVM heap/non-heap, connections, queues, scratch and restart counts.
5. Use the existing Maps serial heavy-fixture policy and ownership cleanup.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

Small runtime composition and conditional auto-configuration limit dependency coupling. Resource bulkheads and owned fixtures make failures attributable.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [package-structure.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/02_ServiceAnatomy/package-structure.md>)
- [testing-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/testing-standards.md>)
- [jvm-container-memory-2026-10-12.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/jvm-container-memory-2026-10-12.md>)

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

- The fixture reaches actual readiness with intended packaged artifacts.
- Database-free profiles boot without accidental shared persistence beans.
- Cancellation cleans owned services and preserves unrelated resources.

Required fault checks

- Resource admission failure stops fixture setup before heavy execution.
- A dependency crash retains safe logs and exact first failure.

## Performance and capacity acceptance

Budget JVM heap/non-heap and the entire shared four-core/24GB deployment. Include connection, engine, log and serving/build resource use.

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
