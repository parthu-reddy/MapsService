# RC-04 Implementation — Timing and forensic evidence

## Implementation target

Recovery evidence distinguishes data loss and restore time from the time needed to make current security decisions safe.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J5. Contract decisions
D09, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [fence.go](</Users/parthureddy/Documents/MapsService.nosync/internal/recoveryfence/fence.go>) | Current closed-scope recovery gate and verified reconciliation hooks |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [MdcLoggingFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/MdcLoggingFilter.java>) | Current correlation propagation and request cleanup |
| [TimeConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/java/com/fooddelivery/common/time/TimeConfig.java>) | Existing injectable Java clock configuration |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Extend existing physical recovery receipts with Java identity/certificate/key and instance observations.
3. Use UTC instants and safe run/request correlation across all owners.
4. Keep per-attempt first failures and the exact restored/artifact identities.
5. Report any unmet budget with the actual data and scope rather than relabeling the drill.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

An evidence recorder observes the recovery workflow without owning its decisions. Explicit milestones keep timing and authority responsibilities separate.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [time-and-timezones.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/03_Architecture/time-and-timezones.md>)
- [logging-tracing-metrics.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/08_Observability/logging-tracing-metrics.md>)
- [testing-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/testing-standards.md>)
- [jvm-container-memory-2026-10-12.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/jvm-container-memory-2026-10-12.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)
- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Data-restore completion and security-ready times are independently recorded.
- Lost acknowledged writes and retained history identities are inspectable.
- A partial local drill cannot be reported as full environment recovery.

Required fault checks

- Missing timestamp or identity proof leaves the corresponding assertion unverified.
- Interrupted recovery retains forensic output and fenced scope.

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
