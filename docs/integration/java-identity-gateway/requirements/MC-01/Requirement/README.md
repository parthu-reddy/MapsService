# MC-01 Requirement — Independent and machine clients

## Outcome

Independent human clients and machine/service clients have explicit audiences, lifetimes, scopes and revocation behavior.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J4.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D08, D03 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [MC-02](../../MC-02/Requirement/README.md), [ID-05](../../ID-05/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Authenticate the supported independent client or worker.
2. Resolve current scoped delegation for the initiating actor.
3. Check job, resource and recovery authority without nested pool waits.
4. Execute bounded work under current transaction and expiry rules.
5. Reauthorize the current downloader and result epoch.

## Flow diagram

```mermaid
flowchart TD
  N1["Authenticate the supported independent client or worker"]
  N2["Resolve current scoped delegation for the initiating actor"]
  N3["Check job, resource and recovery authority without nested pool waits"]
  N4["Execute bounded work under current transaction and expiry rules"]
  N5["Reauthorize the current downloader and result epoch"]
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

Original quota, independent-client and recovery procedures require a defined
identity for enabled non-browser protected requests. State which categories the
existing identity stack supports.

| Category | Return needed |
| --- | --- |
| Human client outside the browser | Credential transport, audience, session/account checks, expiry/revoke and permission mapping |
| Service or operator client | Identity kind, credential issue/rotation/revoke authority, application audience and explicit allowed operations |
| Public client | Anonymous quotas with no client-asserted user identity |

Do not silently map every service key to a full human editor. Return whether the
existing system can issue scoped credentials, validate service accounts or
supply an equivalent existing service-authenticated path. An unsupported machine
mode remains a separately tracked original variant.

### Current job delegation and client migration

A persisted job's old issuer/subject/MFA/expiry is attribution, not proof of a
current Java session at execution. Enabled jobs need explicit delegation scope,
current authority at execution and current user/resource authorization at result
retrieval. A worker's SERVICE identity cannot replace the initiating user.

Identify the existing Maps-local machine credential path and its migration or
fenced fixture-only status. Do not enable parallel unrestricted credential issuers
when adopting the existing Java authority. Queue, execution and download each
have explicit identity, cancellation and recovery rules.

## Observable acceptance examples

- A client with route-only scope cannot export private area data.
- Revoked/expired or wrong-audience client credentials are denied.
- Public quota classification cannot be selected with an asserted user header.

- One-connection execution progresses under the chosen transaction protocol, with current delegated user and worker scope checked independently.

## Failure and recovery examples

- Unknown client mode does not receive broad fallback scope.
- Unavailable current client authority fails the protected request.

- Old queued jobs after revoke/PITR, unavailable current delegation and failed quota/job commit cannot publish unauthorized results.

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
