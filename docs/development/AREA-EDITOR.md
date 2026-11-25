# Area studio — P08-W03

The application area studio reuses pinned MapLibre 6.15.0, Terra Draw 1.38.0 and
its MapLibre adapter 1.5.0. Open it from the public map tools. It has an independent
map using the same checked public asset release. Drafts and history remain only
in this tab; closing/reopening the studio retains the draft, while reloading the
page discards it. No draft coordinates, metadata or repair history enter URLs,
browser storage or public map links.

Draw an exterior, select a part to add a hole, or add a disconnected part. Stable
part/ring IDs live outside the drawing library's mutable properties. Coordinate
forms provide a keyboard alternative to pointer/touch edits. Whole-draft undo and
redo preserve untouched components. Invalid topology remains an editable draft;
the server decides validity and full product coverage. Style switches preserve
native editor overlays and unfinished drawing. Closing the studio cancels an
unfinished gesture and preserves the preceding completed draft.

Imports use the explicit JSON envelope below. Unsupported CRS/schema, authority
properties, duplicate keys, invalid numeric values and over-budget geometry are
refused by the Go parser before use. Import preview does not change the draft;
"Use imported draft" replaces it. The browser checks file size before reading it and uses fatal UTF-8 decoding;
malformed bytes and unsupported BOM input cannot silently replace text. The
rendered round-trip downloads the canonical file and imports that same file.
The read-only HTTP adapter additionally caps bodies at 10,000,000 bytes, refuses
any `Content-Encoding` with 415 (compressed request bodies are unsupported), and
admits at most two request bodies concurrently.

```json
{"format":"maps-area-v1","crs":"EPSG:4326","document":{"name":"Example","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.97],[77.61,12.97],[77.61,12.98],[77.6,12.97]]]}}}
```

The document uses W01 name/address/category/attributes contracts and W02 inclusive
25,000-position, 100-part and 100-total-hole budgets. Imports do not carry owner,
visibility, grants or server revision authority. File paths and URLs are never
fetched or extracted. Text is rendered through React as inert data.

"Validate area" calls W02's read-only validator. Canonical export uses the returned
full binary64 geometry, orientation and WGS84 metrics, rather than the editor's
display coordinates. The exported document contains explicit CRS/schema and the
original typed metadata. The server supplies canonical raw metadata JSON separately;
its accepted decimal values/spelling survive browser parsing, geometry/name edits
and export without binary64 substitution. Editing invalidates old metrics/export immediately;
request generations and abort/deadline handling fence older successes/failures.
Export is a validated draft snapshot, not an acknowledged durable saved revision.

"Preview repair" calls bounded PostGIS ST_MakeValid and then full W02 validation.
The derivative is displayed alongside the original draft with part/hole counts,
area and reason. Mixed/nonpolygonal output is refused; no pieces are silently
dropped and no coverage clipping occurs. Declining changes no draft. "Accept
repair" explicitly replaces draft geometry with new component identities; undo
restores the exact original shape and identities. Original/derivative/reason stay
in bounded in-memory repair history. Undo/redo retains at most 100 snapshots and
8 MiB of serialized state across both stacks; repair history has an independent
100-entry / 8 MiB serialized budget. Older entries expire. Durable consent
auditing belongs to W04/W05 saves.

`areas.EditorHandler` is an unmounted read-only building block: import, validate,
and repair POSTs only. The production edge exposes none of these routes. Its
constructor currently accepts only the owned inactive synthetic coverage policy.
A later authorised adapter must supply current context/admission; W04 must bind
validation, concurrency and idempotency to persisted canonical revisions, and W05
must integrate current permissions/overlays. No anonymous private writes are added.
Without that adapter the studio retains its draft and reports validation as
unavailable. Authentication/session work remains deferred.

Reusable validation:

```sh
node --test tests/areas/document.test.mjs
python3 scripts/areaeditor/probe.py --project chromium-desktop
python3 scripts/areaeditor/probe.py
python3 scripts/areaeditor/probe.py --base /maps-service/
python3 scripts/areageometry/probe.py
```

The area harness owns a labelled disposable PostGIS fixture, capped native Go
worker, separate-origin HTTPS ingress, pinned browsers and public map fixture.
It retains every attempt, input/binary/image hashes, diagnostics, screenshots and
failure traces. `--native-only`, `--project` and `--grep` are explicitly selective
inventories. Operator/setup failures and later retries remain distinct. Physical
mobile touch, full original scenarios, actual source/India coverage, durable
saved round-trips, deployment and production acceptance remain open.

## Resource ownership and leak regression

Closing or unmounting the studio aborts its asset fetch and editor request, clears
the request/download timers, revokes owned download URLs, stops Terra Draw and
removes its MapLibre instance even if editor shutdown fails. Removed instances
cannot commit queued drawing callbacks. The document keyboard listener is removed
with the dialog. The current tab draft and bounded history intentionally survive
dialog close; leaving the page releases the component. File decoding is bounded
before reading and generation-fenced; streaming response decoding cancels the
reader before accumulating more than 10,000,000 bytes and releases its lock on
success, refusal, invalid UTF-8 and cancellation.

The Go handler closes request bodies exactly once, including early refusals. A
cancelled context closes blocked reads and releases admission slots; validation transactions, pool leases and deadlines have scoped cleanup.
Repeated native tests observe GC-retained heap/goroutines, zero acquired pool
leases and no idle transactions. Browser regressions repeat eight actual dialog
open/style/close cycles, accounting for WebGL contexts, workers, document listeners
and blob URLs without retaining removed objects. Chromium additionally records
three forced-GC heap and DOM samples after warm-up, with bounded growth gates.
These finite synthetic observations do not prove the absence of every leak,
physical-device/GPU process memory behavior or production capacity.
