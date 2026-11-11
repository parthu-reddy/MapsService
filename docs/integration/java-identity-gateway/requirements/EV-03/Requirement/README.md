# EV-03 Requirement — Evidence package

## Outcome

Another agent can reproduce and audit each result using exact contracts, source/build identities, commands and raw evidence.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J0, J1, J2, M1, J3, J4, J5, M2.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [EV-01](../../EV-01/Requirement/README.md), [RC-04](../../RC-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Freeze the selected source/config/artifact identities.
2. Execute the recorded command with UTC start/finish and correlation.
3. Retain raw results and finite safe failure classification.
4. Link first failures to separately identified retries.
5. Return requirement/test scope and unresolved assertions.

## Flow diagram

```mermaid
flowchart TD
  N1["Freeze the selected source/config/artifact identities"]
  N2["Execute the recorded command with UTC start/finish and correlation"]
  N3["Retain raw results and finite safe failure classification"]
  N4["Link first failures to separately identified retries"]
  N5["Return requirement/test scope and unresolved assertions"]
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

Provide relative file paths and SHA-256 for contracts, schemas, source/config
inputs, built binaries/images, raw results and test artifacts. Preserve first
failures and connect a selective retry to its original attempt.

The result summary must contain the requirement/test IDs, passed/failed/blocked
state, scope, current limitations, UTC start/finish, toolchain and exact command.
Use placeholder configuration schemas and environment variable names. Deliver
actual secret material only through the approved runtime mechanism.

List evidence for compatibility, freshness, cancellation, outage, restart,
rotation and negative authority checks. A green CI total alone cannot prove
these boundaries.

## Observable acceptance examples

- Every claimed pass names actual nonzero assertions and stored output.
- The exact command resolves the intended packaged dependencies.
- A hash mismatch or missing raw artifact is reported rather than silently reused.

## Failure and recovery examples

- Partial output is retained as partial evidence.
- Sensitive material is redacted before ordinary logs or committed receipts.

## Performance and capacity acceptance

Retain end-to-end and stage distributions, complete offered/completed/dropped accounting and exact current artifact/configuration identities.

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
