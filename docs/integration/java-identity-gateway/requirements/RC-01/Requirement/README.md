# RC-01 Requirement — Data recovery and security recovery

## Outcome

A successful data restore does not reopen protected Maps serving until current identity and resource security state are reconciled.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D09 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [RC-02](../../RC-02/Requirement/README.md), [RC-03](../../RC-03/Requirement/README.md), [RC-04](../../RC-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Restore a known point before later acknowledged security changes.
2. Start affected protected scopes closed.
3. Establish current Java identity and independently retained Maps security history.
4. Reconcile revocations, withdrawals, graph binding and derived state.
5. Open only the verified scope and retain independent immutable public serving.

## Flow diagram

```mermaid
flowchart TD
  N1["Restore a known point before later acknowledged security changes"]
  N2["Start affected protected scopes closed"]
  N3["Establish current Java identity and independently retained Maps security history"]
  N4["Reconcile revocations, withdrawals, graph binding and derived state"]
  N5["Open only the verified scope and retain independent immutable public serving"]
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

A point-in-time database restore can legitimately omit later acknowledged
security changes within the RPO window. Data restore success does not authorize
protected serving. Start every restored protected scope closed.

Maps already has opt-in recovery-fence and physical fixture evidence for a lost
area grant, public-area publication withdrawal, routing-control withdrawal and
review-required road graph binding. These use fixed principals. The Java owner
must supply the real identity/session/key side of the combined drill.

| Owner | Recovery responsibility |
| --- | --- |
| Java identity | Establish current authoritative account/session/credential state beyond the restored point, or explicitly report an unprovable gap |
| Java gateway | Deny old credentials, honor closed protected scope and authenticate recovery-era internal requests |
| Maps domains | Reconcile resource grants, authorization epochs, publication/control withdrawals, graph bindings and current projections |
| Shared deployment | Invalidate affected cache/job responses, verify every serving instance and retain independent public immutable serving |
| Explicit administrator/operator | Approve only the verified resource scopes allowed by the adopted unknown-history policy |

### Relay recovery

A restored Maps browser-relay record cannot by itself establish a current Java
session. Resolve current Java authority before reopening it, and invalidate
unprovable relay state. Define how recovery generation reaches every adapter,
gateway instance, cached projection and queued result. Record old and fresh
client observations separately.

## Observable acceptance examples

- A restored stale grant or withdrawn publication cannot leak before reconciliation.
- Public immutable assets retain only their verified independent scope.
- Reconciliation is repeatable and opens only the intended protected scope.

## Failure and recovery examples

- Failed or missing identity authority keeps affected scopes closed.
- A stale worker/cache response cannot publish under an earlier generation.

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
