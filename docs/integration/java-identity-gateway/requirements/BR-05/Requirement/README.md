# BR-05 Requirement — Current lifecycle

## Outcome

Login, refresh, logout, revocation and account disable converge on one current person-session state across the enabled deployment.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D04 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [FL-01](../../FL-01/Requirement/README.md), [FL-02](../../FL-02/Requirement/README.md), [BR-06](../../BR-06/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Observe expiry or request an explicit lifecycle transition.
2. On sign-out record intent and clear private work.
3. Invalidate the bound local relay without requiring Java availability.
4. Confirm Java revoke or retain explicit bounded reconciliation.
5. Reject late refresh and reopen only after deliberate sign-in.

## Flow diagram

```mermaid
flowchart TD
  N1["Observe expiry or request an explicit lifecycle transition"]
  N2["On sign-out record intent and clear private work"]
  N3["Invalidate the bound local relay without requiring Java availability"]
  N4["Confirm Java revoke or retain explicit bounded reconciliation"]
  N5["Reject late refresh and reopen only after deliberate sign-in"]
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

For every case, identify the method, transition, persistence, propagation bound,
response and test.

| Case | Required property |
| --- | --- |
| Token/absolute session expiry | Denial at the documented time boundary |
| Refresh | Same actor/current session, bounded absolute lifetime |
| Logout one | That session unusable across instances |
| Logout all | All affected credentials denied within the defined bound |
| Remote revoke, disable or suspension | Previously valid clients lose private access |
| Entitlement changes | Current rules checked without self-granting Maps permission |
| Account swap | Old pending work/results cannot reach the new actor |
| Identity/Redis/database failure | Protected work unavailable, public browsing independent |
| Restart | Persistence/invalidation explicit, no stale-cache revival |

### Logout state machine and failure handling

An explicit sign-out keeps private UI closed until a deliberate new sign-in.
Periodic polls, visibility changes and delayed refresh cannot undo that intent.
Distinguish local private-state clearing, server relay invalidation and confirmed
Java person-session revocation. A failed network response proves none of the
remote transitions by itself.

Local relay invalidation must remain possible during a Java outage, using the
existing relay binding, exact Origin and session-bound CSRF. Confirmed removal
must survive replica change under the selected store model. Other sessions are
revoked only by the explicit logout-all operation.

## Observable acceptance examples

- Refresh cannot extend the absolute lifetime or revive a revoked session.
- Logout on one instance denies the old credential on another within the agreed bound.
- Surviving Maps grants cannot authorize a disabled Java identity.

- Local relay invalidation succeeds under the selected store model while Java is unavailable; local and upstream acknowledgements stay distinct.

## Failure and recovery examples

- Missing person-session data denies access.
- Redis/database outage cannot turn absence of revocation into proof of active status.

- Lost logout requests/responses, reload, periodic polling and late refresh cannot undo explicit sign-out intent.

## Performance and capacity acceptance

Measure login/refresh/revoke contention and expiry bursts while preserving the same person session and absolute lifetime.

[Detailed performance requirements](../../GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md).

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
