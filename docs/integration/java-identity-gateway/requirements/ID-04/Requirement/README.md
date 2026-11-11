# ID-04 Requirement — Cryptographic and time rules

## Outcome

Credentials and assertions are accepted only for the agreed issuer, audience, key, algorithm and time window.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D03 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [FL-02](../../FL-02/Requirement/README.md), [BR-07](../../BR-07/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Composition dependencies

Apply the [ID-03 requirement](../../ID-03/Requirement/README.md) as part of this boundary.
Its lifecycle, freshness and authentication-ownership constraints are prerequisites
to the ordered steps and acceptance below.

## Step-by-step required flow

1. Load trusted verifier configuration and authenticated key material.
2. Check allowed algorithm and trusted issuer/audience context.
3. Verify signature, subject/session shape and time boundaries.
4. Apply key rotation and emergency revocation policy.
5. Release a bounded principal only after all checks succeed.

## Flow diagram

```mermaid
flowchart TD
  N1["Load trusted verifier configuration and authenticated key material"]
  N2["Check allowed algorithm and trusted issuer/audience context"]
  N3["Verify signature, subject/session shape and time boundaries"]
  N4["Apply key rotation and emergency revocation policy"]
  N5["Release a bounded principal only after all checks succeed"]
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

Specify algorithm allowlist, exact issuer/audience matching, key IDs, key-source
authentication, cache lifetime, overlap and emergency rotation. Unknown,
retired, revoked, malformed or unavailable keys must deny private access.
Test wrong algorithm/signature/key, unsigned and cross-application credentials.

For endpoint validation, Go verifies service identity and result binding. For an
assertion, bind method and canonical route context, audience and freshness.
State whether body binding is needed. Document replay storage, scope, expiry,
restart and multi-instance behavior. A nonce needs actual verification rules.

Return clock skew and before/equality/after semantics for expiry, not-before,
issue time, result freshness and rotation. Unverifiable authority cannot open
private operations.

## Observable acceptance examples

- Wrong algorithm, issuer, audience, signature or key ID is denied.
- Expiry and skew tests cover before, equality and after.
- Revoked signing material is rejected on every involved instance within the agreed bound.

## Failure and recovery examples

- Missing/corrupt key policy closes protected verification.
- Key-source failure cannot accept a caller-selected key or algorithm.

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
