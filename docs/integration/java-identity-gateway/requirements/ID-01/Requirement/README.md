# ID-01 Requirement — Stable actor identity

## Outcome

A person's Maps ownership stays attached to the same verified account across login, phone changes and session renewal.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D02 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-03](../../ID-03/Requirement/README.md), [PM-01](../../PM-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Receive a credential through the trusted adapter.
2. Resolve the configured authority and immutable user UUID.
3. Validate canonical subject format and current account ownership.
4. Construct the Go principal with the same authority and subject.
5. Use that principal for current Maps grants and return only the permitted resource.

## Flow diagram

```mermaid
flowchart TD
  N1["Receive a credential through the trusted adapter"]
  N2["Resolve the configured authority and immutable user UUID"]
  N3["Validate canonical subject format and current account ownership"]
  N4["Construct the Go principal with the same authority and subject"]
  N5["Use that principal for current Maps grants and return only the permitted resource"]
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

A Maps actor is a configured authority namespace plus an immutable subject.
The current Java UUID is a candidate if its immutability is confirmed. Define
case/UUID formatting, deletion/recreation and migration rules. Phone/email
changes must preserve the actor. Food Delivery roles confer no Maps grant.

Go consumes access.Identity.Authority() as issuer, subject, MFA result and
expiry. This trusted in-process interface does not authenticate JSON or headers.
The adapter constructs a principal only after successful current verification.

Return the authority and mapping rules. Historical provider identities need a
reviewed mapping or fresh grant approval. Explain account deletion and ID reuse.

## Observable acceptance examples

- A phone change and a fresh person session retain the same Maps owner.
- The same UUID under another authority cannot read the first authority's private area.
- A deleted/recreated account cannot silently inherit old grants.

## Failure and recovery examples

- Missing or malformed subject denies principal construction.
- Unavailable account lookup leaves private work unavailable.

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
