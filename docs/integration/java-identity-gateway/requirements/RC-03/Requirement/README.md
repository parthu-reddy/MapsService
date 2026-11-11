# RC-03 Requirement — Unknown history

## Outcome

An unresolved security-history gap requires explicit current administrator approval for verified resources, with all other scopes fenced.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D07, D09 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [PM-02](../../PM-02/Requirement/README.md), [RC-01](../../RC-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Detect that required current history is missing or unprovable.
2. Reject automatic fence removal.
3. Authenticate an authorized administrator with the required current strength.
4. Record explicit resource/scope approval and invalidate affected old credentials/results.
5. Verify only the approved scope before opening it.

## Flow diagram

```mermaid
flowchart TD
  N1["Detect that required current history is missing or unprovable"]
  N2["Reject automatic fence removal"]
  N3["Authenticate an authorized administrator with the required current strength"]
  N4["Record explicit resource/scope approval and invalidate affected old credentials/results"]
  N5["Verify only the approved scope before opening it"]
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

When required history is unavailable, automatic reopening fails. Define the
existing administrator authentication and approval interface that can establish
current authority independently of the restored stale state.

Return who may approve, required challenge, approval record, resource/scope
binding, credential invalidation, audit and cancellation behavior. A global
unchecked 'recovery complete' flag is insufficient. Unproved resources remain
fenced while independently verified scopes may reopen.

An existing administrator capability may satisfy this requirement. Report its
limits and the Maps-side actions it needs. Do not invent a second administrator
or identity database for the drill.

## Observable acceptance examples

- Restored administrator records alone cannot establish current approval authority.
- Approving one area scope leaves unrelated jobs/controls fenced.
- Repeated approval cannot revive an old generation.

## Failure and recovery examples

- Insufficient challenge or approval-service failure leaves the scope closed.
- Missing resource proof cannot be replaced by a global recovery-complete flag.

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
