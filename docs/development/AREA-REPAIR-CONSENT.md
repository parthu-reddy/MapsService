# Explicit repair consent and immutable provenance

The unmounted area adapter separates read-only preview, local acceptance and a
committed save. `POST /api/v1/area-editor/repair` returns the canonical derivative,
independent geometry summary, original input hash and `preview_sha256`. Declining
or accepting a local preview performs no database mutation.

Saving the exact accepted draft uses `POST /api/v1/areas/{id}/repair` (replace) or
`POST /api/v1/areas/repair` (new), with the original complete JSON document as its
body. Required headers are `Idempotency-Key` and one strong
`If-Repair-Match: "area-repair:<preview_sha256>"`. Replacement also requires the
existing resource-bound `If-Match: "area:<id>:<revision>"`. The original 10 MB
body and five-second mutation budgets remain. No compression or wrapper adds an
alternate body path; exact decimal metadata survives.

Within the existing current-authority transaction, the validator recomputes the
preview and compares the complete fingerprint, including canonical document and
validation/coverage context. A mismatch refuses with409; missing consent refuses
with428 and stale resource revision with412. The canonical area revision,
immutable sidecar, head, audit event, durable receipt and outbox commit together.
A sidecar failure rolls everything back. The command emits correlated safe
operation/stage/duration/cause diagnostics without document or geometry content.

The sidecar in migration0028 identifies the exact saved revision, input and
preview hashes, `postgis_makevalid_v1`, and the fixed explicit-consent reason.
Current permission applies to reads and retries. A later ordinary edit does not
inherit the reason, and historical repair provenance remains immutable. Durable
same-key replay returns the committed receipt after current authority checks.
The browser retains an uncertain save's original body, key and consent header.
Undo/redo can restore the exact accepted local draft before saving; loading or
acknowledging a saved draft clears its unsaved consent.

The browser fixture exercises actual rendered controls and native stores under
five pinned desktop/mobile browser profiles at root and `/maps-service/`.
Independent authored triangles and GeographicLib metrics cross-check the repair.
See [scenario proof](../../evidence/P08/scenarios/P08-T014/manifest.json) for commands,
input/artifact hashes, first failures and scope. Native transport observations
validate against `contracts/openapi/area-repair-candidate-v1.json`.

The adapter is not mounted on product/private routes. Java identity, gateway,
CSRF/origin/quota integration, source/India and whole-unit/production acceptance
remain separate requirements.
