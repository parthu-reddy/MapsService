# BR-01 Requirement — Adapter owner and namespace

## Outcome

Each sign-in/session URL has one agreed owner at root and subpath hosting, and routes reach the intended adapter.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D04, D05 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-01](../../GW-01/Requirement/README.md), [GW-02](../../GW-02/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. List current Java and Maps auth/session routes.
2. Choose browser-adapter ownership with the Java agent.
3. Agree the final namespace and exact verb/path rewrites.
4. Route login, callback where applicable, session and logout.
5. Verify the route at root and /maps-service/.

## Flow diagram

```mermaid
flowchart TD
  N1["List current Java and Maps auth/session routes"]
  N2["Choose browser-adapter ownership with the Java agent"]
  N3["Agree the final namespace and exact verb/path rewrites"]
  N4["Route login, callback where applicable, session and logout"]
  N5["Verify the route at root and /maps-service/"]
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

Maps currently calls {base}api/v1/auth/session and
{base}api/v1/auth/logout. Its historical login/callback contract uses the same
/api/v1/auth/* namespace used by Java IdentityService.

The proposal is {base}api/v1/maps-session/* for the browser adapter, with
Java auth behind the server-side boundary. Return route ownership before either
agent changes paths. The Go adapter can reuse its existing opaque browser
session machinery as a credential relay. Java owns actual account, token and
person-session authority. If Java owns the browser adapter, supply its complete
cookie/schema/CSRF/current-check contract.

## Observable acceptance examples

- Every session route resolves to one intended owner.
- Encoded or alternate paths cannot reach a weaker authentication rule.
- Root and subpath flows return to the correct public base.

## Failure and recovery examples

- An unknown route receives a finite refusal.
- A missing adapter route cannot fall through into an unrelated auth controller.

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
