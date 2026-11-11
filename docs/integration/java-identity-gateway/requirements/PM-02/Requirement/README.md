# PM-02 Requirement — Privileged authentication and approval

## Outcome

A privileged action requires both current Maps permission and the agreed verified authentication strength.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D07 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-07](../../BR-07/Requirement/README.md), [RC-03](../../RC-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Validate current actor and actual Maps action policy.
2. Verify Java challenge factors, session binding and freshness.
3. Cap principal lifetime at challenge and ordinary expiry.
4. Check current resource permission for the requested action.
5. Commit only while the required authority remains valid.

## Flow diagram

```mermaid
flowchart TD
  N1["Validate current actor and actual Maps action policy"]
  N2["Verify Java challenge factors, session binding and freshness"]
  N3["Cap principal lifetime at challenge and ordinary expiry"]
  N4["Check current resource permission for the requested action"]
  N5["Commit only while the required authority remains valid"]
  N1 --> N2
  N2 --> N3
  N3 --> G{"Required conditions verified"}
  G -->|Yes| N4
  N4 --> N5
  G -->|No or unavailable| R["Refuse the dependent result and retain the exact remaining condition"]
```

The diagram is the required behavior flow. Exact protocol, component and
configuration choices are defined by the agreed contract.

## Detailed contract constraints

Return authentication strength, challenge time, factor semantics and freshness.
A boolean mfa projection must derive from verified semantics. Ownership or
publisher approval alone does not remove the authentication-strength requirement.

Publisher/operator/source-administration policy decisions remain explicit.
If only ordinary editor login is ready, report that scope and keep privileged
routes inactive. Include stale challenge, replay, swap and revoked-grant tests.

### Publisher policy and challenge freshness

Current Maps policy requires MFA for every publisher mutation, including ordinary
create/edit. Preserve this policy unless its owner explicitly adopts and tests an
operation-specific change. Ordinary editor
accounts can still be integrated separately.

A verified MFA boolean must also obey the agreed challenge freshness and session
binding. A refreshed access token does not itself establish a new challenge.
Expired or unknown privileged evidence must never reach a permitted mutation.

## Observable acceptance examples

- Current publisher permission with insufficient strength is denied.
- Strong authentication without a Maps grant is denied.
- Another actor's step-up or a stale challenge cannot authorize publish/withdraw.

- A weak publisher is refused create/edit as well as publish/withdraw under current policy; a separate ordinary editor retains its permitted actions.

## Failure and recovery examples

- Missing policy/strength leaves the privileged scope inactive.
- Dependency failure cannot silently reduce the required challenge.

- Challenge expiry during queue/commit and token refresh cannot leave stale mfa=true authority valid.

## Result the other agent must return

State existing_verified, existing_unverified, can_implement,
supported_with_constraints, cannot_support, needs_decision or not_applicable.
Give the exact reason, current source/test evidence, supported alternative and
the affected acceptance example for any limitation.

Link actual non-secret schemas, time/error rules and passed/failed/blocked
results. The [Java response form](../../../09-JAVA-AGENT-RESPONSE.md) contains
this stable ID and the associated decision rows.

[Implementation plan](../Implementation/README.md) ·
[Requirement index](../../README.md)
