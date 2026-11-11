# GW-01 Implementation — Route matrix

## Implementation target

Every enabled Maps operation reaches the correct backend with its explicit public, protected or privileged policy.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J3. Contract decisions
D05, D10 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [GlobalJwtAuthFilter.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/main/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilter.java>) | Existing credential, session, header and route filter |
| [AuthController.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/controller/AuthController.java>) | Existing Java auth HTTP contract and challenge/session entry points |
| [maps-v1.json](</Users/parthureddy/Documents/MapsService.nosync/contracts/openapi/maps-v1.json>) | Existing Maps wire contract and BrowserSession declaration |
| [platform-defaults.yml](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-core/src/main/resources/config/platform-defaults.yml>) | Inherited effective timeout/retry/tracing configuration |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Freeze exact mounted method/path classes and the owner of authentication, including delegated cookie and independent-client routes.
3. Implement the scoped Maps filter order, header sanitation and trusted backend guard before enabling those routes.
4. Keep public traffic free of optional identity validation and define bounded admission even during shared-limiter failure.
5. Bind root/subpath aliases to canonical operation groups and return winning Config Server/platform/local route settings.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Authentication ownership and route classes

The current GlobalJwtAuthFilter reads Authorization or a token query parameter;
it does not resolve the Go opaque cookie. Its valid-token branch can consult
Redis even on an otherwise public request. Simply adding Maps to its public
allowlist would leave ownership implicit and can still couple public traffic to
identity. Implement a scoped policy before the legacy internal-signature and
optional bearer branches:

| Route class | Gateway responsibility | Current user decision |
| --- | --- | --- |
| Declared public Maps | Exact method/path, sanitation, anonymous admission and public backend | None; no identity dependency |
| Browser protected Maps | Exact delegated route, pre-auth limits, trusted Go peer forwarding | Go relay calls Java once for this operation, then current Maps grants |
| Maps sign-in/session/logout | Explicit adapter route and abuse/transport limits | Adapter lifecycle rules, including pre-login and local logout states |
| Independent client | Separate explicit route and accepted credential kind | Frozen Java/client contract; no fallback to a browser cookie |
| Internal authority/administration | No public route | Authenticated and authorized internal peer only |

The proposed gateway never obtains a browser user's identity from an unsigned
header or cookie text. Its coarse pre-auth limit is supplemented by verified
actor admission after Go validation. If the Java owner instead chooses gateway
cookie resolution and a verifiable assertion, replace the route/relay ownership
consistently and prove one authoritative current decision; do not implement both
paths by accident.

Test the mounted Go guard and the effective Java filter order together, including
OPTIONS handling and failures before forwarding. Do not reuse an incoming legacy
HMAC shortcut to make the cookie route pass. D01/D04/D05 must record the selected
owner and exact current-validation call count for each route class.

## SOLID and design pattern application

Configuration-driven route selection preserves the existing gateway responsibility. Explicit policy records avoid duplicate routing authorities.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [contract-testing.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/contract-testing.md>)
- [ApiGateway_RBAC_Sync.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/ApiGateway_RBAC_Sync.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [SecurityFilterChainRejectionTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/CommonLibrary/common-web/src/test/java/com/fooddelivery/common/security/SecurityFilterChainRejectionTest.java>)
- [GlobalJwtAuthFilterRevocationTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/filter/GlobalJwtAuthFilterRevocationTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Each enabled route has an expected owner and authorization policy.
- Unknown path/verb cannot fall through to a weaker route.
- Schema-only candidates are not reported as live endpoints.

- A cookie-only allowed actor reaches the guarded backend; public assets remain available during identity outage despite incidental credentials.

Required fault checks

- A missing route is denied instead of forwarded to a catch-all service.
- Configuration-source drift is detected before enabling a profile.

- Missing/forged cookies, conflicting credentials, untrusted peers and unlisted routes cannot reach protected work.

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
