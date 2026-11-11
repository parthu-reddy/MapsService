# MC-02 Implementation — Quota and identity propagation

## Implementation target

Per-operation abuse limits use verified stable client identity and cannot be bypassed through options, paths or connections.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J3, J4. Contract decisions
D08, D06 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [RateLimiterConfig.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/config/RateLimiterConfig.java>) | Current route-scoped rate-limit key resolvers |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [access.go](</Users/parthureddy/Documents/MapsService.nosync/internal/access/access.go>) | Current Maps actor/resource authorization interface and transaction boundary |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Define canonical operation quota groups: root/subpath aliases share their intended budget and distinct operations retain separate allowances.
3. Apply bounded pre-auth gateway admission, then verified Go actor/cost limits for the opaque-cookie path without another identity call.
4. Freeze stable actor/client keys, trusted IP handling, total multi-replica limit ownership and limiter-failure behavior.
5. Exercise alias/session/token-rotation/options/connection and replica variants during both browser J3 and independent-client J4.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Canonical quota identity and aliases

The supplied gateway lesson correctly separates distinct operation buckets with
a route component. RateLimiterConfig currently uses the physical route ID plus
X-User-Id, or an anonymous address when that signed header is absent. Two hosting
aliases can have different route IDs, and an opaque Maps cookie does not provide
a verified X-User-Id before the proposed Go validation. Direct reuse is insufficient.

Define an operator-controlled canonical operation group, for example the same
Maps route-calculation group at both hosting prefixes. Use that namespace with
verified authority plus immutable subject/client after authentication. Physical
route names remain configuration identifiers. Do not use raw path/URL, cookie,
token, IP forwarded by an untrusted peer or user input as an authenticated key.
Never put these identities in metric labels.

For the preferred Go relay path, gateway connection/body/IP/global admission
protects validation capacity; Go actor/cost admission protects domain work.
Do not add another Java validation merely to populate the gateway quota key.
Return existing Go Controls bounds and whether they are process-local; a
multi-replica deployment needs explicit shared actor quotas or a measured,
documented partitioning policy with the adopted total cap.

Test two different operations independently, two aliases sharing one operation,
two browser sessions for one user, unrelated users behind one trusted proxy,
credential rotation and two instances. Reuse actual rate-limiter and Maps
admission tests. This applies during J3 browser integration, as well as J4
independent-client acceptance; it cannot wait for machine-client delivery.

## SOLID and design pattern application

A canonical operation key resolver composes with the existing limiter. Domain cost admission remains separate from gateway request-rate enforcement.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [resilience-and-timeouts.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/resilience-and-timeouts.md>)
- [waiter-dining-api-gateway-2026-10-30.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/waiter-dining-api-gateway-2026-10-30.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

The current key-resolver bodies and their dedicated tests are especially relevant:
[PrincipalKeyResolverTest](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/config/PrincipalKeyResolverTest.java>)
and [IpKeyResolverTest](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/config/IpKeyResolverTest.java>).
They assert existing distinct-route isolation and trusted address handling; extend
for Maps aliases and delegated cookies without changing other services' buckets.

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

- Distinct operations have separate buckets; root/subpath aliases of one operation share its intended allowance.
- Changing option aliases or opening connections cannot create a new unlimited identity.
- Client-written X-Forwarded-For cannot choose the anonymous bucket.

- Two aliases and sessions share the intended actor/operation allowance while unrelated operations retain separate budgets.

Required fault checks

- Limiter dependency failure follows the documented bounded policy.
- Overload prevents unbounded downstream work and logs no client-specific metric label.

- Credential rotation, options, connections, untrusted forwarding headers and another replica cannot create extra allowance.

## Performance and capacity acceptance

Measure actual per-client/route admission, concurrent work and recovery rather than treating a configured request rate as sustainable capacity.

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
