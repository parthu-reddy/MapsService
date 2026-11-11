# MC-01 Implementation — Independent and machine clients

## Implementation target

Independent human clients and machine/service clients have explicit audiences, lifetimes, scopes and revocation behavior.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J4. Contract decisions
D08, D03 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [ServiceIdentityRequestInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/ServiceIdentityRequestInterceptor.java>) | Explicit outbound SERVICE identity interceptor |
| [FeignSecurityInterceptor.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/main/java/com/fooddelivery/common/security/FeignSecurityInterceptor.java>) | SERVICE versus current caller propagation and header clearing |
| [IdentityTokenService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning/src/main/java/com/fooddelivery/common/security/IdentityTokenService.java>) | Shared signed identity tuple and trust-material implementation |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [access.go](</Users/parthureddy/Documents/MapsService.nosync/internal/access/access.go>) | Current Maps actor/resource authorization interface and transaction boundary |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Inventory existing Java client/delegation capabilities and the Maps-local machine credential path, then freeze migration or explicit inactive scope.
3. Authenticate the worker separately from the initiating human and obtain fresh bounded Java delegation outside domain transactions.
4. Recheck current job/resource/recovery state at execution and current actor/grants/result epoch at download; never treat stored identity as current authority.
5. Refactor nested machine/job pool acquisition into one shared-database transaction or an explicit bounded reservation protocol with tested commit/failure semantics.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Current job delegation and client migration

Inspect [jobs.go](../../../../../../internal/delivery/jobs.go). Enqueue stores the
actor's issuer, subject, MFA and expiry. Execute reconstructs jobIdentity and
rechecks Maps grants; it has no Java session/reference validation. The machine
path uses spatial.machine_credentials and spatial.machine_clients, not the
proposed Java client contract. Keep those source facts explicit in J0/D08.

Choose a Java-supported scoped delegation or server-held session reference with
current lookup before enabling background execution. Persist attribution and
scope plus a protected revocable reference; do not persist an old active=true
result or raw bearer token as enduring authority. Authenticate the worker,
validate original-user delegation outside domain locks, then recheck job/resource
and recovery generation inside the owning transaction. Keep jobs pending/denied
when current identity cannot be established. Expiry, remote revoke, scope loss and
PITR must stop execution or release according to the frozen contract. Downloads
always check the requesting current actor and current grants/result epoch.

There is a separate pool-composition issue: withMachine retains a transaction
and client-row lock while work opens another through loadJob and Store.Apply.
At a small shared pool this can starve the operation; with a single connection
it waits on its own held checkout. Also, the nested domain commit is not atomic
with the outer quota commit. Apply CP-024: refactor the local adapter to compose
machine/grant/job checks in one transaction where they share a database, or use
an explicitly bounded short quota reservation whose overcount/rollback and final
security fence semantics are documented. Never hold a database checkout while
calling Java or increase the pool to hide this dependency.

Reuse delivery integration/native fixtures for revoked initiator, old job after
restart, wrong worker scope, one-connection execution and quota/commit failure.
Extend them with the actual Java delegation only when returned. An authenticated
worker pass does not complete user-delegation acceptance.

## SOLID and design pattern application

An explicit credential-type adapter enforces interface segregation across human and service identity. Reuse existing issuance authority and keep resource scope in Maps.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [InternalApiSecurityPractice.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/InternalApiSecurityPractice.md>)
- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [waiter-dining-api-gateway-2026-10-30.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/waiter-dining-api-gateway-2026-10-30.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [FeignServiceIdentityTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/FeignServiceIdentityTest.java>)
- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- A client with route-only scope cannot export private area data.
- Revoked/expired or wrong-audience client credentials are denied.
- Public quota classification cannot be selected with an asserted user header.

- One-connection execution progresses under the chosen transaction protocol, with current delegated user and worker scope checked independently.

Required fault checks

- Unknown client mode does not receive broad fallback scope.
- Unavailable current client authority fails the protected request.

- Old queued jobs after revoke/PITR, unavailable current delegation and failed quota/job commit cannot publish unauthorized results.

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
