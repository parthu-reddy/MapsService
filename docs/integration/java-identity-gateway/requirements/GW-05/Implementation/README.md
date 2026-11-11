# GW-05 Implementation — Budgets and retries

## Implementation target

Gateway and identity calls fit the original operation budget, release canceled work and preserve exact explicit mutation retries.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J3. Contract decisions
D06, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |
| [FeignSecurityInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>) | SERVICE versus current caller propagation and header clearing |
| [IdempotencyFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/filter/IdempotencyFilter.java>) | Redis duplicate marker and narrow route bypass behavior |
| [revisions.go](</Users/parthureddy/Documents/MapsService.nosync/internal/areas/revisions.go>) | Current Maps area mutation, revision and durable receipt path |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Freeze successful latency allocations, complete adopted workload/error targets and per-hop whole-operation deadlines with the active configuration layers.
3. Measure actual validation multipliers, passive polling, connection/queue waits and shared Java/Go/backend resource budgets.
4. Enforce finite attempts and cancellation, canonical admission and safe overload while preserving exact durable mutation replay through shared filters.
5. Run the appropriate original smoke/rated/stress/soak/cache/build/scaling/cost/changed-input gates only with their actual prerequisites and complete accounting.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Adopted performance gates

The [performance document](PERFORMANCE-AND-CAPACITY.md) includes every adopted
endpoint/browser target, pilot demand, error/correctness limits and the nine
original capacity procedures. The code-backed concurrency, polling, quota,
current-decision and overload corrections are prerequisites to meaningful
integrated measurements. Targets remain unrated until verified.

## SOLID and design pattern application

Timeout/circuit/bulkhead policies wrap the existing client at one deliberate boundary. Durable command handling remains the domain's responsibility.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [resilience-and-timeouts.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>)
- [feign-client-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/feign-client-standards.md>)
- [organisation-access-and-transaction-guards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/organisation-access-and-transaction-guards.md>)
- [known-issues.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Microservices/CommonLibrary/known-issues.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [IdempotencyFilterTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/filter/IdempotencyFilterTest.java>)
- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Total queue/connect/read/retry work stays within the parent deadline.
- Canceling the caller releases capacity and cannot publish a late private response.
- A lost mutation reply can recover one receipt with unchanged method/body/key/If-Match.

- Reports map all twelve adopted latency rows, browser budgets, pilot demand and original error/correctness gates to exact-current evidence.

Required fault checks

- Dependency overload sheds bounded work instead of cascading retries.
- Unexpected shared filter 409 is diagnosed before declaring a durable retry complete.

- Fast denials, dropped arrivals, shorter windows or stale version-A results cannot manufacture a performance pass.

## Performance and capacity acceptance

Freeze endpoint success budgets, identity allocation, finite queue/pool limits and observed retry counts before final acceptance.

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
