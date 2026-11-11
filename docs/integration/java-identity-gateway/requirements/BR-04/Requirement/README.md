# BR-04 Requirement — CSRF and origin

## Outcome

A third-party site cannot use a user's cookie to mutate private Maps state or direct the browser to an attacker-controlled return URL.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D04, D05 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-04](../../GW-04/Requirement/README.md), [PM-03](../../PM-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Composition dependencies

Apply the [BR-03 requirement](../../BR-03/Requirement/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Step-by-step required flow

1. Match the configured public origin and hosting base.
2. Validate the opaque session and current actor.
3. Verify the session-bound CSRF proof for each cookie mutation.
4. Validate the local return path and CORS policy.
5. Forward the permitted operation under current resource authorization.

## Flow diagram

```mermaid
flowchart TD
  N1["Match the configured public origin and hosting base"]
  N2["Validate the opaque session and current actor"]
  N3["Verify the session-bound CSRF proof for each cookie mutation"]
  N4["Validate the local return path and CORS policy"]
  N5["Forward the permitted operation under current resource authorization"]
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

Every cookie-authenticated mutation needs session-bound CSRF and exact origin
validation. The current Go mutation guard checks configured PublicOrigin and
X-CSRF-Token. Preserve its properties during adaptation.

Return handling for missing/hostile Origin, absent/malformed CSRF, another
session's CSRF and credentialed preflight. Separate public wildcard asset CORS
from private credentialed CORS.

## Observable acceptance examples

- Missing, hostile or another session's CSRF proof denies mutation.
- Credentialed wildcard CORS is refused.
- Absolute, scheme-relative and encoded external return targets cannot escape the Maps base.

## Failure and recovery examples

- Unverifiable session/origin causes zero domain write effects.
- Gateway normalization cannot turn an invalid return into an allowed redirect.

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
