# EV-02 Requirement — Isolated runtime

## Outcome

The combined fixture is reproducible, resource-bounded and owned, with truthful startup/readiness/fault/cleanup behavior.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J0, J1, J2, M1, J3, J4, J5, M2.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-05](../../GW-05/Requirement/README.md), [EV-05](../../EV-05/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Record current builds, profile, resource headroom and existing resources.
2. Create isolated accounts, namespaces and owned runtime labels.
3. Start only the required compatible Java/Go dependencies.
4. Verify readiness and run bounded selected faults/journeys.
5. Clean owned disposable resources while preserving failures and proof.

## Flow diagram

```mermaid
flowchart TD
  N1["Record current builds, profile, resource headroom and existing resources"]
  N2["Create isolated accounts, namespaces and owned runtime labels"]
  N3["Start only the required compatible Java/Go dependencies"]
  N4["Verify readiness and run bounded selected faults/journeys"]
  N5["Clean owned disposable resources while preserving failures and proof"]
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

Use separately owned instances/accounts/key material and bounded database/Redis
namespaces. Return loopback/internal endpoint roles, dependency versions, startup,
readiness and teardown commands. Avoid live Food Delivery accounts and services.

Provide a safe test-only way to create two users, revoke/disable a session,
rotate keys and fail a dependency. State the development-profile fence and how
the production profile prevents these controls from being exposed. Keep OTPs
and credentials out of committed resources and ordinary logs.

Serialize heavy multi-service/browser suites within measured host capacity.
Retain exact labels/ports/volumes and clean only owned fixtures on completion or
normal cancellation. Preserve first failures, numbered retries and forensic
outputs. Never use global cleanup or stop unrelated applications.

## Observable acceptance examples

- The fixture reaches actual readiness with intended packaged artifacts.
- Database-free profiles boot without accidental shared persistence beans.
- Cancellation cleans owned services and preserves unrelated resources.

## Failure and recovery examples

- Resource admission failure stops fixture setup before heavy execution.
- A dependency crash retains safe logs and exact first failure.

## Performance and capacity acceptance

Budget JVM heap/non-heap and the entire shared four-core/24GB deployment. Include connection, engine, log and serving/build resource use.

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
