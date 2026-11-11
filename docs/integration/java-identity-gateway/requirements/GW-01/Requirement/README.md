# GW-01 Requirement — Route matrix

## Outcome

Every enabled Maps operation reaches the correct backend with its explicit public, protected or privileged policy.

Owner coordination is Java identity/gateway owner, with the Maps adapter/domain owner for combined proof.
Delivery batches are J1, J3.
The linked implementation is a plan pending the capability return.

## Preconditions and agreed decisions

Read the [full integration plan](../../../00-IMPLEMENTATION-PLAN.md).
Record D05, D10 for this requirement before relying on its
proposed wire, policy or runtime choices. Relevant requirements are [BR-01](../../BR-01/Requirement/README.md), [GW-02](../../GW-02/Requirement/README.md).

Use identified versions of the Java authority, gateway and Maps adapters.
Provide the actual actor/resource/operation fixture required by the steps.
The Java agent reports unavailable modes with their exact affected assertions.

## Step-by-step required flow

1. Inventory exact mounted paths and verbs.
2. Assign public, delegated-cookie or independent-client authentication owner.
3. Sanitize input and apply bounded gateway admission.
4. Forward only to the authenticated owning backend and required guard.
5. Verify root/subpath policy, aliases and public outage independence.

## Flow diagram

```mermaid
flowchart TD
  N1["Inventory exact mounted paths and verbs"]
  N2["Assign public, delegated-cookie or independent-client authentication owner"]
  N3["Sanitize input and apply bounded gateway admission"]
  N4["Forward only to the authenticated owning backend and required guard"]
  N5["Verify root/subpath policy, aliases and public outage independence"]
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

Return one explicit table for both root and /maps-service/ hosting. For each row,
supply external path/verb, normalized upstream path, authentication policy,
backend, backend peer authentication, payload/deadline limits and cache policy.

[The route inventory](../../../route-inventory.json) extracts current OpenAPI operation
paths and candidate status. A candidate schema is an adapter reference. Verify
its actual mount before declaring that endpoint available.

| Family | Required external policy |
| --- | --- |
| Public map bootstrap, styles, fonts, sprites, tiles and pinned release assets | Anonymous where declared public, independent of identity availability |
| Public postal/search/ordinary routing | Anonymous where the active contract allows it, bounded and independent of identity |
| Browser session/login/logout | Explicit adapter owner, cookie and CSRF policy, collision resolved |
| Private area/list/lookup/export and saved-route operations | Current authenticated actor plus Maps current resource authorization |
| Road sections/templates/metadata and private inspection | Same principal contract and current parent/child resource checks |
| Publication, grant/revoke and operator work | Explicit Maps role/grant and privileged authentication requirements |
| Matrix, trace, isochrone and expensive export | Correct client identity and per-operation limits where enabled |
| Internal validation, metrics, readiness administration and engines/databases | Inaccessible through public routing except explicitly reviewed health projection |

Known adapter families include /api/v1/areas, /api/v1/roads,
/api/v1/road-metadata and the session paths. Use the extracted specification and
actual handler sources to return exact paths and verbs. Avoid a blanket
/api/v1/** policy that changes public behavior or exposes an internal adapter.

### Return the effective route policy

Include local profile, imported platform defaults and Config Server sources,
with winning values for RBAC, path rewrites, public allowlists and quota keys.
Prior local/deployment RBAC drift is an explicit regression risk. Quota keys
include a canonical operation group shared by aliases of the same operation. Provide an actual
routed request for each positive/negative class.

The route inventory records schemas. Supply actual controller/handler mounts,
route priorities and protected internal listeners before integration.

### Authentication ownership and route classes

For the proposed Go-owned cookie adapter, gateway forwarding of an exact Maps
browser route delegates authentication to that adapter. It does not declare the
operation public. The backend must require the trusted gateway peer, resolve the
opaque cookie through current Java validation, and apply Maps authorization.
An unavailable or missing guard closes that protected route.

Public asset routes must bypass optional user-token validation even if the browser
sends an expired cookie or unrelated Authorization header; sanitize credentials
before the public upstream. Reserved credential query parameters remain refused.
Internal operations stay unexposed. Independent bearer/client routes have a
separate declared authentication owner and must reject mixed cookie/bearer input.

Acceptance must show a cookie-only protected request succeeds for an allowed
actor, missing/forged cookies fail, public assets survive identity/Redis failure
with and without incidental credentials, and unlisted methods/paths remain closed.

## Observable acceptance examples

- Each enabled route has an expected owner and authorization policy.
- Unknown path/verb cannot fall through to a weaker route.
- Schema-only candidates are not reported as live endpoints.

- A cookie-only allowed actor reaches the guarded backend; public assets remain available during identity outage despite incidental credentials.

## Failure and recovery examples

- A missing route is denied instead of forwarded to a catch-all service.
- Configuration-source drift is detected before enabling a profile.

- Missing/forged cookies, conflicting credentials, untrusted peers and unlisted routes cannot reach protected work.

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
