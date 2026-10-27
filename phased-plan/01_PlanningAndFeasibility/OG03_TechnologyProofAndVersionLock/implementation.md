# OG03 — Actual technology implementation progress

## Native local PostGIS default — 24 October 2026 (runtime verified)

The user's two follow-up screenshots showed the diagnostic ARM64 image was unused
while ordinary fixtures still launched the original AMD64 pin. The diagnostic had
not changed a default. The current local default now uses the exact preserved
native ARM64 digest `0795fed364c3e293ece17ed8d4ff05884407f43a14a29068fd5afb98b7f0abdf`.
Compose and direct permission/control/delivery/recovery launches select ARM64.
No existing database volume was converted or recreated; unrelated jobs/resources
and the original AMD64 technology/production compatibility candidates are retained.
The old image keeps its badge in Docker's image inventory even when unused.

Read COMMON-PITFALLS CP-006/007/009/018/023, this owner's plan/checklist/validation,
P00-W05 and OG01's completed observations. The [coverage/reuse/runtime preflight](../../../evidence/P02/postgis-native-rollout/20261024T025122.730487Z/preflight.md)
selects existing infrastructure/domain and rendered journeys without duplicating
application value tests. No new application test was needed: no Go/TypeScript
behavior changed. Exact native image/archive identity is a separate infrastructure
check. Both old architectures' diagnostic results remain historical and do not
prove the earlier timeout cause. A minor read-only null evidence-pointer lookup
was corrected before writes; its note is retained with the rollout evidence.

[The current serial verification](../../../evidence/P02/postgis-native-verification/20261024T025926.694823Z/report.json)
passes immutable image/archive restoration; actual SQL/Martin tile interoperability;
six database cases / 25 migrations; ten permission, ten control, thirteen delivery
and five recovery cases; metadata and saved-route restart; native road and area
fixtures; **four selected existing Chromium editor journeys**; eight lifecycle
cases with its required current CI; and five packaging cases. Original limits,
assertions and fixture ownership remain. The earlier 174 browser results retain
their AMD64 configuration and are not fresh ARM64 executions. Native/Chromium
smoke proof does not repeat the full browser/path/device matrix.

`python3 scripts/dev/native_postgis.py --restore` verifies the complete archive
SHA-256 before loading it and checks the resulting immutable ARM64 image.
[The native guide](../../../docs/development/NATIVE-POSTGIS.md) records archive
restoration, explicit AMD64 compatibility probes and remaining production limits.
The archive reproduces the tested image bits; a package rebuild is not claimed
byte-identical. No published Docker Hub image is assumed for this local artifact.

The first native recorder stopped before canonical writes when a newly copied
P12-W05 manifest changed during its hash read. Two subsequent complete reads of
the original, baseline and new copy all match, with stable size/mtime/ctime.
A provenance xattr is observed on the copy, but the initial stat transition was
not retained, so its cause is unconfirmed. Applying CP-006, the recorder now
references the already retained exact baseline instead of making duplicate copies;
all hash/concurrency guards remain. The failed attempt, exact old recorder and
[guard diagnosis](../../../evidence/P02/postgis-native-rollout/20261024T025122.730487Z/recording-guard-note.txt)
remain retained. No application test is rerun for this recording-only change.

[Canonical recording](../../../evidence/P02/postgis-native-acceptance/20261024T033535.437922Z/receipt.json)
passes with 95 exact predecessor source continuations and 393,771 unique file
hashes. The failed attempt is retained. The final integrity report is linked by
`native_postgis_final_evidence` in execution state; its status must be checked.
This supporting correction admits only the local fixture default. W07, whole-P02,
original device/source/India/operator/production acceptance remain open. Main maps
work stays P10-W03/OG19; no whole-unit lessons or new human resource is due.

## Historical supporting PostGIS architecture diagnosis — 24 October 2026

The user reported Docker's AMD64 warning while current OG19 validation had
retained statement timeouts. The pinned upstream PostGIS image is AMD64 on the
local ARM64 Docker engine; this limitation was recorded in P02 and is still
explicit in the architecture matrix. The pinned Keycloak image is ARM64, so
the database warning does not explain its independent startup failures.
The user also confirmed a separate agent is working: preserve that job and do
not attribute failures to local load without evidence.

Read this owner's plan/checklist/validation, current P02 fixture runner and exact
SQL oracle before the [isolated comparison preflight](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/architecture-preflight.md).
Applicable CP-001/002/005/006/008/009/018/023. Reused successful compiler outputs
from a failed metadata parent only after checking every source and both binary
hashes; its failed native result was not reused as a pass. No new domain test or
duplicate oracle was added. The existing full metadata/restart binary and frozen
P02 SQL fixtures ran on both images with the original 768 MiB/one-CPU database,
256 MiB/one-CPU client and application/native readiness deadlines.

`python3 scripts/technology/probe_postgis_arm64.py --binary-report
evidence/P10/contract-runs/20261024T013536.934802Z/report.json` built an isolated
native candidate from official PostgreSQL 18.6 ARM64 digest
`a8be76d23699a6c366437e9f80ead007975f24c35e01c9ee0533c6930ab57ac1`,
the exact existing PostGIS package `3.6.4+dfsg-2.pgdg13+1`, and unchanged init/update
scripts extracted from the pinned upstream image. Package installation and the
complete package inventory are retained. The candidate image is
`sha256:0795fed364c3e293ece17ed8d4ff05884407f43a14a29068fd5afb98b7f0abdf`.
It is diagnostic, not an admitted/default/production image.

[Both images pass](../../../evidence/P02/postgis-arm64-comparison/20261024T021016.339451Z/report.json)
all 15 current metadata inventories, actual database/process restart recovery,
and the original exact-topology/JSON/MVT-source SQL oracles. The serialized
metadata commands measured 1.037 seconds native and 1.954 seconds emulated, but
one ordered pair is not a general speed ratio or proof that emulation caused the
earlier timeout. Neither image reproduced it in this comparison. Label-checked
containers, networks and fixture volumes were removed; base/candidate images and
evidence are retained. Existing default pins, data, releases and canonical proof
bytes remain unchanged. OG19 remains the active implementation unit.

This adds supporting architecture evidence only. Original P02-W01/W07 and full
compatibility/performance/production gates are not promoted or closed.

**State:** in progress. P02-W01 compatibility and P02-W06 exact topology/geodesy/measurement are locally verified; no final stack lock
or product release is accepted. These are concrete supporting experiments for
the technology decision, with source and browser gates kept separate.

The [current evidence index](../../../evidence/P02/PROGRESS.json) points to the
immutable review run. Its integrity check passed: all selected run inputs and
raw artifacts match their recorded hashes, supporting commands succeeded and
the disposable Docker containers/networks were removed. That result is not
full phase acceptance.

## Implemented and observed

| Component | Concrete result | Limit |
|---|---|---|
| Local environment | User-started Docker Desktop 4.87.0 / Engine 29.7.2 verified on `desktop-linux` | Host RAM unknown; Docker VM memory is not host/production capacity |
| Go 1.27.2 | Official archive size/SHA-256 checked; project-local SDK; macOS arm64, Linux arm64 and Linux amd64 binaries built and executed | Linux amd64 uses emulation; smoke program is not an API service |
| PostGIS candidate | Actual PostgreSQL 18.6 / PostGIS 3.6.4 starts; full GEOS/PROJ/GDAL build reported | Selected upstream image has amd64 only; local execution is emulated |
| SQL/HTTP tiles | Actual PostGIS/Martin interoperability; eight exact-relation fixtures, all-match boundary points, holes, multipart coverage, arbitrary JSONB and denied reader writes | Synthetic small data; no national topology/performance/admission conclusion |
| Tile decoding | Actual HTTP MVT decoded with maintained vector-tile/PBF packages; expected feature counts/types/properties/Unicode present | Browser cartography and native text/glyph rendering remain open |
| Fixture conversion | Hand-authored 17-node/6-way XML converted by pinned pyosmium; complete references; XML/PBF semantic equality verified | Synthetic roads, not an actual India dataset |
| Planetiler 0.10.2 | Real custom profile creates tiny zoom-14 MBTiles with roads, water, buildings and Unicode label attributes | Broad cartographic schema/style, PMTiles, glyphs, sprites and countries not proved |
| Valhalla 3.9.1 | Graph built; real `/route`, `/trace_attributes`, `/sources_to_targets` and `/status` respond | Endpoint availability does not establish ordered binding, ambiguity safeguards or routing controls |
| Martin 1.16.1 | Real archive served and independently decoded on arm64 and amd64 image variants | amd64 is emulated; no production hardware/capacity result |
| Editor pair | MapLibre 6.15.0, Terra Draw 1.38.0, adapter 1.5.0 compile together with TypeScript 7.0.2 | Compilation alone does not establish usable geometry editing |
| Composition prototype | Explicit part/ring identity around existing editor; six tests pass against actual library store/validator | Structural add/remove operations, server topology validation and durable revisions remain open |
| Browser proof page | Actual desktop pointer/keyboard, hole/multipart reload, native vertex operations, undo/style recovery and narrow layout; 44/44 supporting assertions | New-ring drawing, durable part IDs, physical touch, basemap/network audit and full acceptance remain open |

The exact image index/per-platform digests and official SDK/npm metadata
snapshots are in `config/technology/P02-candidates.json` and the linked
discovery evidence. This candidate manifest is explicitly **not** the final
P02-W07 lock. Cache, geocoder, identity and remaining application dependencies
also need their actual selection/compatibility decisions before closeout.

## Important candidate findings

**Native editor geometry is insufficient.** The registered actual PolygonMode
accepts the simple-polygon positive control and rejects an interior ring with
`Feature has holes`. The native store rejects MultiPolygon input. See
[the capability result](../../../evidence/P02/editor-geometry-capability.json).
Neither requested feature was removed. `ring-composition.ts` passes individual
rings to that existing library while retaining canonical part/role identity
outside mutable editor properties. Its six tests cover real store loading,
reordered/tampered properties, isolated edits, Polygon/MultiPolygon preservation,
unknown/missing/duplicate rings and malformed coordinates. Actual desktop browser
proof now supports existing-ring editing; the remaining drawing, identity and
touch gaps keep the final editor decision open.

**A high native match score is not exact road identity.** On coincident,
disconnected roads, the calculated route uses `Disconnected Flyover`, while
trace attributes bind way `101` with confidence `1.0`. This illustrates input
ambiguity; it does not justify transferring metadata to either road. The review
run's `matching-observation.json` preserves the actual observation. Ordered,
release-bound edges, directed fractions, confidence/ambiguity handling and
independent road-section identity remain open under W04/W05.

## Actual failed attempts and fixes retained

- Initial database readiness used the temporary Unix-socket server before
  `POSTGRES_DB` existed. The runner now probes the final TCP listener.
- An empty boundary intersection can retain a line dimension. The initial SQL
  classifier failed its independently authored gap answers. Explicit emptiness
  checks now prevent gap-to-neighbour conversion; eight cases passed afterward.
- PostgreSQL `json_agg` output spanned physical lines. The collector now reads
  exactly one explicitly framed compact JSONB result and has adverse framing
  tests.
- The internal Docker network intentionally exposes no host ports. The HTTP
  probe now runs on that isolated network rather than assuming a published port.
- Preview compilation caught incorrect nullable vendor types and an assumed
  return value; those calls were corrected against the actual declarations.
  MapLibre 6 publishes ESM/shared/worker files, so the build uses its actual
  local files instead of assuming an older UMD filename.
- The native multipart diagnostic is raised by the store before PolygonMode.
  The actual diagnostic was recorded and the probe corrected; the product
  capability remains an explicit failure of the direct-import approach.

Failed `postgis-martin/` and `editor-preview-builds/` runs and the validator
diagnostic snapshot remain in evidence. This is an implementation record, not
a prematurely created `mistakes_and_improvements.md`. That file must wait for
whole-unit implementation and required acceptance.

## Commands and current evidence

See [reproducible experiment commands](../../../experiments/P02/README.md).
Primary verified engine runs:

- [PostGIS/Martin](../../../evidence/P02/postgis-martin/20261019T054921.180037Z/report.json).
- [Native arm64 graph/archive](../../../evidence/P02/fixture-probes/20261019T055850.271657Z/report.json).
- [Emulated amd64 graph/archive](../../../evidence/P02/fixture-probes/20261019T055850.271656Z/report.json).
- [Go compiler/runtime cells](../../../evidence/P02/go-smoke/20261019T055023.616133Z/report.json).
- [Editor build](../../../evidence/P02/editor-preview-builds/20261019T065720.434010Z/report.json).
- [Current review](../../../evidence/P02/reviews/20261019T070335.708752Z/report.json): five Python tooling tests, 13 editor logic tests, actual native capability probe, both TypeScript checks, three actual tile decodes, doctor and cleanup observations.

The local geometry preview is served at `http://127.0.0.1:8765/` from ignored
generated files. It contains no account/backend, real basemap or durable edits.
The server is an engineering preview, not a first-party Go product service.

## Remaining work and human input

Continue the exact dependency graph. The prepared W02/W03/W04/W06 fixture
portions are supporting readiness experiments; their full acceptance remains
unopened until W01 prerequisites/decisions pass. Complete actual editor/browser
scenarios, typed controls (including advertised segment cost), graph identity,
interval metadata, geodesic/performance cases, other dependencies and final
ADRs. Unsupported essential capabilities keep the affected decision open.

Docker and browser access are resolved. The explicit browser request worked
after restarting the stopped preview server. [Human/environment notes](HumanResponsibility/human-responsibility.md)
record the cross-device requirement without asking for a platform choice again. Real-device input cells remain pending.
Actual source originals/terms/intended-use inputs remain with OG02. No paid
provisioning, national build, production publication or supplemental activation
occurred.

## Actual browser interaction follow-up

[Validation detail](validation.md#actual-editor-browser-run) records the exact
scope, 44 saved-observation assertions, input/build/artifact hashes and retained
failed/passing runs. Raw evidence is
`evidence/P02/editor-browser/20261019T070037508Z/`; the current final build is
`evidence/P02/editor-preview-builds/20261019T065720.434010Z/report.json`.
The new style-preservation regression raises library-level tests to seven.

Three actual defects were corrected: missing configured undo history, lost
editor sources during style replacement (with an unhandled `setData` error),
and a 30-pixel-wide map beside the sidebar at a 390-pixel viewport. Final
interaction proof uses the corrected build and has zero new captured console
warnings/errors. Native selector keyboard harness mis-targets are retained and
distinguished from the final verified native keyboard path. Full P02
acceptance and the whole-unit lessons file still wait for all required work.

## Cross-device input follow-up

The user requires Android, iPhone/iPad and desktop browser usability. Labelled
insert/remove buttons now provide the alternative to right-click and precise
map gestures. Actual keyboard-only insertion/removal, undo, minimum triangle
rejection and narrow-layout use pass. Six added pure/vendor vertex tests raise
editor logic tests to 13; the new browser verifier has 44 passing assertions.

The midpoint precision failure and REPL collection failure are preserved in the
validation record. The final 37-step sequence was repeated with every observed
step written to disk immediately. No physical touch or cross-browser pass was
claimed. Full W01/W03 dependencies, new-ring drawing and durable component
identity remain open; source gates and the separate supplement are unchanged.

## Initial dependency compatibility accepted

P02-W01/P02-T001 now have canonical passed manifests from `python3 scripts/implementation/verify_dependency_matrix.py`: native arm64 graph/archive/Martin, explicitly emulated amd64 graph/archive plus all-amd64 PostGIS/Martin SQL, independent tile decoding, pinned editor declaration compatibility and three Go runtime cells. Source reports and current input/artifact hashes are verified. Native arm64 PostGIS remains unsupported in this image; native production amd64, capacity and complete engine/editor capabilities remain open. [Matrix](../../../evidence/P02/scenarios/P02-T001/dependency-matrix.json). This unlocks the independent P03 engineering foundation by exact graph dependency; P02 as a whole is not complete.

## Exact-topology and metric candidate accepted (W06)

The pinned PostGIS candidate passed 19 independently authored cases in both directions: exact/reversed/partial/microscopic shared edges; point-only corner; microscopic and large gaps; overlap; contains/within; duplicate shapes with extra vertices; hole interior/edge; multipart contact/gap; invalid, empty and wrong geometry kind. No snapping, simplification, repair or pre-rounding is used. Only EDGE_NEIGHBOUR is the default relation. Stored input EWKB hashes are unchanged.

```mermaid
flowchart TD
    A[Canonical polygons in EPSG 4326] --> V{Valid nonempty polygons?}
    V -->|No| REJECT[Reject geometry without silent repair]
    V -->|Yes| E{Identical or containment?}
    E -->|Yes| REL[Return exact identity or containment relation]
    E -->|No| O{Interiors intersect?}
    O -->|Yes| DEFECT[Report overlap defect]
    O -->|No| L{Positive shared line length?}
    L -->|Yes| EDGE[Default edge neighbour]
    L -->|No| P{Point contact?}
    P -->|Yes| POINT[Point contact only]
    P -->|No| D{Within 3 geodesic metres?}
    D -->|Yes| GAP[Proximity diagnostic only]
    D -->|No| DISJOINT[Disjoint]
```

GeographicLib 2.1 supplies independent WGS84 Direct/Inverse oracle points at 10° and 30° latitude for 2.999 m, 3.001 m and 1,000 m. PostGIS geography distance/length agrees within 0.000002 m and the near-3 m classifications match. This is a separate executable oracle comparison, not independent source-data accuracy.

The 902-row / 4,896-vertex sample retains exact GiST candidate/result counts (25/25), resource/image/platform details, query plans/buffers and all timings. The first post-restart execution and 20 warm executions stay separate. Host/VM caches remain uncontrolled, the target is amd64 emulated on arm64, and these tiny measurements do not predict national performance. Actual database directory: 112,939,500 bytes; memory cap 768 MiB.

[Accepted proof](../../../evidence/P02/P02-W06/manifest.json), [actual results](../../../evidence/P02/postal-topology/20261019T105817.972658Z/report.json), [retained tmpfs failure](../../../evidence/P02/postal-topology/20261019T105709.239996Z/report.json). The independent oracle lock lives in `experiments/P02/topology/requirements-oracle.lock`; run `.tools/topology-oracle/bin/python scripts/implementation/probe_postal_topology.py`. The SQL is a technology candidate; product ingestion/relations/endpoints remain their owning later work. No lessons file is created while OG03 is unfinished.

## Routing adapter accepted (W04)

A Go candidate now calls the pinned engine's actual `/route`, `/sources_to_targets`, `/trace_attributes` and `/locate` endpoints. Real car/bicycle/pedestrian distances agree with a separate GeographicLib oracle within the declared 3 m engine-serialization budget. Route and matrix outputs convert kilometres to metres; unreachable matrix cells remain unavailable rather than zero.

The native JSON serializer truncates fractional edge endpoints to three decimals. Exact pinned upstream protobuf schemas and generated Go types now preserve native float32 fractions and uint64 identifiers; IDs cross JSON as strings. The real forward/reverse/three-leg repeated fixture preserves edge order, direction, partial first/last edges, graph hash and repeated occurrences. A synthetic protobuf test separately proves identifiers above JavaScript safe range; actual fixture IDs are small.

An equidistant parallel/flyover trace gets native confidence 1.0 but can select different roads under edge_walk and map_snap. Locate candidates from distinct ways within a declared 2 m best-candidate margin mark it ambiguous. Opposite directions of one way alone do not trigger this rule. A high score never supplies review/authorisation. No silent edge_walk fallback is implemented.

[Current native run](../../../evidence/P02/routing-adapter/20261019T112739.643893Z/report.json), [canonical acceptance](../../../evidence/P02/P02-W04/manifest.json). P02-T008/T009/T010 pass in engineering scope. This is an isolated Go technology candidate, not an activated product graph/API. W05 metadata interval/subject proofs are now eligible.

The first cancellation test fixture left its HTTP request body unread and hung server cleanup. Its exact child was identified and stopped; the corrected fixture drains the body, bounds its wait, and every current test command has a 30 s timeout. Initial wrong SDK path and generated-field name compilation failures preceded the passing runs. These observations remain progress records; OG03 has not completed, so no lessons file is created.

## Generic metadata and binding candidate accepted (W05)

A Go immutable local prototype stores arbitrary typed JSON, null, nested arrays and Unicode without contractor-specific fields or templates. It validates exact numeric tokens before conversion, duplicate keys/Unicode, record/field/depth/string/array budgets and safe record identities. Concurrent identical writes publish one synced complete record without overwrite; conflicts preserve previous bytes. Application DB, grants, publication and revision mutation are later work.

Real engine-produced crossing/reverse/missing paths bind only the reviewed graph/edge/direction and positive fractional overlap. A middle-half record stays [0.25, 0.75]; reverse/missed intervals get none. A native confidence-1 ambiguous match and a graph mismatch cannot establish binding. Different actual paths with identical endpoints get different path revisions and never inherit a saved-route-only note. Descriptive costing/exclude_polygons/role fields survive storage while actual outgoing engine payloads and baseline route remain unchanged.

[Actual native run](../../../evidence/P02/metadata-binding/20261019T113641.001223Z/report.json), [canonical proof](../../../evidence/P02/P02-W05/manifest.json). T011/T012/T013/T021 pass in this stated engineering scope. The first numeric negative fixture accidentally represented the largest safe integer; it failed, remains retained, and was corrected to a truly unsafe exponent-form integer before the passing run. Typed native routing controls remain the next separate W08 work; metadata is never automatically executed.


## Typed native routing controls accepted after stronger legality regression (W08)

`python3 scripts/implementation/probe_routing_controls.py` passed 50 native
assertions in [the corrected run](../../../evidence/P02/routing-controls/20261019T115712.712581Z/report.json).
`accept_candidate_proof.py P02-W08` verified every current input and raw artifact
hash before accepting [the canonical proof](../../../evidence/P02/P02-W08/manifest.json).
The runner checks input hashes both before and after execution; Go race tests,
vet, formatting, actual native protobuf requests/responses and owned cleanup pass.
Vehicle heights, polygon exclusions and directed fractional edge-cost factors
change actual known corridor selection before pathfinding. Reverse edges and
positions outside the selected fraction retain the baseline. Current approval,
authority, time, graph, revision and withdrawal checks reject stale compiled
requests; a withdrawal acknowledgement waits for bounded in-flight execution.

The first 39-check run at `20261019T114635.758155Z` used a weak high-latitude
assertion: a mixed path included both a legal high road and an illegal low road.
Manual geometry inspection found this after initial acceptance. That canonical
proof was immediately moved to history and W08 reopened. It does not count.
The regression now identifies any positive-length segment on the forbidden low
corridor and proves that the earlier mixed path fails the stronger oracle.
The exact native internal cause is not claimed. Preferred edges now require
current graph/profile-bound native restriction facts. A conflicting 3 m truck
plus a preference for the 2.5 m road rejects before HTTP; a preference for the
legal high road plus the same truck succeeds and excludes the low road.
Unknown/unsupported restrictions or capabilities fail explicitly; required
controls are never silently discarded. A compile-order error in the first
corrective run is retained at `20261019T115526.418174Z`.

```mermaid
flowchart TD
    INPUT[Explicit typed control revisions] --> CURRENT{Current graph, approval, time and authority?}
    CURRENT -->|No| DENY[Reject stale or unauthorised request]
    CURRENT -->|Yes| CAP{Native capability and preferred-edge restriction facts known?}
    CAP -->|No| UNSUPPORTED[Return explicit unsupported control]
    CAP -->|Yes| LEGAL{Preference compatible with vehicle and access rules?}
    LEGAL -->|No| CONFLICT[Reject conflicting controls before routing]
    LEGAL -->|Yes| COMPILE[Compile immutable native protobuf options]
    COMPILE --> RECHECK[Recheck current state while acquiring execution lock]
    RECHECK --> ENGINE[Execute native pathfinding with bounded request]
    ENGINE --> RESULT[Return actual selected route]
```

These are tiny self-authored native arm64 experiments. Full application ACLs,
publication, broad restriction semantics, actual India coverage, national
capacity and production acceptance remain their separate owning work.


## Durable editor document and ring lifecycle candidate (W03 supporting work)

The new `experiments/P02/editor-next/` candidate keeps feature/part/exterior/hole
identities in a serialized revision envelope. Saving/reloading retains those
IDs and exact coordinates; mutable vendor properties and output order cannot
change ring roles. Adding a hole targets one explicit part. Adding/removing an
exterior is an explicit whole-part operation. Removing the last part rejects.
One-part MultiPolygon preserves its kind. Undo/redo covers structural and vertex
changes, retains restored IDs, advances revisions monotonically and keeps the
latest 100 accepted edits. Rejected/no-op/stale work leaves geometry and history
unchanged. Descriptive Unicode/null/nested metadata remains intact.

[The current 17 document tests](../../../evidence/P02/editor-document/20261019T122412.977585Z/report.json)
plus the existing 13 composition/style/vertex tests pass: **30 tests total**.
Two new tests run actual registered Terra Draw polygon-mode clicks/Enter/Escape
against its real store, then bind completed rings as a targeted hole/new part.
These are mode-level tests with a test projection, not browser or touch input.
Boundary checks exercise inclusive 500 ring vertices, 16 parts, 64 rings,
2,000 total preview vertices, history exhaustion and unsafe revision rejection.

The preview rejects crossing/repeated/collapsed rings, holes outside/touching an
exterior, overlapping/nested holes and intersecting components before committing.
This is a conservative planar guard for small fixtures. Unresolved dateline/polar
cases and component contacts reject explicitly. It is not authoritative server
PostGIS/geodesic validation or a replacement for later application budgets.

```mermaid
flowchart TD
    BASE[Canonical revision with stable component IDs] --> EDIT[Vertex edit or explicit new hole or part]
    EDIT --> CHECK{Current revision and supported valid geometry?}
    CHECK -->|No| KEEP[Keep exact canonical revision and history]
    CHECK -->|Yes| COMMIT[Commit one document history entry]
    COMMIT --> NATIVE[Load individual rings into pinned Terra Draw]
    COMMIT --> SAVE[Serialize geometry plus part and ring identities]
    SAVE --> LOAD[Restore same IDs and coordinates in new session]
    COMMIT --> HISTORY[Undo or redo geometry and component IDs together]
    NATIVE --> STYLE[Style replacement retains owned sources and unfinished ring]
```

The separate preview is at `http://127.0.0.1:8785/`.
[Build proof](../../../evidence/P02/editor-document-builds/20261019T122415.762436Z/report.json)
and [all 13 static HTTP assets](../../../evidence/P02/preview-http/20261019T122457.608633Z/report.json)
pass. The historical browser-tested page on 8765 is unchanged. New buttons,
native drawing callbacks, pointer/keyboard lifecycle, style changes during an
unfinished ring, error recovery and mobile interaction still need a real current
browser run. W03/T004–T007 remain open. No whole-unit lessons file is created.

## Matching cartography and local fonts prepared (W02 supporting work)

The exact hash of the previous native Planetiler archive matches its recorded
build and current profile/source/converter inputs. Actual Martin HTTP tiles
again decode as four roads, a lake, a building and a Kannada/Hindi locality label
with the expected IDs, types, names and selected coordinates. A matching style
validates against the pinned client's installed style-spec validator; every
source-layer exists in the actual archive TileJSON.

Three unmodified Noto fonts and the full upstream copyright/OFL notice are
preserved at one immutable upstream commit with URL/byte/hash records in
`experiments/P02/cartographic/fonts/font-lock.json`.
[Bootstrap evidence](../../../evidence/P02/font-bootstrap/20261019T122020.663509Z/report.json).
The style declares local font-face URLs for complex scripts plus native Martin
glyph fallback. Actual composite glyph responses decode with bitmap metrics and
contain all 42 distinct characters required by the fixture. Missing font/source
requests return 404. These checks do not prove visual grapheme shaping.

[Current archive/style/font HTTP proof](../../../evidence/P02/cartographic-preview/20261019T122436.003801Z/report.json)
and [all 12 static HTTP assets](../../../evidence/P02/preview-http/20261019T122503.708924Z/report.json)
pass. Preview: `http://127.0.0.1:8787/`; native tile/font service binds only
`127.0.0.1:8786`. Its uniquely labelled container/network are deliberately
retained for the browser run. The first two internal-bridge attempts could not
be reached through Docker Desktop's published host port, although Martin's
logs showed startup. Both failed runs and owned cleanup are preserved. A
separate fixture ingress bridge now provides host access; egress isolation is
not inferred from this fixture. CSP and request-origin declarations still need
actual rendered browser/network verification with vendor requests denied.

```mermaid
flowchart LR
    OSM[Self-authored tiny OSM fixture] --> BUILD[Pinned Planetiler profile and archive]
    BUILD --> HASH[Verify immutable archive and build inputs]
    HASH --> MARTIN[Pinned Martin tile and font service]
    FONTS[Pinned Noto fonts plus copyright and licence] --> MARTIN
    FONTS --> LOCAL[Local font-face files]
    MARTIN --> DECODE[Decode actual tile and glyph bytes]
    DECODE --> STYLE[Validate matching style and layer schema]
    STYLE --> BROWSER[Pending browser render and asset-network audit]
    LOCAL --> BROWSER
```

W02/T002/T003 remain open until roads/labels render and the actual runtime asset
network is inspected. Current browser tool access again reports disabled despite
the user's earlier authorization; the exact human action and both new URLs are
in `HumanResponsibility/`. No new raw map upload, paid provision or national build
is required to complete these local browser checks.


## Reusable browser E2E and actual Bengaluru preview

The user explicitly requested automated E2E and no repeated manual work.
`python3 scripts/e2e/run.py` now owns capped native tile/font fixtures,
random loopback static ports, fresh browser contexts and project-local caches.
The locked Playwright distribution covers Chromium, Firefox and WebKit desktop,
plus Android Chromium/iPhone WebKit emulation. Automatic retries are off; the
first failure stops the matrix. Selective runs are labelled and retained apart
from the full inventory. See [E2E instructions](../../../tests/e2e/README.md).

The shared [automation policy](../../../docs/testing/AUTOMATION.md) is linked in
all 35 main `plan.md` files and all 15 supplemental `plan.md` files, and in both
READMEs/root AGENTS. Existing progress, dependencies, scenario assertions and
separate-plan scope are retained. No optional supplemental work is activated.

Native IAB access subsequently worked after the historical disabled-setting
failures. A few DOM/index actions timed out; native coordinate controls executed.
The user then requested reusable automation. No settings override, full CDP,
browser-data reset or app restart was performed. No repeat human toggle request
remains. Current access record:
`evidence/P02/browser-access/20261019T132105.179198Z/report.json`.

The new actual-source map preview is on `http://127.0.0.1:8788/`, native service
8789. It reuses the already-built tiny Bengaluru archive with SHA-256
`3543f0c8de7411ff634d5fd7651be8f70e84217ab59d2a97c061a6af1364b9c6`.
No new source acquisition or national build occurred. The existing India PMTiles
archive is a different layer: `Datagov_Pincode_Boundaries`, zooms 0–10, SHA-256
`704f733e46e010ef040e36593c9882dff07418c83205a1b566b3bd01b69248f7`.
It can support the postal overlay; it is not a full street basemap. Actual raw
OSM extracts remain available for the later measured/admitted basemap pipeline.
Planetiler already builds the experimental vector archives, Martin serves them,
and MapLibre renders matching local styles/fonts. No custom tile engine is needed.

### Retained failed and selective attempts

- `evidence/P02/e2e/20261019T130305.300332Z/`: static readiness-file race; fixed
  atomic temporary-file/rename before readiness is observed. No product pass.
- `20261019T130438.487131Z/`: host command sandbox blocked Chromium native IPC;
  zero product assertions ran. Approved host execution keeps Chromium's sandbox
  enabled. No security-disable browser flag is used.
- `20261019T130555.552931Z/`: default headless WebGL stalled; interrupted only
  the recorded owned CLI. Explicit software ANGLE/SwiftShader resolves this
  environment issue. It does not certify GPU or production performance.
- `20261019T130941.133312Z/`: one focused polygon/reload case passed.
- `20261019T131139.951353Z/`: ten editor cases passed, then a test locator
  matched both the map attribution summary and the intended details summary.
  The locator is now scoped to the rendered `aside` control; next case unrun.
- `20261019T131434.282715Z/`: targeted hole/canvas and fixture cartography passed;
  actual Bengaluru failed because CSP blocked its inline import map. Local ESM
  imports now need no inline mapping. Failed console/network/trace retained.
- `20261019T131857.839660Z/`: selective actual Bengaluru rendering passed.
- `20261019T131925.044647Z/`: first full matrix stopped with **39 passed, one
  failed and 20 not run**. A late native touch cleanup event masked a successful
  part commit. Status now changes only for actual uncommitted geometry changes.
- `20261019T132428.690422Z/` and `20261019T132600.979389Z/`: focused checks then
  exposed a test drawing inside native first/previous-vertex closing targets.
  Reordering taps was insufficient and that failure is preserved. Tests now
  zoom through the normal visible control, use a declared gap fixture and still
  require all four vertices, exact untouched parts/IDs and serialized reloads.
  Native target distances and coordinate expectations have not been weakened.
- `20261019T132818.202182Z/`: the three affected Android-emulation cases pass.
  This is a selective rerun, not a fresh whole-matrix result.

The read-only `#canonical`, independent Mercator point/scale calculations and
canvas pixel assertions check geometry without injecting app state. The hole
case verifies a blue interior becomes excluded, undo restores fill and redo
excludes again. Metadata, untouched parts and component identities remain exact.
Keyboard, invalid input, cancellation, structural operations, style recovery,
responsive layout and 44-pixel control alternatives are separate assertions.
Only the desktop-pointer test is intentionally inapplicable to emulated mobile
cells. Physical Android/iOS evidence and production persistence/RBAC remain open.

A limited visual inspection of the retained map screenshots confirms named
Bengaluru streets/buildings/water and visible Latin/Kannada/Devanagari samples.
[Extraction and review](../../../evidence/P02/visual-previews/20261019T131925.044647Z-extracted/review.json)
records screenshot/input hashes and the intentionally overlapping synthetic
road labels. This is not every-script linguistic/typographic certification or
full India coverage. The final current full-matrix result is recorded below
when the required regression completes.


### Final current evidence and acceptance

The 20261019T132954.478840Z attempt stopped after one pass and one failure
before a summary click completed; no app/network error was logged and the
software-rendered headless-shell frame stalled. Bundled full Chromium new
headless mode passed two focused checks at 20261019T133154.713406Z. Its matrix
at 20261019T133256.075244Z then recorded **49 passed, one failed, one explicitly
inapplicable pointer cell and nine not run**. iPhone's hole fixture still fell
inside the native close target. It now uses a visible zoom step and four
independent vertices. The 20261019T134143.839434Z selective attempt subsequently
caught a canvas positive-control point under the phone's navigation overlay;
it now samples an unobstructed point inside the same component. Shape and
excluded-interior expectations remain strict.

- `20261019T134309.069701Z`: nine failed/unrun iPhone cases passed.
- `20261019T134459.090257Z`: the changed hole case passed in all five projects.
- `20261019T134621.446870Z`: actual iPhone-emulated Bengaluru rendering passed;
  desktop-only mouse drag was explicitly skipped, rather than inferred unrun.

`python3 scripts/e2e/reconcile.py` verifies reuse boundaries: every original
application, runtime, runner and browser input matches; only the `newHole`
constant and that single test body changed. Every other test body is byte
identical. The historical test sources were recovered from the known edits and
independently matched the original run's SHA-256 exactly; no source blobs were
found in the trace, and that failed extraction attempt remains recorded.
Current hole cases all use fresh five-project results. The reconciler rejects
other shared-helper/test/application changes, missing cells and changed raw
artifacts. No automatic retry or failure was erased.

The reconciler initially had a syntax error before any acceptance; its failed
source is preserved under `evidence/P02/e2e-authoring/20261019T134835.600150Z/`.
After parsing was corrected, the actual reconciliation passed:
`evidence/P02/e2e/20261019T134836.064497Z-combined/report.json`.
It contains **58 validated passing cells and two explicit inapplicable cells**.
This is combined original/selective evidence, **not a fresh full-suite pass**.
Original full attempts retain their failed/partial outcomes and run statistics.

The acceptance command was:

```sh
python3 scripts/implementation/accept_browser_proof.py evidence/P02/e2e/20261019T134836.064497Z-combined/report.json
```

P02-W02 and P02-T002–T006 are now locally verified, with current canonical
manifests and raw artifact/input hashes. W03/T007 still needs the original
physical-touch precondition; W07 waits on W03. Phase 1 is now **12 of 18 work
packages locally verified** (OG01 5/5, OG02 1/5, OG03 6/8). This is not an effort
percentage, complete Phase 1 or production readiness. No whole-unit lessons
file is created. Source admission and later application persistence/RBAC remain
separate. [Available map data and pipeline](../../../docs/data/AVAILABLE-MAPS.md)
clarifies the existing postal archive, raw OSM and the actual Bengaluru preview.

## Bengaluru preview note layout — 25 October 2026

The existing local-preview record is retained byte-for-byte at
[verification notes](../../../experiments/P02/bengaluru-city/verification-notes.md).
It moved out of this unit root to preserve the standard plan/checklist/validation/
implementation layout. [Relocation receipt](../../../evidence/P04/osm-stage-development/plan-layout/20261025T134039.390330Z/relocation.json)
retains the old source locator, original completion receipt and exact SHA-256.
Historical runtime/source acceptance and original scenario states are unchanged.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 14 to 11. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Physical touch evidence for P02-T007/P02-W03 and the dependent final ADR/version lock P02-W07/P02-T022 remain open. Desktop/emulated geometry and pinned-engine experiments are already verified.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.

## 27 October 2026 — P02-T007 effective browser input acceptance

Read the exact owner/dependency/OG01 lessons and current scope override: emulated touch plus keyboard alternatives are active acceptance; physical hardware is separate. Reuse the three existing editor-input journeys across five pinned profiles (15 expected), including actual .tap on mobile profiles and keyboard-only coordinate/history edits with independent geometry assertions. No new test or application code. Expected 1–3 minutes. Existing runner now emits explicit success status and removes successful owned ready-file scratch after child teardown, retaining failures and intentional preview assets. CP-001/002/006/009/018/033 apply. Preflight/commands: `evidence/acceptance/session/20261027T053759.450866Z/editor-input-preflight.json`. Full W03/W07 and whole-unit acceptance are reviewed separately.


## 27 October next100 final-lock negative guard

CP-002/005/006/007: P02-T022 exercises actual evidence_errors and validate_execution against isolated failed/incomplete lock attempts using the exact W07 predecessor list, including W08. The real pinned native HMM control failure is retained as historical bytes; a deliberately missing command and unaccepted W08 both refuse final acceptance. Proof evidence/acceptance/session/20261027T093122.960964Z/adr-lock-negative/report.json. Full ADR/version lock remains planned; supported operations and explicitly unavailable active-control matching remain separate. No premature unit lessons file.
