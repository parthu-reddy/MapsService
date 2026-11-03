# Maps heavy-operation admission

`New(next, policy, resolve)` is an opt-in Maps handler wrapper. It reuses
`httpapi.Controls` and the existing in-process `access.Identity` interface.
It does not authenticate a token, supply an identity service, grant domain
access or define a Java wire protocol. It is intentionally not mounted in the
public runtime before the identity/gateway contract returns.

The composition owner must supply explicit, reviewed local budgets and a
trusted current-authority resolver. The resolver must check the requested
operation's scope and honor its context deadline. `(nil, nil)` means an
explicitly permitted anonymous request; authority errors must be returned as
errors. Request headers and JSON actor/role values are not trusted here.
The resolver's slot remains occupied until its callback actually returns,
including cancellation cleanup. It is released before domain/engine work.

Route calculation and directions share one route budget. Matrix, trace,
isochrone, optimise, elevation and export each have a separate budget.
Resource/area export and queued resource export share the export budget.
Canonical methods and paths are required; query strings, encodings, empty query
markers and path normalization variants are refused before authority lookup.
The coarse network budget also precedes lookup. Anonymous network and scoped
issuer/subject budgets follow trusted resolution, with bounded bucket counts.
Authority failure never falls back to anonymous work. Limit refusals use 429
and Retry-After; unavailable authority uses 503, invalid authority 401 and denied
operation scope 403. Responses remain private/no-store.

Place this wrapper inside the existing safe telemetry boundary, before the
affected Maps handlers. Keep each handler's body/complexity bounds, native
worker/concurrency checks, current resource ACL and mutation receipt guards.
The wrapper does not forward a trusted identity in request headers: those
handlers must still use their existing resolver and current resource checks.
Public health, capabilities and map resources pass through independently.

Budgets and bucket storage are process-local. This is neither an adopted rated
capacity nor a fleet-wide quota claim. Actual Java-derived anonymous/scoped
clients, ingress composition, native work and reset/recovery must be checked
together before P09-T029/P14-T019 completion. Existing independent machine-job
authority and worker controls are unchanged.

Run the focused tests with the pinned project Go toolchain and project-local
cache: `go test -race -count=1 ./internal/mapadmission`. The owning receipt is
`evidence/acceptance/save-admission/20261103T135708.239102Z/`.
