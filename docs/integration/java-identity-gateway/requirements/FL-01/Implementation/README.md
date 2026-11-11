# FL-01 Implementation — Current checks during dependency failure

## Implementation target

Identity, Redis or database failure produces bounded protected-service failure while independent public maps remain usable.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J2, J5. Contract decisions
D06 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [PersonSessionVerifier.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/security/PersonSessionVerifier.java>) | Existing person-session shape/expiry matching |
| [SessionRegistry.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/SessionRegistry.java>) | Existing persisted person-session transitions and revocation |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |
| [DefaultOrganisationAccessPolicy.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/organisation/DefaultOrganisationAccessPolicy.java>) | Strict current checks versus cached/stale organisation policy |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Inventory current authority dependencies and classify ordinary identity denial separately from dependency, trusted-schema and overload failures.
3. Set effective whole-call deadlines covering admission/acquisition/DNS/TLS/body/decode and bound all pools, queues and attempts.
4. Configure the actual breaker to exclude expected denials, preserve strict current checks and define bounded half-open recovery.
5. Reserve public-serving capacity and define shared-limiter outage behavior; verify private saturation/cancellation cannot collapse independent public work.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Failure classification and public capacity

The shared resilience lesson documents business 404s counted as dependency errors
through wrapped exceptions. Apply the same review to validation: an expected
inactive result is a completed decision, not a transport failure. Exclude expected
authentication/authorization denials from dependency-breaker failure counts;
handle rate-limit/overload according to an explicit policy rather than retrying
it. Invalid trusted response schema is an integration failure. Demonstrate a
stream of invalid credentials cannot open a global breaker for valid users.

The two-second proposal is an outer validation failure ceiling, clipped by the
parent's remaining budget. Every acquisition/connection/read/decoding wait fits
inside it; per-phase timers cannot restart the whole budget. Record the effective
HTTP client, breaker and pool settings. Gateway 4.1 global and per-route timeout
units differ, and a negative route timeout disables the global response timeout.
A configured response timeout alone is not proof of an end-to-end deadline.

Bound private validation concurrency and waiting slots before expensive work.
Separate the public route's connection/worker allocation from private slow work
where the existing runtime permits it; measure shared CPU, memory and Redis
limiter coupling. A public rate limiter still needs an explicit Redis-outage
policy with bounded local/global admission, or the claimed independent public
availability remains unproved. Do not silently make all traffic unlimited.

Test slow acquisition, slow response body, denied identities, private saturation,
Redis failure, circuit opening/half-open recovery and parent cancellation while
public traffic continues. Verify cleanup and actual downstream call counts.
Disconnection can leave a committed write with a lost reply; report uncertainty
and preserve domain receipts rather than claiming cancellation rolled it back.

## SOLID and design pattern application

A bounded circuit breaker and concurrency bulkhead contain dependency failure. The fallback represents unavailable authority explicitly.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [resilience-and-timeouts.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>)
- [feign-client-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/feign-client-standards.md>)
- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [jvm-container-memory-2026-10-12.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/jvm-container-memory-2026-10-12.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)
- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- A missing blacklist entry cannot establish a valid persisted session.
- Identity outage leaves public assets on their independent route.
- Recovery checks the current account and grant rather than replaying an old allow decision.

- Invalid-user traffic is a stream of decisions and cannot open the dependency breaker for valid users; public serving retains bounded capacity.

Required fault checks

- Cache/database timeouts stay below the parent operation budget.
- Half-open circuit probes cannot become anonymous authority.

- Pool/body delays and cancellation remain inside the whole deadline; failed Redis admission cannot silently disable every limit.

## Performance and capacity acceptance

Measure dependency amplification, pending queues and post-outage recovery. Unavailable authority cannot be replaced with stale positive identity state.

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
