# EV-05 Requirement — Supply chain and architecture

## Outcome

The delivered Java runtime has reproducible dependencies, declared license/support findings and functional evidence for its intended immutable architecture.

Owner coordination is Java and Maps owners, each supplying its owned authority/runtime and combined evidence.
Delivery batches are J0, J1, J2, M1, J3, J4, J5, M2.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [EV-02](../../EV-02/Requirement/README.md), [EV-03](../../EV-03/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Identify exact JVM/JDK, service images, shared artifacts and build inputs.
2. Produce the dependency and image SBOMs for those identities.
3. Review current advisories, licenses, support and architecture.
4. Apply the adopted launch veto and explicit exception policy.
5. Return functional compatibility and default/Maps-profile test evidence.

## Flow diagram

```mermaid
flowchart TD
  N1["Identify exact JVM/JDK, service images, shared artifacts and build inputs"]
  N2["Produce the dependency and image SBOMs for those identities"]
  N3["Review current advisories, licenses, support and architecture"]
  N4["Apply the adopted launch veto and explicit exception policy"]
  N5["Return functional compatibility and default/Maps-profile test evidence"]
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

Return IdentityService, ApiGateway and shared-library SBOMs, dependency
versions, JVM/JDK/runtime image identities, supported architecture and current
findings disposition. Include build/plugin dependencies and the intended
Maps-profile configuration. Reviewed licenses and support evidence must be
bound to exact releases. Unknowns stay visible.

Mandatory unresolved critical/high issues block launch unless the adopted
exception process explicitly owns them. Return actual approval references for
any exception. Image platform metadata needs a distinct functional runtime
test. Local emulation and native production execution have different scopes.

Caddy in the Maps container inventory is separate from Java ApiGateway.
Maps image findings do not supply Java's SBOM. Java's SBOM does not clear
database, tile, routing, build or search image findings.

## Observable acceptance examples

- Image tags or platform descriptors alone cannot prove immutable runtime compatibility.
- Unresolved mandatory critical/high findings prevent launch without an adopted explicit exception.
- Maps Caddy/build/database inventory cannot substitute for Java service inventory.

## Failure and recovery examples

- Missing SBOM or unknown dependency identity remains an explicit gate.
- A new candidate with unresolved findings is not promoted by version name alone.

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
