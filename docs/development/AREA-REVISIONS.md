# Canonical area revisions (P08-W04)

`internal/areas.Repository` is an unmounted Go domain composition. It reuses
`access.Store` for trusted identities, current account/grant checks, resource
locks, durable actor/operation/key receipts, audit and outbox. It does not add
an anonymous mutation endpoint, a new identity system or an active release.

`Create` and `Replace` accept a complete decoded document. Every new save runs
the owning W02 validator while current authority is locked. The immutable row
binds full canonical coordinate bytes, canonical document bytes, SHA-256,
source/coverage release and snapshot, validation policy, WGS84 metrics, actual
author, lifecycle and operation. Callers cannot supply a validation token or
summary. No repair, clipping, simplification or automatic publication occurs.

Replacement is explicit: omitted optional members or attribute keys are removed;
null, false, zero, empty and missing remain distinct. Retry identity uses the
sorted-key decoded input and preserves nonzero numeric spelling. Whitespace
and object order normalize; a different coordinate order or numeric spelling is
a different operation body even when it describes an equivalent shape. Receipts
return the original operation result, and are reauthorized on replay. A replay
needs no working geometry validator and creates no second event/revision.

`RevisionInfo.ETag` and `ParseETag` implement one strong resource-bound revision.
Missing expected revision returns 428 PRECONDITION_REQUIRED after authorization;
stale writes return 412 STALE_REVISION; changed retry input returns 409
IDEMPOTENCY_CONFLICT. Existing access adapters retain `errors.Is(ErrConflict)`
compatibility. A future HTTP adapter must parse If-Match, enforce its request
controls and translate these domain results; no HTTP behavior is claimed here.

`Archive` is reversible deletion. It appends an immutable archived snapshot and
removes the area from current list/point discovery. Retained detail, history and
export still require current object permission. `Restore` appends the retained
shape and its original validation context; it does not imply validation against
a different release. Restored old unvalidated drafts remain drafts and cannot
enter spatial discovery. Editing an archive requires restoration first.
Physical deletion/retention policy and publication remain separate work.

`Get`, `GetRevision`, `History` and `Export` buffer data through permission-locked
commit. Export uses the explicit maps-area-v1 / EPSG:4326 envelope, with no owner
or grant authority. Saved validated bytes and high-precision decimal metadata
round-trip exactly. Historical W01 unvalidated drafts stored JSONB only: their
stored hash identifies the original input, and their retrieved spelling may
reflect JSONB numeric formatting. They are never relabelled canonical.

`List` and `AtPoint` select only active validated matching areas and current
permitted records before LIMIT, hold shared authority locks, then recheck grant,
head and predicate after locks. `ST_Covers` includes outer and hole boundaries,
excludes hole interiors, preserves island/part matches and returns every
permitted overlap through bounded pagination. No unfiltered total is returned.
Pages contain summaries rather than large documents. Limits are 1–50. UUID
`after` and descending revision `before` are domain continuations; a full page
may be followed by an empty terminal page. Any future external cursor must bind
its identity/query/context and must not present this domain selector as a signed
product cursor. Queries use finite WGS84 coordinates; malformed/budget errors
are explicit and dependency errors never masquerade as an empty result.

All calls have a five-second parent bound. Geometry keeps W02's two slots and
native SQL bounds. Compose authority and validation with separate capped pools:
a save holds an authority transaction while acquiring a validation connection.
The native fixture uses at most four authority and two validation connections,
a 256 MiB/one CPU/96 PID client, and bounded disposable PostGIS. Saturation,
cancellation, SQL locks, failed validation and commit errors leave prior heads,
revisions, audit, outbox and receipts intact. This is finite local engineering
evidence, not rated capacity or device/production acceptance.

Migration 0014 preserves old rows and prior migrations. It adds canonical data,
shape/document identity checks, a spatial index and lifecycle/head consistency
constraints. Revision UPDATE/DELETE remain unavailable; only head/lifecycle
columns become writable to maps_spatial. Routing/Martin receive no private read
privileges. The existing publication guard stays closed pending product work.

Reusable verification:

```sh
python3 scripts/arearevisions/probe.py
python3 scripts/arearevisions/regressions.py
```

The first command runs W01 and W02 native regressions, saved-revision cases with
fixed owned principals, two explicit save/revoke orderings, and a new process
after an actual database stop/start. It retains commands, source snapshots,
binary/image/input/artifact hashes, first failures and ownership-checked cleanup.
The second runs database, CI, permission/control, native editor, lifecycle and
packaging regressions sequentially, with exact-current selective resume support.
There is no new rendered journey in W04: W05 owns saved editor integration.
Original scenarios, source/India rights and coverage, identity/private overlays,
physical devices and production remain open. No new human resource is required.


## Unmounted full-document replacement transport — 27 October2026

ReplacementHandler accepts PUT or PATCH /api/v1/areas/{id} with a complete bounded JSON area document, a strong resource-bound If-Match and idempotency key. PATCH is full-document replacement; it does not implement JSON Merge Patch. The verifiedprincipal resolver is supplied by the host; headers/body never grant identity. Shared origin/CSRF/quota wiring and product mount remain deferred to Java integration. Missing precondition returns428, stale412, bounded oversize413, deadline504AREA_TIMEOUT and safe stage/correlation diagnostics. Current native proof131926 includes currentPATCH200, missing428, real rowlock timeout/noeffects, browser-independent inert URL canary and actualDB/processrestart. Source/Java/fullunit/production admission remains separate.

27 October unmountedreadtransport: `areas.ReadHandler` acceptsGET `/api/v1/areas`, `/at-point?lon=&lat=`, `/{uuid}` and `/{uuid}/history`, pages1–50 and canonicalUUIDafter. Trustedresolveronly; anonymousonlycurrentpublicrecords; private,no-store; summariesomitdocument/name/geometry. Five-secondboundedreads andcorrelatedfinite area_read/area_revision_read failurediagnostics. Currentdomainselectorsarenot signedpubliccursors. Java integrationstillownsproductmount, authentication andingresspolicies.
