# GW-04 Requirement — Public origin and forwarded context

## Outcome

Generated links, callbacks and correlation use configured public context and trusted forwarding data.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D03, D05 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [EV-04](../../EV-04/Requirement/README.md), [BR-04](../../BR-04/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Read configured HTTPS origin and hosting base.
2. Identify which proxy peer may append forwarding context.
3. Sanitize caller-provided Host, forwarded and trace headers.
4. Generate links and bounded correlation under the agreed policy.
5. Verify the same context across Java, Go and browser.

## Flow diagram

```mermaid
flowchart TD
  N1["Read configured HTTPS origin and hosting base"]
  N2["Identify which proxy peer may append forwarding context"]
  N3["Sanitize caller-provided Host, forwarded and trace headers"]
  N4["Generate links and bounded correlation under the agreed policy"]
  N5["Verify the same context across Java, Go and browser"]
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

The configured public HTTPS origin/base is authoritative for generated links
and callbacks. Define how Host, Forwarded, X-Forwarded-Host/Proto/For and incoming
request/trace IDs are handled. Public callers cannot select upstream hosts,
validation services, issuer, audience or callback origins.

The current Maps telemetry generates request correlation and does not accept
arbitrary caller IDs as authoritative. Agree a trusted bounded cross-hop policy.
Show a browser request, gateway record, Java validation record and Go record
with safe correlation. Preserve privacy and finite metric labels.

## Observable acceptance examples

- Host spoofing cannot choose validation upstream, callback origin or generated private URL.
- External trace text cannot become unbounded logs or identity.
- Root/subpath responses use the configured protocol, host and path without mixed content.

## Failure and recovery examples

- Invalid forwarded context cannot create an open redirect.
- Untrusted correlation is replaced or safely normalized by the owning ingress.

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
