# ID-03 Requirement — Proposed current-validation endpoint

## Outcome

Every protected operation obtains a current user decision from the existing Java authority within a bounded deadline.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J0, J1, J2, M1.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D01, D03, D06 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [ID-05](../../ID-05/Requirement/README.md), [ID-06](../../ID-06/Requirement/README.md), [FL-01](../../FL-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Authenticate the service caller and separate human credential.
2. Enforce Maps credential eligibility and current Java state.
3. Return a strict nonce-bound result with completed-check time.
4. Verify decision age and relay generation outside domain locks.
5. Admit one bounded request principal for current Maps authorization.

## Flow diagram

```mermaid
flowchart TD
  N1["Authenticate the service caller and separate human credential"]
  N2["Enforce Maps credential eligibility and current Java state"]
  N3["Return a strict nonce-bound result with completed-check time"]
  N4["Verify decision age and relay generation outside domain locks"]
  N5["Admit one bounded request principal for current Maps authorization"]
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

Suggested path is POST /internal/maps/v1/session/validate. Return the actual
supported route. The credential remains server-held and travels by the agreed
authenticated mechanism. A proposed request contains a version, unpredictable
single-operation nonce and configured Maps audience.

| Proposed result field | Meaning required |
| --- | --- |
| version | Exact supported contract version |
| nonce | Echo of this operation's unpredictable challenge |
| active | All required current credential/session/account checks succeeded |
| authority | Stable agreed issuer namespace |
| audience | Exact configured Maps audience |
| subject | Stable immutable user identifier |
| session_id | Current person-session identifier |
| issued_at, expires_at, checked_at | UTC times with documented precision and boundaries |
| authentication | Verifiable challenge strength and freshness with explicit semantics |

Field names are proposals. Define required/optional fields, byte limits,
duplicate JSON keys, unknown security fields, content type, malformed bodies
and version negotiation. Reject redirects. Bind active success to the original
credential, subject and session. Omit phone/email/general roles unless needed.

The proposed call deadline is at most two seconds, further bounded by the Maps
operation. Return a supported measured alternative if necessary. Define
cancellation, concurrency and overload behavior.

### Calling service and end-user credential

The existing CommonLibrary interceptor emits SERVICE identity for internal
URLs. Authenticate the calling adapter and independently validate the human
credential or server-held session reference. Return how that value survives
the full interceptor stack and how the current account/session is checked.

The result names the credential's verified human subject/session. SERVICE
establishes caller permission for the endpoint. It cannot substitute for that
human. The proposed mTLS caller authentication lets the agreed credential header
carry the human credential without overloading the service identity.

For an assertion design, specify equivalent current-check provenance. Select
the contract using D01 and D03 in [the plan](../../../00-IMPLEMENTATION-PLAN.md).

### Shared trust and Go boundary

The existing HMAC uses a mesh secret. A verifier holding it can generate signed
identity tuples. Evaluate the allowed peers, intended audience, replay and
credential scope before sharing any verifier material with the Go adapter.
A scoped endpoint or assertion can retain the existing Java authority while
providing the required Maps properties.

### Validation lifetime and in-flight operations

A successful current check is valid for one bounded operation. Freeze its decision
time, maximum permitted age at domain admission/commit and the maximum in-flight
revocation interval. A Java session check and a Go database transaction are not
one atomic transaction. Do not promise zero post-revoke commits without a protocol
that proves it.

New requests after authoritative revocation visibility must fail; already-admitted
work follows the declared deadline/freshness rule. Delayed, queued or retried work
cannot reuse a former request's positive result. Local grant changes retain their
existing transaction-lock semantics independently of Java propagation.

## Observable acceptance examples

- SERVICE caller A validating user B returns the verified B subject, never A's service name.
- Revoked B cannot receive active=true even if the caller is trusted.
- Oversized, duplicate-field, redirected or stale results are refused before domain work.

- Held admission/commit observes the agreed decision age, expiry and in-flight revoke boundary; unrelated credential types are rejected.

## Failure and recovery examples

- Identity/Redis/database failure returns unavailable without stale positive fallback.
- Queue saturation produces finite overload within the operation deadline.

- A caller-supplied audience, nonce replay or previously positive request cannot grant authority to a new request or job.

## Performance and capacity acceptance

Count actual current-validation calls and dependency operations per protected request. Agree the normal-success p95/p99 allocation separately from the two-second failure cutoff.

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
