# BR-07 Requirement — Privileged sessions

## Outcome

Publisher/operator browser sessions carry verifiable authentication strength and freshness before privileged Maps actions are enabled.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D07 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [PM-02](../../PM-02/Requirement/README.md), [ID-04](../../ID-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Composition dependencies

Apply the [PM-02 requirement](../../PM-02/Requirement/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Step-by-step required flow

1. Authenticate an ordinary current person session.
2. Check whether the requested action requires step-up.
3. Perform the existing supported additional challenge.
4. Bind verified strength/time to the same actor and session.
5. Recheck current Maps role/grant and strength at the privileged action.

## Flow diagram

```mermaid
flowchart TD
  N1["Authenticate an ordinary current person session"]
  N2["Check whether the requested action requires step-up"]
  N3["Perform the existing supported additional challenge"]
  N4["Bind verified strength/time to the same actor and session"]
  N5["Recheck current Maps role/grant and strength at the privileged action"]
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

The Java ADMIN OTP purpose does not establish an agreed Maps MFA meaning.
Return factors, strength evidence, freshness, session binding, step-up renewal
and failures. Privileged actions need both Maps permission and sufficient
authentication strength. Return ordinary editor capability separately.

## Observable acceptance examples

- ADMIN role or OTP-purpose text alone cannot satisfy an undefined MFA policy.
- Stale, replayed or another session's challenge is refused.
- Ordinary editor paths retain their valid scope when privileged capability is unavailable.

## Failure and recovery examples

- Missing strength evidence denies the privileged action.
- Challenge-service failure cannot downgrade the required authentication.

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
