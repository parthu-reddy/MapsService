# GW-05 Requirement — Budgets and retries

## Outcome

Gateway and identity calls fit the original operation budget, release canceled work and preserve exact explicit mutation retries.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D06, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-06](../../BR-06/Requirement/README.md), [FL-01](../../FL-01/Requirement/README.md), [PM-03](../../PM-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Determine the earliest caller and operation deadline.
2. Allocate bounded validation, queue and backend work.
3. Execute the configured dependency call with cancellation.
4. Return finite timeout/overload or the actual result.
5. On uncertain mutation outcome, let the original actor explicitly retry the exact command.

## Flow diagram

```mermaid
flowchart TD
  N1["Determine the earliest caller and operation deadline"]
  N2["Allocate bounded validation, queue and backend work"]
  N3["Execute the configured dependency call with cancellation"]
  N4["Return finite timeout/overload or the actual result"]
  N5["On uncertain mutation outcome, let the original actor explicitly retry the exact command"]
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

Return a per-hop timeout and queue/concurrency table for gateway, identity
validation, Go handler and required backend work. Propagate cancellation so
disconnected clients release owned capacity. Distinguish deadline, overload,
inactive identity and unavailable dependency.

Preserve idempotency key, method, exact body and If-Match/version precondition
for explicit retry. No transparent mutation retry. Any safe read retry must
have finite attempts and fit the original operation deadline.

Rate-limit identity must remain stable across path aliases, options and
multiple connections. Return what the gateway enforces and what Maps enforces.
Different responsibilities need one consistent budget and error model.

### Shared timeout and duplicate-filter composition

Current common defaults use 500ms connect, 2000ms read and a three-second time
limiter. Return actual effective settings, method-level breaker IDs, wrapped
failure classification, request counts and cancellation. Freeze a scoped
validation override or an agreed alternative to the proposed two-second budget.

If IdempotencyFilter runs on any Maps adapter mutation, its Redis PROCESSING
marker must not prevent a durable domain receipt from being replayed. Assess
the existing method/path bypass against the exact forwarded endpoint and
verify the Maps durable protection before using it. Proxy retry must not alter
the method/body/key/precondition or actor.

### Adopted performance gates

The [performance document](PERFORMANCE-AND-CAPACITY.md) includes every adopted
endpoint/browser target, pilot demand, error/correctness limits and the nine
original capacity procedures. The code-backed concurrency, polling, quota,
current-decision and overload corrections are prerequisites to meaningful
integrated measurements. Targets remain unrated until verified.

## Observable acceptance examples

- Total queue/connect/read/retry work stays within the parent deadline.
- Canceling the caller releases capacity and cannot publish a late private response.
- A lost mutation reply can recover one receipt with unchanged method/body/key/If-Match.

- Reports map all twelve adopted latency rows, browser budgets, pilot demand and original error/correctness gates to exact-current evidence.

## Failure and recovery examples

- Dependency overload sheds bounded work instead of cascading retries.
- Unexpected shared filter 409 is diagnosed before declaring a durable retry complete.

- Fast denials, dropped arrivals, shorter windows or stale version-A results cannot manufacture a performance pass.

## Performance and capacity acceptance

Freeze endpoint success budgets, identity allocation, finite queue/pool limits and observed retry counts before final acceptance.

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
