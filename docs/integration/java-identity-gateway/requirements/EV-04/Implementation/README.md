# EV-04 Implementation — Logs and privacy

## Implementation target

Useful correlation and failure diagnosis remain available while credentials, private location/content and unbounded identity labels stay out of ordinary telemetry.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J0, J1, J2, M1, J3, J4, J5, M2. Contract decisions
D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [MdcLoggingFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/MdcLoggingFilter.java>) | Current correlation propagation and request cleanup |
| [SecurityContextFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/SecurityContextFilter.java>) | Shared signed-header verification and request-scoped caller publication |
| [GlobalExceptionHandler.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/exception/GlobalExceptionHandler.java>) | Existing error projection and raw-message review points |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Reuse shared MDC/tracing with an ingress trust and cleanup policy.
3. Review SecurityContextFilter path/user/role logging and GlobalExceptionHandler raw messages.
4. Map errors to approved finite envelopes and measure sampling/resource cost in the selected profile.
5. Keep actor/resource/session values out of metric labels and safe test exports.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

A narrow telemetry adapter applies redaction and finite classifications at the boundary. Correlation lifetime cleanup follows the request scope.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [logging-tracing-metrics.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/08_Observability/logging-tracing-metrics.md>)
- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [known-issues.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Microservices/CommonLibrary/known-issues.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Canary tokens, OTPs, session values and private coordinates do not appear in actual selected sinks.
- Pooled threads cannot attach one request's correlation or identity to another.
- A client-supplied trace value cannot become trusted authority or unbounded output.

Required fault checks

- Unexpected exceptions still return/log only the approved safe classification.
- Collector failure cannot block identity checks or retain unbounded telemetry buffers.

## Performance and capacity acceptance

Measure tracing/metric/export queues and sampling overhead with finite privacy-safe labels and bounded buffers.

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
