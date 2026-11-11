# FL-02 Requirement — Rotation and replicas

## Outcome

Key rotation, certificate expiry, restarts and multiple replicas preserve current revocation and compatible verification.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J2, J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D03, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-04](../../ID-04/Requirement/README.md), [RC-01](../../RC-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Run the selected credential contract on identified replicas.
2. Introduce the next verifier/signing or service-certificate generation.
3. Check allowed overlap and unknown/revoked material.
4. Restart instances and revoke an active session.
5. Confirm all instances enforce the documented current-state and rotation bounds.

## Flow diagram

```mermaid
flowchart TD
  N1["Run the selected credential contract on identified replicas"]
  N2["Introduce the next verifier/signing or service-certificate generation"]
  N3["Check allowed overlap and unknown/revoked material"]
  N4["Restart instances and revoke an active session"]
  N5["Confirm all instances enforce the documented current-state and rotation bounds"]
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

Return signing/verifier key rollout order, allowed overlap, forced revocation,
verification cache bounds and behavior on mixed versions. Include restarted
gateway and identity replicas, unknown key, corrupt configuration and expired
service certificates. Keep ordinary Food Delivery compatibility in its own scope.

Document how multiple gateway/Go instances see current logout, disable and
revoke state. One healthy process cannot stand in for a distributed propagation
test. Return exact maximum stale-acceptance interval and measured evidence.

## Observable acceptance examples

- An old revoked credential remains denied after a replica restart.
- Only documented overlap keys are accepted.
- The same current user cannot regain private access through a stale instance.

## Failure and recovery examples

- Missing trust material keeps protected readiness closed.
- Certificate/key-source failure cannot bypass verification.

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
