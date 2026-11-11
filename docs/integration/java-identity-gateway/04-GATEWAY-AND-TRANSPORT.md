# Gateway routes, header trust and transport

Revision 5. These contracts are part of the [implementation plan](00-IMPLEMENTATION-PLAN.md).
Each requirement links to its detailed execution steps and acceptance examples.
Required outcomes remain pending actual owning implementation and integration evidence.

## GW-01 Route matrix

Return one explicit table for both root and /maps-service/ hosting. For each row,
supply external path/verb, normalized upstream path, authentication policy,
backend, backend peer authentication, payload/deadline limits and cache policy.

[The route inventory](route-inventory.json) extracts current OpenAPI operation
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

[Requirement and acceptance](requirements/GW-01/Requirement/README.md) ·
[Implementation steps and source](requirements/GW-01/Implementation/README.md).

## GW-02 Header sanitation and alternate paths

List all reserved identity/signature/session/fingerprint headers, including
the existing X-User-Id, X-User-Roles, X-User-Phone, X-Session-Id,
X-Issued-At, X-Identity-Signature and X-Client-Fingerprint.

Strip externally supplied values before routing decisions and replace only with
verified internal data. Define mixed-case, duplicate, comma-joined, missing and
oversized handling. Define the same policy at ingress and direct Go entry.

On Maps paths, a supplied legacy internal signature cannot skip current Maps
validation. Reject credential-bearing query parameters. Do not log their
values. Keep other applications' behavior under their compatibility contract.

Test route priority, unknown path/verb, repeated/encoded separators, encoded
dot segments and conflicting identity mechanisms. Requests must not fall
through to a more permissive route. Return canonicalization rules shared by
any signed request binding and actual forwarding.

[Requirement and acceptance](requirements/GW-02/Requirement/README.md) ·
[Implementation steps and source](requirements/GW-02/Implementation/README.md).

## GW-03 Public assets and metadata transport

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

[Requirement and acceptance](requirements/GW-03/Requirement/README.md) ·
[Implementation steps and source](requirements/GW-03/Implementation/README.md).

## GW-04 Public origin and forwarded context

The configured public HTTPS origin/base is authoritative for generated links
and callbacks. Define how Host, Forwarded, X-Forwarded-Host/Proto/For and incoming
request/trace IDs are handled. Public callers cannot select upstream hosts,
validation services, issuer, audience or callback origins.

The current Maps telemetry generates request correlation and does not accept
arbitrary caller IDs as authoritative. Agree a trusted bounded cross-hop policy.
Show a browser request, gateway record, Java validation record and Go record
with safe correlation. Preserve privacy and finite metric labels.

[Requirement and acceptance](requirements/GW-04/Requirement/README.md) ·
[Implementation steps and source](requirements/GW-04/Implementation/README.md).

## GW-05 Budgets and retries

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

The [performance document](requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md) includes every adopted
endpoint/browser target, pilot demand, error/correctness limits and the nine
original capacity procedures. The code-backed concurrency, polling, quota,
current-decision and overload corrections are prerequisites to meaningful
integrated measurements. Targets remain unrated until verified.

[Requirement and acceptance](requirements/GW-05/Requirement/README.md) ·
[Implementation steps and source](requirements/GW-05/Implementation/README.md).

## Complete performance contract

Use the [GW-05 performance requirements](requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md)
and [measurement sequence](requirements/GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md).
The complete adopted targets, pilot demand, identity-call/poll accounting, shared
resource envelope and original capacity gates apply to the composed gateway path.
