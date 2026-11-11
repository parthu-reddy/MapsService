# PM-01 Requirement — Authentication and Maps authorization

## Outcome

A current Java actor can access only the Maps resources and actions allowed by current Maps approvals and grants.

Owner coordination is Maps browser/domain owner, with the Java identity/gateway owner supplying the verified current actor and transport.
Delivery batches are M1, J3, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D02 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-01](../../ID-01/Requirement/README.md), [PM-03](../../PM-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Verify the actor through the agreed Java boundary.
2. Map stable authority/subject into the Go principal.
3. Load current Maps actor approval and resource ownership/grants.
4. Authorize the requested action at the transaction/projection boundary.
5. Return permitted data or masked denial with no unauthorized effects.

## Flow diagram

```mermaid
flowchart TD
  N1["Verify the actor through the agreed Java boundary"]
  N2["Map stable authority/subject into the Go principal"]
  N3["Load current Maps actor approval and resource ownership/grants"]
  N4["Authorize the requested action at the transaction/projection boundary"]
  N5["Return permitted data or masked denial with no unauthorized effects"]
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

Java establishes a current principal. Go Maps retains current editor/publisher
approval, ownership, per-resource read/edit/export/history/publish permissions
and atomic authorization at mutation/projection boundaries.

A valid Food Delivery ADMIN or another role never auto-creates a Maps editor,
publisher, operator, source admission or grant. Arbitrary role strings cannot
become database permissions. Return which external roles, if any, have a
specific reviewed purpose. Default transfer should contain minimal identity.

Provide deterministic isolated actors for combined tests.

| Actor | Maps expectation |
| --- | --- |
| Anonymous | Only declared public representations |
| Signed-in unapproved account | No protected editor action |
| Approved editor A | Its resources and explicit current grants |
| Approved editor B | No A-only data or pending commands |
| Explicit read-only grantee | Only granted actions |
| Former grantee | Current denial after revoke |
| Disabled/revoked/expired identity | No private access despite surviving Maps grants |
| Publisher with sufficient strength | Only explicitly permitted publish/withdraw actions |
| Privileged actor with insufficient strength | Privileged action denied |
| Owner/operator fixture | Explicit policy-limited recovery administration |

The Java owner supplies identities and lifecycle controls. Maps supplies its
domain approvals/grants. Mark unsupported actors and alternatives explicitly.

### Shared Java authorization patterns

Use the existing endpoint/resource-binding coverage helpers where compatible.
The strict current membership lookup is a useful failure pattern. The general
organisation policy has a distinct stale operational grace and ROLE_SERVICE
allowance. Maps current identity and per-resource grants follow their own
documented checks.

Record any required user-identity migration explicitly. Existing Food Delivery
membership or role strings cannot initialize Maps resource ownership without
a reviewed mapping and authorization procedure.

## Observable acceptance examples

- A valid Food Delivery ADMIN or SERVICE identity cannot self-grant Maps ownership.
- Editor B cannot view A's private area/route/metadata.
- Current revoke takes effect even when the browser holds a previously valid session.

## Failure and recovery examples

- Unknown resource and foreign protected resource follow the approved masking policy.
- Authority unavailable cannot reuse a stale positive resource decision.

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
