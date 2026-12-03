# Metadata and optional templates — P10-W01

The Go package `internal/metadata` owns the common bounded value/subject/template
contract. `SpatialStore` persists area metadata under the spatial authority ledger.
Road and saved-route subjects have shared value contracts; their owning routing
adapters, exact scopes and bindings belong to W02/W04. No metadata HTTP route is
mounted by this slice. Identity/product integration remains deferred.

Run `make metadata-test` for an owned, capped, disposable PostGIS fixture, exact
source/binary/artifact hashes, ordinary race tests, JSON Schema checks, native
transactions, restart recovery and owner-checked cleanup. No user release, upload
or database is migrated by this command. The first run and every retry are retained
separately under `evidence/P10/contract-runs/`.

## Record input

```json
{
  "schema_version": 1,
  "subject_kind": "custom_area",
  "subject_id": "00000000-0000-4000-8000-000000000101",
  "subject_revision": "1",
  "attributes": {"local_name": "Market access", "follow_up": false},
  "template": null,
  "valid_from": "2026-10-21T00:00:00Z",
  "valid_to": null,
  "sources": []
}
```

Subject kind/ID/revision are required. The three kinds are `road_section`,
`saved_route`, `custom_area`; IDs/revisions are case-sensitive bounded strings.
The spatial adapter additionally requires canonical lowercase UUIDs and positive
decimal area revisions referring to an existing validated area. It requires
current edit access to that area; reads require current access to both the
metadata record and area. Draft, unavailable or foreign-domain subjects cannot be
used. Authority creates record IDs/ownership/revisions and private draft state;
these fields cannot be supplied in the input envelope. Same names in attributes
are inert custom data. Metadata objects cannot publish through generic authority
operations: a deferred SQL guard requires a coherent private draft head.

Metadata is arbitrary JSON with no contractor, project or source requirement.
Missing, null, empty string, false and zero stay distinct. Objects sort keys;
Unicode codepoints are not normalized. Duplicate decoded keys, invalid UTF-8,
lone surrogates and U+0000 are rejected. Nonzero decimal lexemes survive storage
in canonical bytea, alongside checked JSONB/hash indexes. Zero canonicalizes to 0.
Numeric integers outside ±9007199254740991, overflow and nonzero underflow are
rejected before lossy conversion; use strings for larger IDs/exact client decimal
values. Browser forms must preserve canonical raw decimals rather than round
them through JavaScript Number.

Inclusive limits are 65,536 submitted or canonical UTF-8 bytes per complete input,
64 top-level attribute fields, container depth 8 (attributes depth 0), 16,384
UTF-8 bytes per string/key and 1,024 items per array. Whole-body excess is
413 PAYLOAD_TOO_LARGE; parsed complexity is 422 TOO_COMPLEX. Invalid JSON is
400 MALFORMED_REQUEST, duplicate keys 400 DUPLICATE_KEY, unsafe numeric tokens
422 UNSAFE_NUMBER. Decode accepts uncompressed JSON readers. A future HTTP
adapter must separately reject encodings or bound compressed and expanded bytes.

Valid-time fields are optional/null, strictly UTC RFC3339 with Z and at most nine
fractional digits. Nonempty intervals require from < to and use [from,to).
Recorded time comes separately from the database; this slice stores the contract,
with effective-time selection/editing deferred to W03/W05. Source strings and
URLs are stored as data. No network fetch, evaluation or routing compilation
occurs. Provenance is unsourced/unverified unless independently established.

## Templates and revisions

```json
{
  "schema_version": 1,
  "name": "Inspection",
  "additional_fields": true,
  "fields": {
    "condition": {"type": "enum", "values": ["good", "review"]},
    "length": {"type": "number", "unit": "m"},
    "follow_up": {"type": "boolean", "required": true}
  }
}
```

Template fields support text, long_text, number, boolean, date, datetime, enum,
url, reference and json. A number's optional unit is part of the pinned immutable
definition; conversion is explicit future work. Dates are Gregorian YYYY-MM-DD;
datetimes follow the UTC rule. URLs must be absolute HTTP(S), but can name local
addresses because they are never fetched. References are inert strings without
implicit resolution. Enums contain unique strings. Fields default to optional;
explicit null requires nullable=true. Additional fields default to allowed.
Unknown definition properties are rejected. There is no executable schema or
editor-provided regular expression.

A record optionally pins `template: {"id": "UUID", "revision": 1}`. Validation
and the returned immutable template snapshot use that exact revision, never the
latest labels/types/units. Edits append revisions using current authority and a
required expected revision (missing/stale map to existing 428/412 errors in a
future HTTP adapter). Retirement is another immutable revision. Retired templates
reject all new record uses; existing records and historical definitions remain
readable. An active template may accept explicitly pinned older forms. Every
record can also omit the template entirely.

Actor + operation + key scope durable retries. Changed payload/key reuse conflicts;
concurrent identical creates commit one snapshot, audit event, outbox row and
receipt. Templates and area records have different operation namespaces. A failed
outbox sink preserves acknowledged content. Domain writes, current permissions,
related-resource locks and snapshots share one transaction. SQL revision tables
deny UPDATE/DELETE, enforce subject/template references and verify canonical bytes
against JSONB and SHA-256. Other service roles receive no table grants. Only the
new migration 0015 is added; migrations 0001–0014 remain unchanged.

This is native/fixed-principal engineering evidence. Rendered metadata forms,
record correction/publication/lifecycle, routed enrichment, authenticated private
journeys, full original scenarios, source/India coverage and production acceptance
remain with their owning later work. Existing area embedded attributes remain
area-owned and are not rewritten into generic records.
