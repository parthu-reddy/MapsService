# GW-02 Requirement — Header sanitation and alternate paths

## Outcome

External callers cannot spoof a Maps identity or bypass current verification through headers, URL credentials or alternate paths.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D03, D05 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-05](../../ID-05/Requirement/README.md), [GW-04](../../GW-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Composition dependencies

Apply the [GW-01 requirement](../../GW-01/Requirement/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Step-by-step required flow

1. Receive the untrusted external request.
2. Normalize and classify its exact path and verb.
3. Remove reserved identity/session/signature/fingerprint inputs.
4. Run the selected Maps credential and current-state policy.
5. Forward only the agreed verified internal representation.

## Flow diagram

```mermaid
flowchart TD
  N1["Receive the untrusted external request"]
  N2["Normalize and classify its exact path and verb"]
  N3["Remove reserved identity/session/signature/fingerprint inputs"]
  N4["Run the selected Maps credential and current-state policy"]
  N5["Forward only the agreed verified internal representation"]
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

List all reserved identity/signature/session/fingerprint headers, including
the existing X-User-Id, X-User-Roles, X-User-Phone, X-Session-Id,
X-Issued-At, X-Identity-Signature and X-Client-Fingerprint.

Strip externally supplied values before routing decisions and replace only with
verified internal data. Define mixed-case, duplicate, comma-joined, missing and
oversized handling. Define the same policy at ingress and direct Go entry.

On Maps paths, a supplied legacy internal signature cannot skip current Maps
validation. Reject credential-bearing query parameters. Do not log their
values. Keep other applications' behavior under their compatibility contract.

Test route priority, unknown path/verb, repeated/encoded separators, encoded
dot segments and conflicting identity mechanisms. Requests must not fall
through to a more permissive route. Return canonicalization rules shared by
any signed request binding and actual forwarding.

## Observable acceptance examples

- Copied legacy HMAC headers from an external request cannot authorize Maps.
- Query credentials are rejected without exposing their values.
- Encoded routes, duplicates and conflicting credential mechanisms cannot bypass the selected policy.

## Failure and recovery examples

- Malformed routing/security input is refused before backend domain work.
- An unknown authenticated peer still lacks the right to invoke protected operations.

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
