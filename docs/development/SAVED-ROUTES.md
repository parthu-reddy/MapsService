# Saved route and annotation domain

`make saved-routes-test` runs bounded, owned PostgreSQL/PostGIS integration and a
separate process after an actual database stop/restart. `python3
scripts/implementation/regress_saved_routes.py` runs the migration, CI,
permission/control, metadata, roads, areas, lifecycle and packaging regressions.
It can reuse a report only when every input and artifact hash still matches.

`internal/savedroutes` is a trusted Go adapter using `maps_routing` and
`access.NewRouting`. Product edge/routing/spatial saved-route HTTP remains
unmounted. This is maps engineering; there is no account/session bypass or
rendered save journey. Existing private authority interfaces are unchanged.

Call `Select` with a verified native directions result, its exact options and the
response context/selected alternative. The returned opaque `Path` freezes the
requested ordered/repeated stops, snapped leg endpoints, full geometry,
instructions and SI metrics, native string uint64 edge/way IDs and direction,
engine/graph/profile/gate/coverage/source pins, calculation UTC and selected
alternative. Content hashes detect alteration; they do not confer source rights
or prove native engine compatibility. Selection accepts only the inactive,
coverage-validated static-model contract currently implemented by directions.
The retained native response fixture is explicitly replay, not a new calculation.

`Create` derives an owner/operation/key-scoped stable route ID. Idempotent
commands commit the route, immutable snapshots, audit, receipt and outbox in one
transaction. Same endpoints or identical paths are not deduplication keys.
Every update requires the current route revision. `Rename`, annotation updates
and archive create new route revisions without changing the selected path.
`ReplacePath` explicitly creates a fresh path revision, even for identical bytes.
It never calls the engine, switches graph pins or carries old notes forward.

`PutAnnotation` creates a deterministic ID or replaces one existing note on its
original current path revision. Metadata uses the shared bounded arbitrary JSON
contract: exact decimal lexemes, Unicode, absent/null/empty/false and explicit
complete replacement. Omitted fields are removed, null remains null.
Unresolved typed template references are refused until a routing-owned approved
registry is implemented; private spatial template tables are not consulted.
`RemoveAnnotation` appends a tombstone. Notes have whole-route, point or segment
scope; point/segment positions name a leg, polyline segment and integer fraction
in millionths. Fractions are relative to saved path geometry, not native edges.
A segment has positive path extent. Equal coordinates on a repeated traversal
are distinct positions. Anchors are computed from the frozen path. Notes are
never road facts, and another route cannot inherit them through common roads.

Annotations inherit their route's ACL. A grant shares the selected path and its
notes together. All reads, writes, historical reads and retries check current
actor/resource/grant authority; a revoked grantee cannot replay an earlier write
or inspect old private history. Reads select notes as known at the requested
route revision, only for that revision's exact path. Old notes remain in old
history after a path replacement. There is no automatic carry-forward or rebind.

`Archive` is retained deletion. Authorized history remains inspectable with an
explicit archived state; new notes/name/path edits are refused until restore.
Archive does not revoke grants automatically. Revocation is explicit and restore
never recreates revoked grants. Road identities and facts are independent and
have no cascading foreign key from a saved route. Publication is unavailable;
SQL guards keep saved resources private and coherent. Revisions are append-only
under the service role, with no cross-domain or public private-table grants.

Rendered saving/reload, authenticated private integration, independent annotation
ACLs, approved routing templates/publication, route metadata enrichment and
reviewed carry-forward/import/export remain with their owning work. Synthetic
and replay checks do not establish actual India/source/device/production
acceptance. No all-India build or active release change is performed.

## Live selection continuation — 23 October 2026

The [opt-in native selection and browser save composition](SAVED-SELECTION.md)
adds exact live native creation, name-only editing, rendered save/reload and
same-command interrupted-reply recovery. The domain description above retains
its original contract; its earlier statement that rendered saving is unavailable
is superseded for the owned fixed-principal fixture only. Product mounting and
real identity/private integration remain deferred. Explicit live recalculation,
annotation editing and every full original scenario remain separate unfinished
work; no automatic path replacement or annotation carry-forward is added here.

The subsequent [explicit edit continuation](SAVED-SELECTION.md#explicit-path-replacement-and-path-annotations)
adds opt-in current-authority path replacement, whole/point/segment annotation
editing/removal and read-only historical selection in the owned fixture.
Replacement never carries notes, and historical-note removal is refused through
the current path. Full product/identity/original acceptance remains open.

27 October continuation: the live fixed-principal directions fixture additionally checks subject-only whole notes on actual alternative/shared-edge subset calculations, simultaneous point/segment history after changed ordered stops and bicycle replacement, and captures those commands for actual database/process recovery. Original authenticated/product/source/production gates remain open.
