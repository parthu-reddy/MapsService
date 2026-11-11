# Principal verification and trusted transport

Revision 5. These contracts are part of the [implementation plan](00-IMPLEMENTATION-PLAN.md).
Each requirement links to its detailed execution steps and acceptance examples.
Required outcomes remain pending actual owning implementation and integration evidence.

## ID-01 Stable actor identity

A Maps actor is a configured authority namespace plus an immutable subject.
The current Java UUID is a candidate if its immutability is confirmed. Define
case/UUID formatting, deletion/recreation and migration rules. Phone/email
changes must preserve the actor. Food Delivery roles confer no Maps grant.

Go consumes access.Identity.Authority() as issuer, subject, MFA result and
expiry. This trusted in-process interface does not authenticate JSON or headers.
The adapter constructs a principal only after successful current verification.

Return the authority and mapping rules. Historical provider identities need a
reviewed mapping or fresh grant approval. Explain account deletion and ID reuse.

[Requirement and acceptance](requirements/ID-01/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-01/Implementation/README.md).

## ID-02 One versioned validation contract

Choose a practical contract supported by existing Java code.

| Option | Java deliverable | Maps follow-through |
| --- | --- | --- |
| Authenticated current-validation endpoint, preferred starting proposal | Schema, service authentication, credential transport, current checks, bounds and errors | Server-held credential call and strict verified-principal conversion |
| Gateway-signed downstream assertion | Format, issuer/audience, request binding, freshness, replay policy, keys and current-check proof | Authenticate transport and verify assertion before principal construction |
| Direct scoped JWT plus current check | Issuer/audience/key/algorithm profile and current session/account/revocation mechanism | Verify token and current authority under the agreed deadline |

JWT expiry alone cannot establish current session/account state. A
browser-supplied identity object cannot establish authority.

[Requirement and acceptance](requirements/ID-02/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-02/Implementation/README.md).

## ID-03 Proposed current-validation endpoint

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
the contract using D01 and D03 in [the plan](00-IMPLEMENTATION-PLAN.md).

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

[Requirement and acceptance](requirements/ID-03/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-03/Implementation/README.md).

## ID-04 Cryptographic and time rules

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

[Requirement and acceptance](requirements/ID-04/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-04/Implementation/README.md).

## ID-05 Authenticate internal boundaries

Specify gateway-to-Go and Go-to-IdentityService authentication independently.
Mutual TLS with scoped certificates is proposed. An equivalent existing mechanism
can be returned with its threat model and tests.

List peer identities, trust roots, certificate/key file roles, rotation, expiry,
hostname checks, authorization and startup failures. Network location alone
does not authenticate a caller. Explain rejection of a direct backend client
and another service with unrelated credentials.

[Requirement and acceptance](requirements/ID-05/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-05/Implementation/README.md).

## ID-06 Results and failures

Distinguish inactive credentials, unavailable dependencies, insufficient
privileged strength, malformed requests and unsupported versions. Return HTTP
status, finite code, schema and retry guidance. Failed current checks cannot
fall back to stale positive state or anonymous authority for protected work.

Supply non-secret examples for valid, revoked, disabled, expired, wrong-audience,
unknown-key, stale-result, nonce-mismatch and unavailable responses.

[Requirement and acceptance](requirements/ID-06/Requirement/README.md) ·
[Implementation steps and source](requirements/ID-06/Implementation/README.md).
