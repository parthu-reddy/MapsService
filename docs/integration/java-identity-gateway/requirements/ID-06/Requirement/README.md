# ID-06 Requirement — Results and failures

## Outcome

Clients can distinguish inactive identity, denied scope, malformed contract, overload and unavailable dependencies safely.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D06 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-05](../../GW-05/Requirement/README.md), [EV-04](../../EV-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Receive the actual verifier or dependency outcome.
2. Classify it into an agreed finite result type.
3. Map that result to the specified HTTP status and bounded envelope.
4. Preserve safe correlation and retry semantics.
5. Let Maps hide private state or continue only for a verified active result.

## Flow diagram

```mermaid
flowchart TD
  N1["Receive the actual verifier or dependency outcome"]
  N2["Classify it into an agreed finite result type"]
  N3["Map that result to the specified HTTP status and bounded envelope"]
  N4["Preserve safe correlation and retry semantics"]
  N5["Let Maps hide private state or continue only for a verified active result"]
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

Distinguish inactive credentials, unavailable dependencies, insufficient
privileged strength, malformed requests and unsupported versions. Return HTTP
status, finite code, schema and retry guidance. Failed current checks cannot
fall back to stale positive state or anonymous authority for protected work.

Supply non-secret examples for valid, revoked, disabled, expired, wrong-audience,
unknown-key, stale-result, nonce-mismatch and unavailable responses.

## Observable acceptance examples

- An unavailable account lookup produces the agreed unavailable result rather than active=false success.
- A malformed validation result cannot construct a principal.
- The response exposes only the approved finite fields and safe correlation.

## Failure and recovery examples

- Unexpected failures use a generic bounded error projection.
- Repeated failure does not trigger an unbounded retry or log flood.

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
