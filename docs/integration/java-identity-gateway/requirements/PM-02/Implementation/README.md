# PM-02 Implementation — Privileged authentication and approval

## Implementation target

A privileged action requires both current Maps permission and the agreed verified authentication strength.

Use the behavior and acceptance examples in the
[Requirement document](../Requirement/README.md). Work belongs to delivery
batches J1, J4. Contract decisions
D07 determine the supported implementation.

## Current code to inspect and reuse

| Existing source | Relevant responsibility |
| --- | --- |
| [access.go](</Users/parthureddy/Documents/MapsService.nosync/internal/access/access.go>) | Current Maps actor/resource authorization interface and transaction boundary |
| [AuthService.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/service/AuthService.java>) | Existing Java credential/session application service and token claims |
| [AuthController.java](</Users/parthureddy/Documents/Food Delivery.nosync/IdentityService/src/main/java/com/fooddelivery/identity/controller/AuthController.java>) | Existing Java auth HTTP contract and challenge/session entry points |
| [principal.go](</Users/parthureddy/Documents/MapsService.nosync/internal/identity/principal.go>) | Existing opaque trusted Go principal conversion boundary |

These sources are actual locations recorded in the source inventory. Inspect the current
bodies and dependency graph before editing. The plan proposes adaptation points
and does not declare that a new Maps Java API or class already exists.

## Ordered implementation plan

1. Compare current source, effective configuration and existing test behavior
   with the requirement. Report any completed or unavailable capability in the
   response form before adding another implementation.
2. Freeze the current Maps action matrix, including MFA for every publisher mutation, while retaining separate ordinary editor capability.
3. Have Java supply verified factors, challenge time/freshness and session binding; never infer MFA from ADMIN purpose or role names.
4. Cap privileged principal lifetime at verified challenge freshness and all ordinary identity bounds without renewing strength during token refresh.
5. Test every action under grant loss, weak/stale/replayed/other-session challenge and expiry during waiting or exact-command retry.
6. Run the affected existing tests and distinct missing checks below against the
   actual chosen profile. Retain first failures, exact artifacts and limits.
7. Return the implemented contract/configuration diff, compatibility evidence
   and ready capability for the next owner. Reconcile the original assertions
   only after their complete required scope is observed.

## Publisher policy and challenge freshness

[access.go](../../../../../../internal/access/access.go) rejects a publisher
without MFA before its mutation switch; [access_test.go](../../../../../../internal/access/access_test.go)
includes weak-publisher refusal. The historical BFF can also reject a configured
privileged subject without its OIDC MFA combination. Java ADMIN purpose is not a
replacement for either policy. Keep the ordinary-editor delivery separate from
publisher delivery, with exact allowed/denied actions returned under D07.

The current access.Identity interface exposes only an MFA boolean and expiry.
Use Java-verified challenge time, factor/strength, bound session and expiry in the
adapter. For a principal carrying privileged strength, cap its validity at the
agreed challenge-freshness deadline as well as all ordinary identity bounds.
Do not keep mfa=true until the longer access-token expiry after its challenge has
aged out. A later ordinary decision can return mfa=false where policy permits;
this does not grant a publisher write that the current Go rules prohibit.

If ordinary editing by a publisher without step-up is desired later, treat it as
an explicit Maps authorization-policy change with original requirement review,
not a side effect of Java adaptation. Preserve read/export behavior under their
existing grants and test create/edit/grant/revoke/publish/withdraw independently.
Use fixed clocks to cross the challenge-freshness boundary while a mutation
waits. Refresh, actor swap and another session must not renew challenge age.

## SOLID and design pattern application

Composed policy checks use explicit inputs for identity strength and resource authority. A small policy object is justified where the current action matrix already varies.

Follow the [shared engineering/security baseline](../../../12-ENGINEERING-AND-SECURITY-BASELINE.md)
for the remaining SOLID principles. Select the smallest readable change.
Add a seam or abstraction for a real transport, policy or test boundary.
Use compatible existing Java services and typed DTO conventions at the owning
layer. Preserve Java/Go service and data ownership.

## Practices and observed lessons used

- [security-standards.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/07_Security/security-standards.md>)
- [time-and-timezones.md](</Users/parthureddy/Documents/Food Delivery.nosync/CodingPracticesAcrossAllServices/03_Architecture/time-and-timezones.md>)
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

- Current publisher permission with insufficient strength is denied.
- Strong authentication without a Maps grant is denied.
- Another actor's step-up or a stale challenge cannot authorize publish/withdraw.

- A weak publisher is refused create/edit as well as publish/withdraw under current policy; a separate ordinary editor retains its permitted actions.

Required fault checks

- Missing policy/strength leaves the privileged scope inactive.
- Dependency failure cannot silently reduce the required challenge.

- Challenge expiry during queue/commit and token refresh cannot leave stale mfa=true authority valid.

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
