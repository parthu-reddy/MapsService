# Reviewed graph changes and metadata transfer

P10-W06 is an unmounted Go domain capability. Identity remains deferred. No
release pointer is changed, and no product correction/import/export endpoint is
mounted. Operator release/rebinding job orchestration belongs to P13-W04.

`roads.Store.ReviewRebinding` takes the current section revision, an explicit
accept/quarantine decision, a 1–1024-byte nonblank UTF-8 reason and an optional
target selection. The target catalog must already be installed by its operator.
The same transaction appends the section snapshot, review, current authority,
redacted audit, durable receipt and outbox event. Retries use the same exact key
and body. Missing/stale revisions, competing reviews, failed audit/review inserts
and cancellation cannot leave a partial head. SQL service privileges prohibit
review mutation and cross-domain private reads.

Accepted mappings preserve the durable road/section ID and scope/direction.
Every clipped source and target polyline segment must remain continuously
covered by the other selected trace, with matching carriageway, grade and
canonical/traversal direction. Native arc-length fractions clip the actual
shape; endpoint chords cannot approve shortcuts, changed interiors or gaps.
Coverage uses a conservative angular corridor bounded by two metres of spherical
distance. Near misses can therefore require review at high latitudes even when
their geodesic separation is below two metres. No wider admission is inferred.
Split and
merge mappings require an explicit reviewed selection. Deleted, ambiguous,
reused-ID, changed-carriageway/grade and realigned associations remain quarantined.
Quarantine retains the source graph/scope as review-required and records the
target graph and any candidate separately. Ordinary section edits refuse a
cross-graph change, so they cannot bypass this review. Historical snapshots stay
readable under current authority.

Records never follow a new section revision automatically. Fresh enrichment
selects only the current matched section, exact graph/profile/catalog and current
published record. `CorrectMetadataBinding` explicitly advances the same record
to an accepted current section revision, preserves all exact fields/sources/dates,
and makes it a private draft. A separate current publisher must publish it.
Withdrawal/correction and changed heads immediately affect fresh projection;
there is no shared enrichment/export response cache. The batch projection rechecks
the current section head and locks it through projection, even if an earlier
candidate scan selected a prior binding. Existing HTTP inspection
uses private, no-store responses and rechecks publication after path pinning.
Previously delivered bytes cannot be recalled.

## Single-record transfer v1

`metadata.Transfer` and `contracts/schemas/metadata-transfer.schema.json` freeze
the envelope: `schema_version`, actor-scoped `source_key`, `record`, and `context`.
Ownership, ACLs, author/history, lifecycle and approval are excluded. Unknown or
duplicate envelope/record members and unsupported schemas are refused. Sources,
effective dates, absent/null/empty/false/zero, Unicode and exact accepted decimal
tokens survive. Formula/script/URL-looking values remain inert data; no server
fetch or execution occurs. Existing record/template numeric and type rules apply.

Complete expanded and canonical transfers are limited to 131,072 bytes, with
65,536-byte record/context limits. Source keys are 1–128 ASCII identifier bytes.
Each operation transfers one whole record; it has no unbounded history or batch.
Domain transaction lock/statement deadlines and caller cancellation still apply.

- Roads: `ExportMetadata` requires current export permission on the record,
  section and road because its context contains private binding geometry.
  `ImportMetadata` requires current edit permission on the existing subject and
  exact installed catalog/current matched binding. Imports cannot admit a graph,
  create a subject or reinterpret old edge IDs. A template reference resolves only
  through routing's immutable registry: the actor must currently have template
  read access, the template must remain active, and the exact referenced revision
  must validate the fields. Active historic revisions retain their original units
  and meaning; the latest definition is never substituted. Transfers contain a
  reference, never an imported definition, grant or approval.
- Areas: `ExportAreaRecord` requires record and area export permissions. Its
  context is the selected canonical revision's geometry/coverage summary.
  `ImportAreaRecord` requires the exact current active validated area and any
  pinned template's current permission/validation. It cannot import geometry or
  alter template definitions.
- Saved paths: `ExportAnnotation` requires current route export permission and
  selects one active note on the current active path. `ImportAnnotation` requires
  a current route revision/edit permission, the exact saved-path hash/revision
  and valid whole/point/segment scope. Recalculated, reversed, removed or archived
  paths cannot inherit a transferred note.

The current verified caller becomes the owner of a newly imported road/area
draft. Reimporting the same source key and payload returns its durable receipt
without duplicate data/events. Changing the payload with that key conflicts.
Saved annotations remain under the existing route ACL. None of these operations
can restore a revoked grant or retain exported data on the server after denial.
Current authorization is held through export construction and commit. Duplicate
receipt replay is an acknowledgement, never cached export content.

Road import and binding correction check current section/road/template authority
inside the mutation guard before both receipt lookup and new effects. The current
matched section/catalogue remains locked through commit. Binding correction reads
its original immutable record revision on replay and changes only the explicit
subject revision. It validates the original template pin, creates a private draft
and preserves earlier records/definitions. Revoked subject/template access and
retirement refuse both fresh commands and identical-command retries without new
effects. Existing permitted records/history/exports retain their immutable meaning
after retirement; retirement does not rewrite or implicitly withdraw publication.

## Reusable checks and boundaries

```sh
make metadata-corrections-test
python3 scripts/implementation/regress_corrections.py
python3 scripts/roadtemplates/verify.py --transfer --resume <prior-report.json>
python3 scripts/roadtemplates/verify.py --transfer --curved-trace --resume <prior-report.json>
```

The native composer accepts `--roads`, `--metadata`, and `--saved` report paths
for exact input/artifact-checked selective reuse. Regression `--resume` likewise
reuses only current proof. Fresh bounded PostGIS fixtures and process/database
restart are owned by the existing domain runners. Original failures stay
separate from selective retries. Rendered sources are unchanged; existing browser
proof retains its scope, with the changed Go closure receiving fresh foundation
browser/CI checks.

The template-transfer verifier reuses the existing road inventory/restart,
15-group area metadata native superset, transfer schema, telemetry and scoped
workflow/lifecycle/packaging runners. Exact-current database and permission
prerequisites are reused; metadata primitives are covered once by the editor
superset. Four actual PostgreSQL blocker orderings cover import/correction versus
retirement. This is bounded domain evidence, with no rendered transfer journey.

The curved-review continuation reuses the native bridge geometry in explicitly
synthetic source/target graph aliases and the existing database/restart runner.
It exercises shortcut refusal, unchanged-shape review, explicit private-draft
correction and publication; it does not build or approve a new engine graph.

General actual engine/catalog upgrade bridging, authenticated product transfer/review UI and
HTTP disconnects, distributed caches, operator job/release orchestration, full
original scenarios, actual sources/India, physical devices and production remain
open. No new human upload, paid infrastructure or whole-unit lessons is due.
