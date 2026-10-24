# Custom-area drafts — P08-W01

`internal/areas` is an unmounted Go domain adapter. `CreateDraft` creates one
private draft using the existing `access.Store` authority, grant, audit, receipt
and outbox ledger. It never provisions actors. No application HTTP route, public
projection or browser editor is added. Fixed test principals are dependency
integration fixtures, not authenticated product journeys.

Run the reusable isolated check:

```sh
python3 scripts/implementation/probe_areas.py
```

The runner uses pinned Go and PostGIS images, a unique labelled network/database
with no published port, capped clients, private generated credentials, bounded
commands and ownership-checked cleanup. Each invocation retains commands,
stdout/stderr, image/binary/input/artifact hashes and any failure under
`evidence/P08/schema-runs/`. Original source documents and existing resources
remain unchanged. `freeze_area_regressions.py` additionally verifies database,
CI, lifecycle and packaging sequentially in a private source/dependency copy.

The draft contract requires `name`, `attributes`, and a GeoJSON geometry object
whose type is Polygon or MultiPolygon. `address` and `category` are optional and
can be explicitly null. The address fields are formatted, house_number, street,
locality, district, state, postal_code and country_iso; each is string or null,
and country_iso is two uppercase letters. Postal codes remain text. The
[schema](../../contracts/schemas/area-draft.schema.json) documents this envelope.
Owner, visibility, publication, role, resource ID and revision are not accepted
from the document. The authority adapter derives ownership from trusted context.

Arbitrary attributes accept text, JSON numbers, booleans, null, arrays and nested
objects without a template. Missing members, explicit null, empty text, false and
zero remain distinct. No merge/delete behavior is implicit: W04 will implement
explicit add/replace/remove operations. HTML, URLs, prototype-like keys and
formula-like text are inert stored JSON; there is no fetching, rendering or
spreadsheet exporter in this slice. Future render/export owners must apply their
own escaping and format rules.

The adopted inclusive budgets apply: 10,000,000 uncompressed request bytes,
65,536 metadata record bytes including the implicit custom_area/UUID/revision-1
envelope, 64 top-level attribute fields, container depth 8 (attributes depth 0),
16,384 UTF-8 bytes per attribute string/key and 1,024 array items. Name, address
strings and category also have a 16,384-byte ceiling. Request/record overflow is
413 PAYLOAD_TOO_LARGE; metadata complexity is 422 TOO_COMPLEX. A hard parser
container depth of 16 and numeric token length of 1,024 bytes additionally bound
parsing. Transport compression is unsupported by this adapter; a future HTTP
adapter must separately enforce both adopted streaming byte budgets.

Duplicate keys, including escaped aliases and nested duplicates, reject with
400 DUPLICATE_KEY. Malformed Unicode/JSON, unknown envelope/address fields and
U+0000 reject before mutation. U+0000 is unsupported because PostgreSQL text and
JSONB cannot preserve it. Unicode is otherwise retained without normalization,
transliteration or truncation. Nonfinite/out-of-range numbers, nonzero underflow
and integral values outside ±9007199254740991 reject with 422 UNSAFE_NUMBER;
large identifiers must be strings. Nonzero numeric lexemes are retained when
canonicalizing input; all zero forms become 0. JSONB may change numeric spelling
while preserving its value. Object keys sort and insignificant whitespace is
removed for request identity. Numeric spelling changes can therefore conflict
on a retry even when their mathematical value is equal.

`CreateDraft` accepts an ASCII idempotency key of 16–128 letters/digits/underscore/
hyphen. It derives a stable actor/operation/key UUID and a separate operation
namespace for the existing durable receipt ledger. A retry returns the original
receipt under current authority; a different canonical body conflicts. Six
simultaneous real calls must produce one snapshot/event/outbox effect. Keys and
document values are not added to audit/outbox payloads.

Migration 0013 adds `spatial.area_records` and append-only `area_revisions`.
Resource-kind/owner/author foreign keys and a deferred current-snapshot foreign
key prevent orphan or missing-snapshot commits. The spatial service receives
only SELECT/INSERT on these new tables. Routing, ingestion, Martin and PUBLIC
receive no new privileges. Draft insertion requires private authority, and an
unvalidated area cannot be published through an authority update. No existing
row or release is activated or rewritten. W02 must add authoritative geometry,
coverage, shape identity and geodesic metrics before a draft can become a usable
area; W04 owns head/lifecycle edits. Original scenario, identity/product,
source/coverage, rendered/physical-device and production gates remain open.
