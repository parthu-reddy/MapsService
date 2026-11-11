# PM-03 Requirement — Audit consistency

## Outcome

Each authorized mutation commits one consistent resource revision, durable receipt and audit/outbox effect under the same current actor.

Owner coordination is Maps browser/domain owner, with the Java identity/gateway owner supplying the verified current actor and transport.
Delivery batches are M1, J3, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D06 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-06](../../BR-06/Requirement/README.md), [GW-05](../../GW-05/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Resolve current actor and exact command key/body/precondition.
2. Acquire the domain's current authority and resource state.
3. Authorize and execute the mutation transaction.
4. Commit revision, receipt and audit/outbox together.
5. Return or replay the same authorized receipt after a lost reply.

## Flow diagram

```mermaid
flowchart TD
  N1["Resolve current actor and exact command key/body/precondition"]
  N2["Acquire the domain's current authority and resource state"]
  N3["Authorize and execute the mutation transaction"]
  N4["Commit revision, receipt and audit/outbox together"]
  N5["Return or replay the same authorized receipt after a lost reply"]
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

The Maps domain transaction owns keyed mutations, locked current grants,
immutable revisions, receipts and outbox/audit. Supply the authenticated identity
without transforming exact keys or preconditions. A Java denial or unavailable
verification before a mutation must produce zero unauthorized domain effects.

On connection loss after a possible commit, expose uncertainty rather than
inventing failure or replaying under another actor. Maps checks current
authority and receipt identity before recovering the exact command.

The shared Redis duplicate guard does not store the domain receipt and is
keyed by application/key rather than the complete Maps command. Preserve the
transactional actor/body/precondition binding in Maps. Verify changed-body and
changed-actor retries, concurrent requests and lost replies against the
actual adapter path.

## Observable acceptance examples

- Concurrent identical commands create one acknowledged mutation.
- Changed actor, body or precondition cannot replay another command's receipt.
- A denied or rolled-back operation has no unauthorized persisted effect.

## Failure and recovery examples

- Post-commit disconnect is reported/recovered as an uncertain outcome.
- Audit/outbox failure cannot leave a falsely acknowledged partial domain mutation.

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
