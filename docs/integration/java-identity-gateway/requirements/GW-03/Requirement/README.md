# GW-03 Requirement — Public assets and metadata transport

## Outcome

The gateway preserves public map transport and keeps private or withdrawn content governed by current authority.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D05 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [GW-01](../../GW-01/Requirement/README.md), [RC-01](../../RC-01/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Classify a request as immutable public asset or current mutable/private representation.
2. Apply the declared credential/cache policy.
3. Forward method, conditionals and range headers to the intended release backend.
4. Preserve MIME, encoding and representation-aware validators.
5. Check current authorization before private response delivery.

## Flow diagram

```mermaid
flowchart TD
  N1["Classify a request as immutable public asset or current mutable/private representation"]
  N2["Apply the declared credential/cache policy"]
  N3["Forward method, conditionals and range headers to the intended release backend"]
  N4["Preserve MIME, encoding and representation-aware validators"]
  N5["Check current authorization before private response delivery"]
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

Preserve these existing map transport contracts across both hosting paths.

- GET, HEAD and allowed OPTIONS.
- Byte ranges, If-Range, ETag and conditional 304 behavior.
- Correct MIME, Content-Encoding, Vary and cache headers.
- Stable release IDs and complete style/glyph/sprite URLs.
- Public assets omit credentials where the client contract does.
- Private responses remain private/no-store, with actor/current-grant isolation.
- No cached denial or public success may become another actor's private response.
- A pinned old public asset may remain available under its retention contract.
  A revoked private grant or withdrawn mutable publication does not inherit that
  immutable retention permission.

Return exact proxy transformations for compression, streaming, buffering, ranges,
body sizes, response limits and hop-by-hop headers. A syntactically valid proxy
configuration needs actual byte/header checks with the existing Maps fixtures.

## Observable acceptance examples

- Range bytes, ETag/If-Range/304, Content-Type, Vary and Content-Encoding match the declared contract.
- Identity outage does not break independent public assets.
- An old private cache entry or withdrawn mutable publication cannot inherit immutable retention permission.

## Failure and recovery examples

- Invalid range/representation produces the correct finite response.
- Missing authorization cannot return a previously cached private success.

## Performance and capacity acceptance

Keep identity work off declared public asset paths and measure range/conditional/compression behavior under the mixed workload.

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
