# RC-04 Requirement — Timing and forensic evidence

## Outcome

Recovery evidence distinguishes data loss and restore time from the time needed to make current security decisions safe.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D09, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [RC-01](../../RC-01/Requirement/README.md), [EV-03](../../EV-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Record incident time and the selected verified recovery point.
2. Measure acknowledged write loss and data-restore completion.
3. Keep protected serving fenced while security checks run.
4. Record reconciliation/reapproval and each scope's release time.
5. Compare actual observations with the adopted RPO/RTO and security policy.

## Flow diagram

```mermaid
flowchart TD
  N1["Record incident time and the selected verified recovery point"]
  N2["Measure acknowledged write loss and data-restore completion"]
  N3["Keep protected serving fenced while security checks run"]
  N4["Record reconciliation/reapproval and each scope's release time"]
  N5["Compare actual observations with the adopted RPO/RTO and security policy"]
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

Record incident time, selected recovery point, acknowledged lost writes, data
restore time and security reconciliation time separately. Retain before/replay/
after observations, history digests, exact scope decisions, denied old clients,
allowed fresh clients, worker/cache epochs and errors.

Recovery performance acceptance depends on the adopted environment and budgets.
Local identity integration alone does not supply a production RPO/RTO rating.
See [Maps recovery policy](../../../../../development/RECOVERY-SECURITY-FENCE.md).

## Observable acceptance examples

- Data-restore completion and security-ready times are independently recorded.
- Lost acknowledged writes and retained history identities are inspectable.
- A partial local drill cannot be reported as full environment recovery.

## Failure and recovery examples

- Missing timestamp or identity proof leaves the corresponding assertion unverified.
- Interrupted recovery retains forensic output and fenced scope.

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
