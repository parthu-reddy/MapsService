# BR-06 Requirement — Freshness and rendered data

## Outcome

Private maps, forms and pending results disappear when current access cannot be verified, and old asynchronous work cannot populate a new actor's view.

Owner coordination is Maps browser/domain owner, with the Java identity/gateway owner supplying the verified current actor and transport.
Delivery batches are J1, J2, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D04 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [PM-03](../../PM-03/Requirement/README.md), [GW-05](../../GW-05/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Start passive verification for a visible online tab.
2. Verify current session without extending idle or challenge freshness.
3. Run bounded current-resource probes under the same cycle deadline.
4. Accept only results for the current actor and generation.
5. Keep permitted content or clear on denial, timeout or inactive tab.

## Flow diagram

```mermaid
flowchart TD
  N1["Start passive verification for a visible online tab"]
  N2["Verify current session without extending idle or challenge freshness"]
  N3["Run bounded current-resource probes under the same cycle deadline"]
  N4["Accept only results for the current actor and generation"]
  N5["Keep permitted content or clear on denial, timeout or inactive tab"]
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

A visible responsive document currently polls every five seconds, with a
three-second session/resource deadline and an eight-second clear bound.
Hidden/offline hooks clear immediately. Suspended processes cannot promise
timer execution. Server authorization must be current independently of polling.
Return the actual server revocation bound. Delivered bytes cannot be recalled.

Maps clears private layers, forms, search results and route/area panels on
direct denial or unverifiable scope. Delayed responses are generation-fenced.
An exact uncertain-write command may stay hidden in its original account's tab
for explicit retry or discard. Same-command retry retains method/body/key and
precondition. Another actor cannot inherit it. The gateway must avoid automatic
mutation retries and preserve those inputs exactly.

### Passive checks, activity and freshness

The five-second freshness poll is passive verification. Its ability to renew an
idle session must be an explicit D04 policy; the proposed Maps relay keeps it
read-only for idle and privileged-challenge freshness. It never invokes token
refresh merely to determine whether the session remains current.

Count all registered resource probes and bound concurrent network work. A full
poll cycle, including queue wait, session validation, resource probes and decoding,
must finish within its existing three-second deadline or hide the affected
private state. A queued probe cannot be reported successful before it completes.

## Observable acceptance examples

- A delayed old response cannot restore private geometry or metadata after logout/account swap.
- Same-key uncertain-write retry reaches the durable receipt under the original current actor.
- Suspended browser limits are stated while server-side authorization remains current.

- Polling alone does not extend the adopted idle/challenge lifetime, and each unique scope finishes within the whole-cycle budget or clears.

## Failure and recovery examples

- Direct 401/403/404 or unverifiable resource state hides every registered projection.
- Offline actor replacement discards the old actor's command state.

- Many scopes, slow acquisition or resume bursts cannot silently exceed the responsive-tab clearing bound or reuse another generation.

## Performance and capacity acceptance

Account for five-second visible-tab polling and all registered resource probes. Any merging or jitter must retain the documented cleanup bound.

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
