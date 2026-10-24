# Saving an exact native selection

P10-W04 adds an opt-in Go composition and browser save controls. Product edge,
routing and spatial commands keep saved-route handlers unmounted until the
remaining identity/private integration. Owned fixture principals exercise actual
routing authority and PostGIS storage; they do not establish a logged-in journey.

`routing.DirectionsWithSelection` can publish its final coverage-validated native
response to `savedroutes.Selections`. Each set has a random 256-bit reference,
up to three immutable alternatives, a 30-minute staging lifetime, and independent
32-set/8 MiB budgets. Geometry, requested/repeated ordered stops, selected index,
SI values, instructions, native string IDs, calculation timestamp and every
engine/graph/profile/coverage/source pin remain the exact calculation. At a
budget, staging evicts its oldest set; an evicted reference is explicitly expired
and never substitutes or recalculates a path.

The private POST `/api/v1/saved-routes` accepts only a bounded name and the opaque
selection reference, set ID, directed-path ID, exact calculation timestamp and
alternative index. It checks
current account and resource authority and uses the domain's durable actor/key
receipt. It accepts no browser-authored geometry, options or actor. A reference
confers no private permission. No source/admission decision is implied by a
content hash or token.

A committed save whose response is interrupted can retry the same operation key
and body. After staging expiry or process restart, the deterministic creation ID
locates the original stored revision under current authority. Its exact set,
alternative, exact calculation timestamp and path identity must match; the domain then rechecks the durable
receipt and complete name/path command hash. Missing or changed references fail;
there is no automatic recalculation or path substitution.

The browser exposes **Save selected route**, cancellation and same-command retry.
It remembers only the private route reference in session storage. A successful
save loads through the existing saved-route reader, which verifies SHA-256 and
the native direction contract. **Save route name** uses a strong revision ETag
and leaves immutable path bytes intact. A denied read clears the private value
and overlay; stale completions cannot restore it. Private values and selection
tokens are excluded from public view links. Browser reload loads the stored path
without calling directions.

Reusable validation:

```sh
python3 scripts/savedselection/probe.py --saved-selection \
  --reuse-graph .tools/P09/directions/20261023T044238.118557Z/g4
make saved-routes-test
python3 scripts/roadnative/validate.py
```

The first command verifies the retained sealed tiny graph/source/config/profile
bytes before reuse, runs all 90 legality cases and current native response checks,
then shares one actual routing/PostGIS fixture across root/subpath browser runs.
Five pinned desktop/emulated mobile projects exercise 10 directions tests per
base. Existing alternative and ordered-waypoint tests own save/reload/name-only
assertions. Two separate tests diagnose actual committed-reply disconnection,
cancellation, late replies and denied reads. After both browser bases finish,
all browser-created canonical paths are captured and checked by an independent
process after actual database stop/start. Same-key retries with an empty staging
store must preserve IDs, exact paths and receipts. `--project`/`--grep` retain
explicit selective scope; failed attempts are never folded into a later pass.

First failures, commands, source snapshots, binaries, graph pins, screenshots,
traces and network/console observations are retained. The shared preflight maps
new assertions to existing tests and records measured regression selection.
Historical full browser matrices retain historical scope. Complete original
scenarios, independently shared annotations, approved routing templates and
publication, real authentication/source/India/operator/physical-device and
production acceptance remain open.

## Explicit path replacement and path annotations

The opt-in POST `/api/v1/saved-routes/{id}/path` accepts only `selection` in
exactly the creation reference format. It requires a strong
`If-Match: "saved-route:{id}:{routeRevision}"` and an `Idempotency-Key`.
It freezes that trusted native calculation as a new immutable path revision,
including an identical recalculation. No existing annotations carry forward.
The old path and notes remain accessible through an explicitly selected
`GET /api/v1/saved-routes/{id}/revisions/{routeRevision}`, with current authority
checked again. Historical browser views are read-only; current edits require
loading the current head.

After staging expiry or restart, an acknowledged replacement's exact
`expectedRevision + 1` snapshot can recover its path. Its path revision, set,
alternative, direction ID and literal UTC calculation timestamp must match. The
domain then rechecks the original complete command hash, operation key and
current authority. A new key with an old precondition never creates another
revision, and no recovery path calls the native engine.

POST `/api/v1/saved-routes/{id}/annotations` accepts `id` (empty for creation),
`path_revision`, `scope` and `record_json`. The strict bounded envelope allows
400,000 uncompressed/wire bytes; its embedded record retains the existing
65,536-byte metadata contract, exact numeric tokens and all independent limits.
Record strings use the owning metadata parser instead of a JavaScript numeric
round-trip. Annotation scopes are `whole_route`, `point` or `segment` with
explicit zero-based `leg`, `segment` and integer `fraction_ppm` positions on the
frozen path geometry. These positions are distinct from native edge fractions.
Both point endpoints and positive segment extent are validated by the domain.
Edits replace fields completely, with null/false/empty and absent values distinct.
POST `/api/v1/saved-routes/{id}/annotations/{noteId}/remove` accepts `{}` and
appends a tombstone. Both commands require the current route ETag and a key;
creation/editing/removal never alters immutable path bytes. A note on an older
path cannot be edited or removed through the current head.

Current and historical reads project only that snapshot's active annotations,
including exact `record_json`, scopes and computed anchors. Browser responses
are capped at 16 MiB for the bounded 100-note/64-KiB-record inventory and path.
Metadata is displayed as inert text and is never fetched, executed or promoted
to routing controls. The existing shared raw-member helper preserves decimals
when editing fields and preserves other existing record members.

The browser has an explicit **Replace saved path with selected route** action,
whole/point/segment annotation controls and **Inspect saved revision**. Pending
edits retain one immutable command for **Retry saved route edit**, including
after a cancelled or lost reply. Reload/clear discards that in-memory pending
command; cross-navigation/session recovery remains open. Strong-precondition
or permission failures require current access/reload; a denied read clears
private geometry and notes. Exact path/history/edit recovery, native/backend
and pinned root/subpath browser checks use the existing reusable commands above.
Full original/authenticated/source/India/device/production acceptance remains
open, as do independent note ACLs, approved templates and publication.

The thin saved-selection probe reuses the existing directions runner and declares
its full project integration compile closure with the pinned Go tool, in addition
to all original source/fixture/schema/binary/browser hashes. A provenance-only
composition of an already executed run requires an immutable pre-execution
baseline proving every additional application input unchanged. It retains the
original parent report and every browser report; it does not rerun, merge or
relabel a failing inventory. New ordinary runs freeze the complete closure before
dispatch. Native metadata/area/saved-route/road/workflow runners use the same
closure helper and retain their explicit domain fixture inventories.
