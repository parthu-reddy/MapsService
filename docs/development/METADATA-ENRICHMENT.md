# Bounded descriptive metadata inspection

P10-W05 maps engineering uses the existing Go spatial/routing capabilities and
TypeScript map workspace. Default product services do not mount inspection or
private metadata routes. The owned area browser fixture mounts the adapter with a
fixed publisher. This is engineering evidence, not an authenticated journey.

`metadata.SpatialStore.EnrichArea` selects current published records on an explicit
canonical area revision. `roads.Store.Enrich` selects current published records on
current matched sections using an exact immutable graph/profile/catalog path.
Section, point, interval, whole-road and directional matching use W02's contract;
geometry crossing/proximity cannot match. Repeated section bindings deduplicate
identical occurrence/edge/from/to values. Repeated path visits retain separate
sequence numbers. Distinct records with contradictory values remain distinct.
Exact JSON, source strings, effective dates and pinned area templates survive.
Public projections exclude private subject geometry, labels, authors and history.

`roads.Store.PutMetadata` writes a complete private record against a permitted
section and road revision. Publishing is a separate current publisher action;
editing withdraws publication. Immutable routing-owned revisions, current-authority
retries and atomic audit/outbox use the existing authority transaction. Migration
0019 grants no spatial-private access, revision mutation or catalog admission.
Routing template references remain refused until a routing-owned registry exists.

`savedroutes.Store.Enrich` checks current route authority independently of cached
geometry, reacquires current route authority through the complete projection and
refuses a concurrently changed route snapshot. It selects only active notes on the explicit current path revision.
Private saved-path notes never become public road facts. Archive, replacement,
revocation and wrong-path requests cannot preserve their old projection. Private
road/area draft previews continue to use their editor APIs; enrichment excludes
unpublished road/area content even for its editor.

The inspector is a companion projection after path calculation. It takes no
engine options and changes no geometry, ETA, selected alternative or control
revision. An ordinary field named `avoid`, `cost`, `closed` or `contractor` remains
text/JSON. No field is fetched, compiled or inserted as HTML. Typed routing-control
compilation belongs to P10-W07.

## Adopted engineering limits

- At most 128 trusted path spans, 21 candidate records per scan, 20 returned
  records and 256 unique matched intervals per record.
- At most 262,144 encoded response bytes. Whole records are atomic; record/byte
  caps return explicit truncation and continuation. An individual record whose
  complete intervals cannot fit is explicitly refused, never silently shortened.
- One authority page and one batch document query, independent of edge count;
  current-authority checks remain bounded by the candidate count. No per-edge SQL
  requests, unbounded history or shared/private response caches.
- A five-second request context, three-second database lock timeout and existing
  five-second database statement timeout. The client cancels after six seconds.
- HMAC continuations bind selection, effective instant and last scanned ID for
  five minutes. Every continuation rechecks current publication/access. An empty
  filtered scan can still have a continuation; the UI exposes it explicitly.

These are tiny-fixture engineering limits, not rated production performance.
The long-path native inventory records actual response bytes/query duration.

`inspection.Handler` requires a trusted identity resolver, at least 32 random
secret bytes and Go-owned readers. Product mounting must supply secure runtime
key material; never put it in source, documents or URLs. Fixed keys in test binaries
are disposable fixtures. Readers resolve route IDs against accepted server-side
path context; browser-authored native edge walks are not authority.

GET `/api/v1/inspection/areas/{id}/{revision}` is mounted only in the owned browser
fixture. The configured live adapter uses `routes/{staged-token}/{alternative}` and
`saved-routes/{id}/{path-revision}`. The token binds the entire accepted calculation,
including the literal native timestamp; a geometry ID alone cannot identify it. Only a signed `cursor` query is accepted; actor, SQL and routing options
are refused. Responses use `Cache-Control: private, no-store`. The inspector
validates target IDs, caps streamed bytes, replaces pages, clears on denial,
cancel/selection changes and ignores late results. Raw decimal tokens remain
strings at the transport boundary and are rendered without lossy reconstruction.

## Reusable checks

```sh
make enrichment-test
python3 scripts/implementation/probe_metadata_browser.py
python3 scripts/implementation/probe_metadata_browser.py --base /maps-service/
python3 scripts/implementation/regress_enrichment.py
python3 scripts/implementation/verify_enrichment.py
```

The browser runner owns disposable PostGIS and pinned local Playwright fixtures.
Inspect/publish/withdraw actions use rendered controls, with retained screenshots,
traces, console/network evidence and no automatic retries. Smaller smoke runs can
use `--project chromium-desktop --grep inspector`; they are selective evidence.
A sandbox that aborts Chromium before launch needs the existing owned-browser
execution permission, not a browser security bypass.

multi-catalogue/profile deployment and private road/area enrichment policies,
actual session/HTTP disconnect journeys, independent annotation ACLs, routing
schema registry, original complete scenarios, data rights/India, physical devices
and production remain open. Existing human responsibilities carry forward; this
engineering slice needs no new upload or paid provision.


## Live native route and current saved-note adapters — 23 October 2026

`routeinspection.Native` resolves the selected alternative from the bounded
server-owned staging store. `roadnative.Bridge.Direction` pins graph/profile,
checks the unchanged directed walk against exact native trace evidence for every
leg, converts partial native fractions with the existing bridge and refuses an
incomplete/mismatched catalogue. It never requests a new route calculation.
The opaque staged token also distinguishes calculations with identical geometry
IDs. Expired/evicted sets cannot be inspected; users calculate again explicitly.
Catalogue coverage and profile availability are configured capabilities; an
unsupported native path is unavailable, not an empty successful metadata page.

Only after path verification does the existing batch reader project current
public published road metadata. Withdrawal is rechecked for a previously
calculated path. Descriptive `closed`/`cost` values, contradictory records and
unverified sources remain independent of the routing policy and ETA. The
configured fixture groups four self-authored native ways explicitly and supports
its car profile; this is not general graph enumeration or source admission.

`routeinspection.Saved` returns only active private notes for the explicit current
saved path, under current authority. Public road metadata uses its own reader
and separate response target. Historical note inspection uses the saved revision reader instead.
The inspector resets after route edits/path replacement, is locked during a
pending edit, and is absent while viewing historical revisions. Neither adapter
is mounted by the default edge, spatial or routing commands.

Reusable affected verification (all five pinned projects and both prefixes):

```sh
GOMAXPROCS=2 python3 scripts/directions/probe.py --saved-selection \
  --reuse-graph .tools/P09/directions/20261023T125625.545474Z/g4 \
  --grep 'native metadata inspection|native alternatives switch'
GOMAXPROCS=2 python3 scripts/savedselection/regress.py \
  --resume evidence/P10/saved-selection-regressions/20261023T131133.729536Z/report.json
```

The first command verifies/copies the owned sealed graph before fresh native,
HTTP/browser and actual database/process-restart checks. The second reruns only
changed domain/workflow/CI inputs and retains exact-current prerequisite reuse.
The canonical scoped recorder is `scripts/liveenrichment/record.py`; final
product-mount/plan/contracts/preservation checks use
`scripts/liveenrichment/finalize.py`. Prior full matrices retain historical scope.


## Persisted saved-path public-road inspection — 23 October 2026

`routeinspection.SavedRoads` resolves `saved-route-roads/{id}/{path-revision}`
from durable storage. `savedroutes.Store.ProjectPath` reads the current snapshot,
reacquires route authority, refuses a changed revision and holds the authorized
snapshot through the trusted read-only projection. The exact saved native walk
is checked by the same configured native bridge before current published road
records are matched. Expired/empty staging does not affect this reader, and no
route calculation occurs. Unsupported graph/profile/catalogue coverage fails as
unavailable. Revoked, archived and historical path selections cannot use it.

The saved-route panel exposes **Your path notes** and **Road metadata along this
path** separately. Each has an independent bounded page, cancellation and signed
continuation target. Notes retain `saved_path` scopes; public records retain exact
`road_interval` occurrences. The two cursors are not interchangeable. Path edits,
pending operations, history and changed references clear both panels; late old
responses cannot restore old records. Reload retains the explicit saved path and
requires fresh inspection. Neither reader is mounted by the default services.

The existing alternatives/save browser journey now checks both projections and
replacement/reload. Native HTTP/domain tests cover independent route authority,
publication withdrawal after persistence, changed snapshot refusal, missing native
capability and actual database/process restart with no staging store. These are
owned tiny-fixture engineering checks; complete original/authenticated/source/
India/operator/device/production acceptance remains open. Explicit map-section inspection has its own contract below.


## Explicit map-section inspection — 23 October 2026

`roads.Store.SectionReader` resolves `road-sections/{id}/{section-revision}`
against the current durable section under current section and road read authority.
It holds both authority locks through catalogue verification and the bounded
published-record projection. Changed/historical revisions, review-required scopes
and unavailable configured catalogues fail closed. A prior geometry read conveys
no inspection capability. Default services do not mount this reader.

`Catalog.MatchSelection` preserves point, positive interval, ordered/repeated and
whole-road semantics independently of continuous calculated paths. A point has
zero radius. Intervals use positive overlap; point containment is canonical
[low, high), including the terminal 1,000,000 endpoint. Both-directions targets
enumerate only actual trusted catalogue directions on each selected physical
segment. Disconnected whole-road selections remain valid selections. Road,
physical segment, carriageway and level identity prevent proximity/crossing leaks.
`road_selection` matches retain target sequence, directed edge and clipped exact
millionths, independently of `road_interval` calculated-path occurrences.

The road selector exposes **Metadata on this road selection** after saving or
loading a matched section. Drafts must be saved before inspection. The panel uses
independent target/revision-bound signed cursors and the existing 20-record /
262,144-byte / 256-match-per-record bounds, exact generic values and inert text.
Editing, clearing, closing, cancellation and denied reads clear results and fence
late replies. Metadata publication in the owned browser fixture is pre-seeded;
it is not a rendered publisher journey or real account acceptance.

Reuse `scripts/implementation/probe_roads.py --native-bridge <retained-results>
--browser` and its `--base /maps-service/` variant for the existing six selector
journeys/five pinned projects, native authority and database/process restart.
The same native catalogue bytes are hash-checked before every run. Full original,
authenticated/source/India/operator/device/production acceptance remains open.

27 October distinct-edge fixture budget:128 connected directed edges and22 published records retain pages20+2,<=262144responsebytes,<=5s,<=32MiB per-request Go allocations within the256MiB native fixture; one-edge/128-edge query counts must match and remain<=8. This adopted fixture budget does not establish production capacity.
