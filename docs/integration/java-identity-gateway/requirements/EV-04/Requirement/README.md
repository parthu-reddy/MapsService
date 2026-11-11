# EV-04 Requirement — Logs and privacy

## Outcome

Useful correlation and failure diagnosis remain available while credentials, private location/content and unbounded identity labels stay out of ordinary telemetry.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J0, J1, J2, M1, J3, J4, J5, M2.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-04](../../GW-04/Requirement/README.md), [ID-06](../../ID-06/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Create or accept bounded correlation only at the agreed trusted boundary.
2. Record finite operation, stage, duration and safe cause.
3. Propagate approved trace context across Java and Go.
4. Exclude sensitive headers, URLs, bodies, raw errors and private identifiers from ordinary records.
5. Probe real log/trace/error/metric sinks with synthetic sensitive canaries.

## Flow diagram

```mermaid
flowchart TD
  N1["Create or accept bounded correlation only at the agreed trusted boundary"]
  N2["Record finite operation, stage, duration and safe cause"]
  N3["Propagate approved trace context across Java and Go"]
  N4["Exclude sensitive headers, URLs, bodies, raw errors and private identifiers from ordinary records"]
  N5["Probe real log/trace/error/metric sinks with synthetic sensitive canaries"]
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

Changed failure boundaries emit operation, fixed stage, safe error class,
elapsed time and trusted request/run correlation. Avoid raw exception text,
tokens, OTPs, cookies, private geometry/metadata, phone/email, URLs with
coordinates/search, SQL arguments and connection strings.

Use finite metric labels. Actor/session/resource IDs must not become labels.
Return the retention/access policy and evidence of canary checks across Java,
gateway access logs, Go, browser, traces and crash paths. Deliberately retained
test diagnostics also need credential redaction.

## Observable acceptance examples

- Canary tokens, OTPs, session values and private coordinates do not appear in actual selected sinks.
- Pooled threads cannot attach one request's correlation or identity to another.
- A client-supplied trace value cannot become trusted authority or unbounded output.

## Failure and recovery examples

- Unexpected exceptions still return/log only the approved safe classification.
- Collector failure cannot block identity checks or retain unbounded telemetry buffers.

## Performance and capacity acceptance

Measure tracing/metric/export queues and sampling overhead with finite privacy-safe labels and bounded buffers.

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
