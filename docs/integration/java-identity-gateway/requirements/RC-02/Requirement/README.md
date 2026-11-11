# RC-02 Requirement — Identity evidence needed

## Outcome

Recovery can prove current session/account/key decisions beyond the restored database point from independently retained authoritative history.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D09 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [RC-01](../../RC-01/Requirement/README.md), [RC-03](../../RC-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Identify security events acknowledged after the selected restore point.
2. Locate each owner's independent retained history.
3. Verify source identity, integrity, ordering and continuity through the incident.
4. Replay applicable changes idempotently against restored state.
5. Compare old/fresh credential and resource decisions before release.

## Flow diagram

```mermaid
flowchart TD
  N1["Identify security events acknowledged after the selected restore point"]
  N2["Locate each owner's independent retained history"]
  N3["Verify source identity, integrity, ordering and continuity through the incident"]
  N4["Replay applicable changes idempotently against restored state"]
  N5["Compare old/fresh credential and resource decisions before release"]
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

Identify independent durable sources for post-restore session revocation,
account disable, key retirement and relevant entitlement changes. State their
storage, ordering, integrity, replay/idempotency and retention guarantees.
Return how recovery verifies continuity through the incident time.

Demonstrate that old browser sessions and scoped client credentials fail before
the fence opens. Include warm private cache entries and queued work accepted
under an earlier epoch. Their late output must not publish stale authority.

The Java owner owns identity history. Maps owns domain grant/publication/control
history. The integration must combine them before reopening a dependent scope.

## Observable acceptance examples

- The retained history digest and scope match the restored record.
- Repeated replay creates no duplicate state transition.
- A missing required segment is visible and prevents automatic reopening.

## Failure and recovery examples

- Corrupt, stale or wrong-scope history is rejected.
- History-service outage cannot infer safety from absent restored rows.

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
