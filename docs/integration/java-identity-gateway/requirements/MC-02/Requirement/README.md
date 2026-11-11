# MC-02 Requirement — Quota and identity propagation

## Outcome

Per-operation abuse limits use verified stable client identity and cannot be bypassed through options, paths or connections.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D08, D06 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-05](../../GW-05/Requirement/README.md), [GW-01](../../GW-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Classify the canonical operation and apply pre-auth admission.
2. Resolve verified actor or client at its owning boundary.
3. Select one intended quota group across hosting aliases.
4. Apply total rate, cost, in-flight and cancellation limits.
5. Return admitted work or bounded overload without bypass.

## Flow diagram

```mermaid
flowchart TD
  N1["Classify the canonical operation and apply pre-auth admission"]
  N2["Resolve verified actor or client at its owning boundary"]
  N3["Select one intended quota group across hosting aliases"]
  N4["Apply total rate, cost, in-flight and cancellation limits"]
  N5["Return admitted work or bounded overload without bypass"]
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

Gateway and Go need a stable, verified subject/client/scope representation for
per-endpoint limits. Define spoofing resistance, credential rotation identity,
multi-session behavior, client IP trust and distributed limit ownership.

Test route calculation, matrix, trace, isochrone, exports and any enabled jobs.
Request options, alternate URL forms, browser headers and additional connections
must not bypass limits. Return observed 429 semantics, retry hints, maximum
in-flight work and cancellation. No identity value becomes a metric label.

### Canonical quota identity and aliases

Quota identity is a verified actor/client plus a canonical operation group.
Root and /maps-service/ aliases of the same operation share its intended budget;
distinct operations keep separately declared budgets. Token rotation, another
session, query options or a physical gateway route ID cannot create extra allowance.

The Go-owned cookie design has no verified human at gateway ingress. Enforce
coarse pre-auth admission there and actor limits after current Go validation.
Missing actor identity must not silently disable either layer. Record distributed
state and limiter-failure behavior for every enabled class.

## Observable acceptance examples

- Distinct operations have separate buckets; root/subpath aliases of one operation share its intended allowance.
- Changing option aliases or opening connections cannot create a new unlimited identity.
- Client-written X-Forwarded-For cannot choose the anonymous bucket.

- Two aliases and sessions share the intended actor/operation allowance while unrelated operations retain separate budgets.

## Failure and recovery examples

- Limiter dependency failure follows the documented bounded policy.
- Overload prevents unbounded downstream work and logs no client-specific metric label.

- Credential rotation, options, connections, untrusted forwarding headers and another replica cannot create extra allowance.

## Performance and capacity acceptance

Measure actual per-client/route admission, concurrent work and recovery rather than treating a configured request rate as sustainable capacity.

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
