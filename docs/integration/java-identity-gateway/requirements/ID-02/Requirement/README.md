# ID-02 Requirement — One versioned validation contract

## Outcome

Java and Go agree on one versioned identity contract whose meaning is testable before either side is enabled.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D02, D03 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-03](../../ID-03/Requirement/README.md), [ID-06](../../ID-06/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Inventory supported Java validation mechanisms.
2. Compare each mechanism with audience, freshness and current-session outcomes.
3. Select the smallest compatible mechanism with both owners.
4. Freeze versioned schema, failures and request binding.
5. Generate or implement the consumers and verify the same examples on both sides.

## Flow diagram

```mermaid
flowchart TD
  N1["Inventory supported Java validation mechanisms"]
  N2["Compare each mechanism with audience, freshness and current-session outcomes"]
  N3["Select the smallest compatible mechanism with both owners"]
  N4["Freeze versioned schema, failures and request binding"]
  N5["Generate or implement the consumers and verify the same examples on both sides"]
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

Choose a practical contract supported by existing Java code.

| Option | Java deliverable | Maps follow-through |
| --- | --- | --- |
| Authenticated current-validation endpoint, preferred starting proposal | Schema, service authentication, credential transport, current checks, bounds and errors | Server-held credential call and strict verified-principal conversion |
| Gateway-signed downstream assertion | Format, issuer/audience, request binding, freshness, replay policy, keys and current-check proof | Authenticate transport and verify assertion before principal construction |
| Direct scoped JWT plus current check | Issuer/audience/key/algorithm profile and current session/account/revocation mechanism | Verify token and current authority under the agreed deadline |

JWT expiry alone cannot establish current session/account state. A
browser-supplied identity object cannot establish authority.

## Observable acceptance examples

- One approved version is accepted by both parsers.
- Unknown versions and incompatible security fields fail according to the agreed rules.
- An alternative design shows equivalent current-account and session checks before adoption.

## Failure and recovery examples

- Contract disagreement blocks only the dependent adapter activation.
- Malformed success cannot become an authenticated session.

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
