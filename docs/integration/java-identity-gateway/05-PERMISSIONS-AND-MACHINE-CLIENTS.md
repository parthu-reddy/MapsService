# Maps permissions, independent clients and queued work

Revision 5. These contracts are part of the [implementation plan](00-IMPLEMENTATION-PLAN.md).
Each requirement links to its detailed execution steps and acceptance examples.
Required outcomes remain pending actual owning implementation and integration evidence.

## PM-01 Authentication and Maps authorization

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

[Requirement and acceptance](requirements/PM-01/Requirement/README.md) ·
[Implementation steps and source](requirements/PM-01/Implementation/README.md).

## PM-02 Privileged authentication and approval

Return authentication strength, challenge time, factor semantics and freshness.
A boolean mfa projection must derive from verified semantics. Ownership or
publisher approval alone does not remove the authentication-strength requirement.

Publisher/operator/source-administration policy decisions remain explicit.
If only ordinary editor login is ready, report that scope and keep privileged
routes inactive. Include stale challenge, replay, swap and revoked-grant tests.

### Publisher policy and challenge freshness

Current Maps policy requires MFA for every publisher mutation, including ordinary
create/edit. Preserve this policy unless its owner explicitly adopts and tests an
operation-specific change. Ordinary editor
accounts can still be integrated separately.

A verified MFA boolean must also obey the agreed challenge freshness and session
binding. A refreshed access token does not itself establish a new challenge.
Expired or unknown privileged evidence must never reach a permitted mutation.

[Requirement and acceptance](requirements/PM-02/Requirement/README.md) ·
[Implementation steps and source](requirements/PM-02/Implementation/README.md).

## MC-01 Independent and machine clients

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

[Requirement and acceptance](requirements/MC-01/Requirement/README.md) ·
[Implementation steps and source](requirements/MC-01/Implementation/README.md).

## MC-02 Quota and identity propagation

Gateway and Go need a stable, verified subject/client/scope representation for
per-endpoint limits. Define spoofing resistance, credential rotation identity,
multi-session behavior, client IP trust and distributed limit ownership.

Test route calculation, matrix, trace, isochrone, exports and any enabled jobs.
Request options, alternate URL forms, browser headers and additional connections
must not bypass limits. Return observed 429 semantics, retry hints, maximum
in-flight work and cancellation. No identity value becomes a metric label.

### Canonical quota identity and aliases

Quota identity is a verified actor/client plus a canonical operation group.
Root and /maps-service/ aliases of the same operation share its intended budget;
distinct operations keep separately declared budgets. Token rotation, another
session, query options or a physical gateway route ID cannot create extra allowance.

The Go-owned cookie design has no verified human at gateway ingress. Enforce
coarse pre-auth admission there and actor limits after current Go validation.
Missing actor identity must not silently disable either layer. Record distributed
state and limiter-failure behavior for every enabled class.

[Requirement and acceptance](requirements/MC-02/Requirement/README.md) ·
[Implementation steps and source](requirements/MC-02/Implementation/README.md).

## PM-03 Audit consistency

The Maps domain transaction owns keyed mutations, locked current grants,
immutable revisions, receipts and outbox/audit. Supply the authenticated identity
without transforming exact keys or preconditions. A Java denial or unavailable
verification before a mutation must produce zero unauthorized domain effects.

On connection loss after a possible commit, expose uncertainty rather than
inventing failure or replaying under another actor. Maps checks current
authority and receipt identity before recovering the exact command.

The shared Redis duplicate guard does not store the domain receipt and is
keyed by application/key rather than the complete Maps command. Preserve the
transactional actor/body/precondition binding in Maps. Verify changed-body and
changed-actor retries, concurrent requests and lost replies against the
actual adapter path.

[Requirement and acceptance](requirements/PM-03/Requirement/README.md) ·
[Implementation steps and source](requirements/PM-03/Implementation/README.md).
