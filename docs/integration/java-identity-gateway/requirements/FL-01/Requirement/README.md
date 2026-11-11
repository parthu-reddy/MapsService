# FL-01 Requirement — Current checks during dependency failure

## Outcome

Identity, Redis or database failure produces bounded protected-service failure while independent public maps remain usable.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J2, J5.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D06 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-05](../../GW-05/Requirement/README.md), [BR-05](../../BR-05/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Apply bounded admission and whole-call deadline.
2. Query the current owning identity dependencies.
3. Distinguish inactive decisions from dependency and overload faults.
4. Return permitted work or finite refusal without stale fallback.
5. Release capacity and verify private recovery with public independence.

## Flow diagram

```mermaid
flowchart TD
  N1["Apply bounded admission and whole-call deadline"]
  N2["Query the current owning identity dependencies"]
  N3["Distinguish inactive decisions from dependency and overload faults"]
  N4["Return permitted work or finite refusal without stale fallback"]
  N5["Release capacity and verify private recovery with public independence"]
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

## Observable acceptance examples

- A missing blacklist entry cannot establish a valid persisted session.
- Identity outage leaves public assets on their independent route.
- Recovery checks the current account and grant rather than replaying an old allow decision.

- Invalid-user traffic is a stream of decisions and cannot open the dependency breaker for valid users; public serving retains bounded capacity.

## Failure and recovery examples

- Cache/database timeouts stay below the parent operation budget.
- Half-open circuit probes cannot become anonymous authority.

- Pool/body delays and cancellation remain inside the whole deadline; failed Redis admission cannot silently disable every limit.

## Performance and capacity acceptance

Measure dependency amplification, pending queues and post-outage recovery. Unavailable authority cannot be replaced with stale positive identity state.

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
