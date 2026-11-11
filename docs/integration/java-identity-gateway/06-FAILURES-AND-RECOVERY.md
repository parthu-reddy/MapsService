# Dependency failure, rotation and recovery

Revision 5. These contracts are part of the [implementation plan](00-IMPLEMENTATION-PLAN.md).
Each requirement links to its detailed execution steps and acceptance examples.
Required outcomes remain pending actual owning implementation and integration evidence.

## FL-01 Current checks during dependency failure

Return which persistent stores and caches supply token, session, entitlement
and account state. For every dependency, specify timeout, connection/queue
bounds, circuit behavior, cached-state semantics and recovery conditions.

A missing blacklist entry cannot by itself establish a valid session. Explain
how the actual persisted-session and account checks prevent revoked or disabled
access when the cache is empty, lost, stale or unavailable.

Exercise IdentityService, Redis and identity database failures independently.
Protected reads/writes fail safely. Independent public map assets and APIs keep
their own readiness policy. An identity failure must not be relabeled an
anonymous successful protected response.

### Failure classification and public capacity

Expected inactive/revoked/insufficient-strength decisions must not trip the shared
identity dependency breaker and deny unrelated valid users. Dependency failure,
malformed trusted responses, overload and ordinary identity denial have separate
finite classifications and observed effects.

Bound the whole call including admission, connection acquisition, DNS/TLS, body
read and decoding. Reserve capacity for public serving during private identity
failure; separate routes alone do not prove resource independence.

[Requirement and acceptance](requirements/FL-01/Requirement/README.md) ·
[Implementation steps and source](requirements/FL-01/Implementation/README.md).

## FL-02 Rotation and replicas

Return signing/verifier key rollout order, allowed overlap, forced revocation,
verification cache bounds and behavior on mixed versions. Include restarted
gateway and identity replicas, unknown key, corrupt configuration and expired
service certificates. Keep ordinary Food Delivery compatibility in its own scope.

Document how multiple gateway/Go instances see current logout, disable and
revoke state. One healthy process cannot stand in for a distributed propagation
test. Return exact maximum stale-acceptance interval and measured evidence.

[Requirement and acceptance](requirements/FL-02/Requirement/README.md) ·
[Implementation steps and source](requirements/FL-02/Implementation/README.md).

## RC-01 Data recovery and security recovery

A point-in-time database restore can legitimately omit later acknowledged
security changes within the RPO window. Data restore success does not authorize
protected serving. Start every restored protected scope closed.

Maps already has opt-in recovery-fence and physical fixture evidence for a lost
area grant, public-area publication withdrawal, routing-control withdrawal and
review-required road graph binding. These use fixed principals. The Java owner
must supply the real identity/session/key side of the combined drill.

| Owner | Recovery responsibility |
| --- | --- |
| Java identity | Establish current authoritative account/session/credential state beyond the restored point, or explicitly report an unprovable gap |
| Java gateway | Deny old credentials, honor closed protected scope and authenticate recovery-era internal requests |
| Maps domains | Reconcile resource grants, authorization epochs, publication/control withdrawals, graph bindings and current projections |
| Shared deployment | Invalidate affected cache/job responses, verify every serving instance and retain independent public immutable serving |
| Explicit administrator/operator | Approve only the verified resource scopes allowed by the adopted unknown-history policy |

### Relay recovery

A restored Maps browser-relay record cannot by itself establish a current Java
session. Resolve current Java authority before reopening it, and invalidate
unprovable relay state. Define how recovery generation reaches every adapter,
gateway instance, cached projection and queued result. Record old and fresh
client observations separately.

[Requirement and acceptance](requirements/RC-01/Requirement/README.md) ·
[Implementation steps and source](requirements/RC-01/Implementation/README.md).

## RC-02 Identity evidence needed

Identify independent durable sources for post-restore session revocation,
account disable, key retirement and relevant entitlement changes. State their
storage, ordering, integrity, replay/idempotency and retention guarantees.
Return how recovery verifies continuity through the incident time.

Demonstrate that old browser sessions and scoped client credentials fail before
the fence opens. Include warm private cache entries and queued work accepted
under an earlier epoch. Their late output must not publish stale authority.

The Java owner owns identity history. Maps owns domain grant/publication/control
history. The integration must combine them before reopening a dependent scope.

[Requirement and acceptance](requirements/RC-02/Requirement/README.md) ·
[Implementation steps and source](requirements/RC-02/Implementation/README.md).

## RC-03 Unknown history

When required history is unavailable, automatic reopening fails. Define the
existing administrator authentication and approval interface that can establish
current authority independently of the restored stale state.

Return who may approve, required challenge, approval record, resource/scope
binding, credential invalidation, audit and cancellation behavior. A global
unchecked 'recovery complete' flag is insufficient. Unproved resources remain
fenced while independently verified scopes may reopen.

An existing administrator capability may satisfy this requirement. Report its
limits and the Maps-side actions it needs. Do not invent a second administrator
or identity database for the drill.

[Requirement and acceptance](requirements/RC-03/Requirement/README.md) ·
[Implementation steps and source](requirements/RC-03/Implementation/README.md).

## RC-04 Timing and forensic evidence

Record incident time, selected recovery point, acknowledged lost writes, data
restore time and security reconciliation time separately. Retain before/replay/
after observations, history digests, exact scope decisions, denied old clients,
allowed fresh clients, worker/cache epochs and errors.

Recovery performance acceptance depends on the adopted environment and budgets.
Local identity integration alone does not supply a production RPO/RTO rating.
See [Maps recovery policy](../../development/RECOVERY-SECURITY-FENCE.md).

[Requirement and acceptance](requirements/RC-04/Requirement/README.md) ·
[Implementation steps and source](requirements/RC-04/Implementation/README.md).
