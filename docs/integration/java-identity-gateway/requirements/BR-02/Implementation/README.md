# BR-02 Implementation — Existing browser session projection

## Implementation target

The browser receives enough verified session state to display sign-in status and protect private views while credentials remain server-held.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J2, J3. Contract decisions
D02, D04 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [maps-v1.json](</Users/parthureddy/Documents/MapsService.nosync/contracts/openapi/maps-v1.json>) | Existing Maps wire contract and BrowserSession declaration |
| [Session.tsx](</Users/parthureddy/Documents/MapsService.nosync/apps/web/src/Session.tsx>) | Current Maps browser refresh/generation and cleanup behavior |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |
| [AuthController.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/controller/AuthController.java>) | Existing Java auth HTTP contract and challenge/session entry points |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Composition dependencies

Apply the [BR-05 implementation](../../BR-05/Implementation/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Preserve available/authenticated/mfa semantics and document conditional authenticated fields.
3. Update BrowserSession schema and generated TypeScript types for any agreed change.
4. Keep the browser subject/generation stable across safe refresh and distinct across account changes.
5. Add Java-to-Go-to-browser contract examples without live credentials.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## SOLID and design pattern application

A dedicated projection DTO follows interface segregation and avoids exposing internal account/credential fields to the UI.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [rest-and-dto-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/06_ApiAndIntegration/rest-and-dto-standards.md>)
- [contract-testing.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/09_Testing/contract-testing.md>)
- [token-renewal-and-long-lived-connections-2026-10-05.md](</Users/parthureddy/Documents/Food Delivery.nosync/CommonMistakesDocumentation/Frontend/token-renewal-and-long-lived-connections-2026-10-05.md>)

The linked practices are evaluated in their service context. Apply scoped
configuration and tests rather than assuming a historical example proves the
new Maps profile. Inspect shared artifacts as well as current source.

## Focused verification and reuse

Inspect these existing test bodies first. Their names identify reuse candidates,
and the owner's returned run establishes which assertions actually pass.

- [AuthServiceTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/test/java/com/fooddelivery/identity/service/AuthServiceTest.java>)
- [PersonSessionVerifierTest.java](</Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway/src/test/java/com/fooddelivery/apigateway/security/PersonSessionVerifierTest.java>)

Run the existing test that owns the behavior and extend it for a distinct
missing contract/fault when appropriate. Generated contract tests and real
security-chain tests retain their separate purposes. The contract-test profile
disables some shared filters. Authentication claims require the actual runtime
chain and combined request path.

Required positive checks

- Anonymous available state remains distinguishable from identity unavailable.
- Authenticated state has verified subject, future expiry and session-bound CSRF.
- Invalid field types or expired projections keep private content hidden.

Required fault checks

- Malformed projections cannot be treated as signed-in state.
- An unavailable current check produces cleanup and a truthful message.

## Performance and capacity acceptance

Include session status traffic in identity demand and report anonymous, active and unavailable result cost separately.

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
