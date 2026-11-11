# BR-02 Requirement — Existing browser session projection

## Outcome

The browser receives enough verified session state to display sign-in status and protect private views while credentials remain server-held.

Owner coordination is Maps browser/domain owner, with the Java identity/gateway owner supplying the verified current actor and transport.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D02, D04 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-05](../../BR-05/Requirement/README.md), [BR-06](../../BR-06/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Composition dependencies

Apply the [BR-05 requirement](../../BR-05/Requirement/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Step-by-step required flow

1. Read the opaque browser relay cookie.
2. Resolve current Java authority through the selected contract.
3. Create the agreed minimal browser session projection.
4. Verify the projection in SessionController.
5. Recheck registered resource scopes before reopening private content.

## Flow diagram

```mermaid
flowchart TD
  N1["Read the opaque browser relay cookie"]
  N2["Resolve current Java authority through the selected contract"]
  N3["Create the agreed minimal browser session projection"]
  N4["Verify the projection in SessionController"]
  N5["Recheck registered resource scopes before reopening private content"]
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

The current BrowserSession schema requires boolean available, authenticated and
mfa. Authenticated responses include subject, UTC expires_at and session-bound
csrf. The existing CSRF schema length is 43 characters. The browser checks
availability, nonempty subject/CSRF and future expiry before reopening private
content. An anonymous available projection is shown below.

    {
      "available": true,
      "authenticated": false,
      "mfa": false
    }

Return the agreed authenticated schema. Keep credentials and internal session IDs
out of unnecessary browser fields. Define account/session generation changes and
preserve authority isolation in the projected subject.

## Observable acceptance examples

- Anonymous available state remains distinguishable from identity unavailable.
- Authenticated state has verified subject, future expiry and session-bound CSRF.
- Invalid field types or expired projections keep private content hidden.

## Failure and recovery examples

- Malformed projections cannot be treated as signed-in state.
- An unavailable current check produces cleanup and a truthful message.

## Performance and capacity acceptance

Include session status traffic in identity demand and report anonymous, active and unavailable result cost separately.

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
