# ID-05 Requirement — Authenticate internal boundaries

## Outcome

Only authorized gateway and adapter peers may invoke internal Maps and validation operations.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D03, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-02](../../GW-02/Requirement/README.md), [MC-01](../../MC-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Identify the incoming service peer at the transport boundary.
2. Verify peer credentials and endpoint permission.
3. Authenticate the user separately where the operation needs one.
4. Forward only the agreed verified principal representation.
5. Reject direct backend clients and unrelated service identities.

## Flow diagram

```mermaid
flowchart TD
  N1["Identify the incoming service peer at the transport boundary"]
  N2["Verify peer credentials and endpoint permission"]
  N3["Authenticate the user separately where the operation needs one"]
  N4["Forward only the agreed verified principal representation"]
  N5["Reject direct backend clients and unrelated service identities"]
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

Specify gateway-to-Go and Go-to-IdentityService authentication independently.
Mutual TLS with scoped certificates is proposed. An equivalent existing mechanism
can be returned with its threat model and tests.

List peer identities, trust roots, certificate/key file roles, rotation, expiry,
hostname checks, authorization and startup failures. Network location alone
does not authenticate a caller. Explain rejection of a direct backend client
and another service with unrelated credentials.

## Observable acceptance examples

- An external request with copied identity headers is denied.
- An authenticated service with the wrong scope cannot call Maps validation.
- Valid calling-service identity never auto-grants user resource permission.

## Failure and recovery examples

- Expired or unknown peer credentials deny the request.
- Unavailable peer trust configuration exposes no protected backend.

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
