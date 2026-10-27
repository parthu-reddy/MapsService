# 02 — Architecture, domain model and contracts

**Adopted reuse decision — 27 October 2026:** [Java IdentityService and ApiGateway reuse](15-JAVA-IDENTITY-GATEWAY-REUSE.md) supersedes the earlier separate-provider/gateway assumptions. Combined runtime integration remains pending.

All structures in this document are proposed implementation contracts. They are not claims that code, schemas or endpoints currently exist.

## System boundaries

```mermaid
flowchart TB
    Browser[MapLibre web client] --> Ingress[Existing Java ApiGateway / TLS and request limits]
    Ingress --> Edge[Go Maps orchestration / browser adapter]
    Ingress --> PublicTiles[Public tile delivery / Martin]
    Edge --> Identity[Existing Java IdentityService]
    Edge --> Spatial[Spatial API: coverage, postal, areas]
    Edge --> Routing[Routing API: calculation, saved paths, road metadata]
    Edge --> Search[Location search adapter]
    Spatial --> DomainDB[(PostgreSQL / PostGIS)]
    Routing --> DomainDB
    Routing --> Valhalla[Valhalla graph pool]
    Search --> Nominatim[Local Nominatim]
    Spatial --> Cache[(Disposable cache)]
    Routing --> Cache
    PublicTiles --> PublicDB[(Public read-only spatial views)]
    PublicTiles --> Archives[(Immutable public tile archives)]
    Builds[Isolated acquisition / ETL / graph / tile jobs] --> DomainDB
    Builds --> Archives
    Builds --> Graphs[(Versioned routing graph artefacts)]
    Graphs --> Valhalla
```

Private overlay requests enter the authenticated spatial API. That service validates access and executes an authorised MVT query under its own database role. They do not share the public Martin source catalogue or a publicly cacheable archive. A later dedicated private tile process is possible only with an equivalent authorisation contract.

## Proposed technology decisions

| Layer | Baseline | Why / condition |
|---|---|---|
| Browser | TypeScript, React, Vite, MapLibre GL JS | Typed interactive map and independent style/data control |
| Geometry editor | Terra Draw adapter behind `GeometryEditor` | Test polygon parts, holes, select/edit, undo, touch and current MapLibre compatibility; choose a different adapter only on evidence |
| Maps domain APIs | Go with standard HTTP tooling and focused interfaces | Reuse Java platform services over HTTP; keep map domain ownership in Go |
| Public tiles | Martin; immutable PMTiles/MBTiles plus selected SQL sources | Retains named-brief design and makes dynamic/public boundaries explicit |
| Basemap build | Planetiler profile, compatible layer schema and styles | Produces real cartographic tiles from owned OSM input; licensing/profile compatibility tested |
| Spatial/application state | PostgreSQL/PostGIS, supported pinned pair | Exact topology, transactional state, GiST and JSONB |
| Routing | Valhalla HTTP adapter | Broad profile/analysis capabilities; exact road-binding behaviour validated early |
| Identity | Existing Java IdentityService | Reuse accounts, OTP, issuance, sessions and revocation; adapt the verified contract for Maps |
| External gateway | Existing Java ApiGateway | Reuse routing and gateway authentication; preserve Maps public transport and private resource checks |
| Cache | Pinned Redis-compatible implementation, provisionally Valkey | Disposable acceleration; choose actual product/version after licence and client tests |
| Location search | Local Nominatim plus first-party PIN/private-content and POI search | Basic place/address/forward/reverse search is recommended core; advanced autocomplete needs a suitable tested index |
| Development | Docker Compose and tiny versioned fixtures | Reproducible local work without India-scale hardware |
| Production | Containers on appropriately sized India-hosted infrastructure | Provider and orchestrator decided from measured load and operator constraints |
| Telemetry | OpenTelemetry-compatible traces/metrics and structured logs | Trace across BFF/domain/engine without collecting raw personal coordinates by default |

Version selection records upstream release, support status, source licence, image digest, architecture support, CVE review date and required capability tests. Lock frontend dependencies and toolchains. Reject floating production `latest` tags. Local arm64 and production amd64 builds may differ; record and test both if both are used.

## Proposed repository layout

```text
AGENTS.md                         # create when implementation starts; concise navigation
PROGRESS.md                       # current state, decisions, evidence and next safe action
tasks.json                        # implementation tracker, stable IDs and schema
Makefile
compose.yaml
.env.example                      # variable names and development defaults, no secrets
docs/architecture/                # ADRs and domain/security/geographic contracts
docs/runbooks/
contracts/openapi.yaml
contracts/events/                # outbox payload schemas
services/edge-api/
services/spatial-api/
services/routing-api/
web-client/
internal/                        # small shared primitives, not shared domain ownership
db/migrations/
infra/{postgres,martin,valhalla,ingress,observability}/
# Java identity/gateway codebases are external dependencies, not duplicate services here.
infra/deploy/                    # provider-neutral first; selected provider later
pipelines/{acquire,postal,basemap,routing,terrain,releases}/
scripts/{doctor,dev,validate,benchmark,release}/
tests/{fixtures,contract,geographic,e2e,security,performance}/
data/manifests/                  # small source/release metadata in version control
evidence/                        # small indices; large reports stored separately
```

Large PBFs, graph tiles, archives, raw official files and runtime secrets stay outside Git and web-public directories. Their locations and checksums live in manifests. No shared writable host directory is mounted into every container.

Proposed local ports: browser 5173, ingress 8080, edge internal 8081, spatial internal 8082, routing internal 8083, Martin internal 3000, Valhalla internal 8002, identity development 8084. Database/cache are internal only. Bind optional developer debugging ports to localhost and prevent overlapping service claims. Final port definitions live in one environment contract.

## Domain ownership and consistency

The spatial service owns coverage, postal release metadata, adjacency, areas and grants. The routing service owns road-section identities, saved routes, path revisions, graph bindings and road/route metadata. Area metadata remains within the spatial domain. Shared metadata contracts/types do not imply shared table writes or an extra mandatory microservice. The reused Java IdentityService owns accounts, credentials and its platform roles; Maps owns its resource grants and explicit editor/publisher approvals.

One PostgreSQL deployment may initially host separate schemas and roles. Each first-party service gets only its necessary grants. Nominatim uses a separate database/import lifecycle and, at production scale, a separately budgeted instance. Martin's public read role cannot read private user tables.

Writes commit a domain row, revision, audit entry and outbox event in one transaction. An idempotent worker publishes invalidation/rebinding work. Failed event delivery retries with bounded backoff and a visible dead-letter state. Exactly-once delivery is not assumed. Read-your-write for an editing user comes from the committed row/revision, not waiting for a cache expiry.

Revocation and mutation share a documented serialisation protocol: recheck the current resource grant/authorisation epoch at commit, not only before opening the transaction. If revocation linearises first, the pending write must be denied/aborted; if the write commits first, its valid committed revision is retained and later access is denied. Responses perform current-authorisation projection at a defined linearisation point before sending sensitive bytes. Graph/control snapshot pinning does not freeze access rights. Already delivered bytes cannot be retracted; UI clearing after a known revocation is bounded and offline clients cannot promise instant revocation.

Disaster recovery may restore application grants or publication/control state from before a revocation in the permitted RPO window. Start every restored deployment with protected reads/writes, mutable user-publication projections and control activation **fenced closed** by a fresh recovery epoch; restoring an old database must never reopen old grants automatically. Reconcile current IdP/client authority, independently durable revocation/withdrawal records and the restored resource state before rebuilding caches/projections and authorising a resource again. If the incident's latest security state cannot be established, invalidate recovered sessions/keys as applicable and require administrator reapproval of the affected resources and control/publication state. Retain the fence for unresolved resources. Public immutable basemap assets may continue to serve. P05 defines the epoch/authority protocol; P13 implements the recovery procedure; P15 proves both reconciliation and unknown-history fail-closed paths. Do not assume an outbox backed by the same rolled-back database preserves a lost revocation.

## Data-model outline

Every durable resource has timestamps, actor identifiers where relevant, schema version and a revision policy. Use UUID identifiers where appropriate; graph IDs travel as strings in JSON to avoid JavaScript integer precision loss.

| Schema/table group | Important columns and invariants |
|---|---|
| `platform.source_objects` | Publisher, resource ID, URLs, acquisition UTC, source date, licence hash, original SHA-256, byte length, parser version; originals immutable |
| `platform.dataset_releases` | Dataset kind/country, source IDs, QA result, pipeline version, status and superseded release |
| `platform.release_sets` | Compatible coverage/postal/adjacency/tiles/graph/profile/style/search releases and activation history |
| `coverage.regions` | Country/region ID, accepted MultiPolygon, effective dates, source/release and coverage purpose |
| `postal.codes` | Country, postal-code text, existence/status, directory provenance; no one-office-per-code assumption |
| `postal.offices` | Official office IDs/details and many-to-one postal-code association |
| `postal.boundaries` | Country, release, postal code, source feature IDs, canonical MultiPolygon, QA status, display derivative reference |
| `postal.relationships` | Release, ordered distinct postal pair, exact relationship, shared length, DE-9IM, algorithm version |
| `postal.quality_findings` | Invalidity, overlap, gap/proximity candidates, mismatch and repair-review state |
| `basemap.features` / `basemap.pois` | Owned release-scoped public feature/POI subset, stable OSM/type IDs, category, names/addresses and indexed geometry; bounded detail/category queries |
| `platform.layer_catalogue` | Public ID, source/release, layer schema, min/max zoom, bounds, style/assets, attribution, health, visibility and candidate/publication state |
| `areas.areas` | Stable ID, owner/org, visibility, current revision, lifecycle state |
| `areas.revisions` | Immutable shape/address/metadata snapshot, geodesic area, validated geometry hash, actor, reason |
| `access.grants` | Resource, grantee user/org, permission set, grant/revoke time, authorisation epoch |
| `routing.saved_routes` | Stable owner-controlled record, name, current path revision, metadata and visibility |
| `routing.path_revisions` | Requested and snapped locations, ordered waypoints, mode/options, geometry, graph/profile version, selected alternative, computed UTC |
| `routing.edge_bindings` | Graph release, path revision, sequence index, edge ID string/typed backend ID, direction, fractions along edge and matching confidence |
| `routing.annotations` | Whole-route/point/segment scope, path revision, anchors, typed metadata, ACL and review status |
| `roads.assets` / `roads.sections` / `roads.section_revisions` | Optional whole-road grouping and durable section IDs, canonical line geometry, carriageway/direction scope, source references, reviewed anchors, immutable revisions and binding status; same name alone never groups unrelated roads |
| `metadata.templates` / `metadata.template_revisions` | Optional named field definitions with stable keys, labels, types, units, validation and visibility; no contractor-only schema |
| `metadata.records` / `metadata.record_revisions` | Domain-owned tables implementing one contract: subject/revision, arbitrary bounded fields, optional template, valid-time interval, recorded time, author, optional sources and publication state |
| Optional reference dictionaries | Reusable organisations/projects or other user-defined categories where useful; not required to create a generic record |
| `roads.graph_bindings` | Section revision, graph release, ordered edges/fractions, matching confidence, direction/carriageway and reviewer state |
| `routing.control_revisions` | Explicit typed control kind, validated parameters, scope/direction, profile, validity interval, approver, graph compatibility and compiled payload hash; separate from arbitrary custom attributes |
| `platform.outbox` / `audit.events` | Stable event ID, actor/resource/revision references and redacted details; bounded retention |

Postal logical identity is `(country_iso, postal_code)`; a geometry identity additionally includes its release. The published adjacency release references exactly the boundary release used for its calculation. Releasing a different geometry does not leave the old graph silently attached.

Canonical shapes use SRID 4326. A generated or materialised 3857 derivative supports tiles where warranted. Add GiST indexes on actually queried columns; use geography or an appropriate projection for metric lengths/areas. Do not add every index to every table speculatively. Benchmark storage amplification from canonical geometry, display geometry and indexes.

Large immutable datasets may use country/release partitions and `ST_Subdivide` display/index helpers. These helpers retain source feature IDs and do not alter canonical adjacency semantics. Row-level security is defence in depth if adopted; application resource checks remain mandatory and connection-pool context must be reset on every transaction.

## HTTP contract conventions

All application endpoints are first-party `/api/v1/...`. The application does not expose arbitrary engine parameters or SQL function discovery to public callers.

| Concern | Proposed contract |
|---|---|
| Coordinate arrays | GeoJSON `[longitude, latitude]`; validate finite numbers/range; no silent lat/lon swap |
| Named points | `{ "lon": 77.5946, "lat": 12.9716 }`; adapters transform explicitly |
| Units | `distance_m`, `area_m2`, `shared_border_m`, `duration_s`, `server_duration_ms`; explicit suffixes |
| Errors | Typed problem response with code, request ID, safe field issues and retry hints |
| Standard codes | 400 malformed; 401 missing/invalid identity; 403 denied action; 404 missing/non-disclosable resource; 409 domain conflict; 412 stale `If-Match`; 413 size; 422 invalid geometry/coverage; 429 quota; 503 unavailable dependency |
| Writes | Idempotency key scoped to actor + operation and request-body hash; conflicts never replay a different request |
| Updates | ETag and `If-Match`; stale edits show compare/reload UI rather than overwrite |
| Lists | Stable cursor pagination and bounded limits; every list filtered by visibility |
| Metadata | Typed common envelope plus bounded arbitrary JSON attributes; custom keys remain data, never SQL, executable HTML or automatically forwarded engine options |
| Releases | Responses expose relevant release IDs and computation/source dates |
| Time | UTC stored; effective-time/departure inputs require an explicit timezone/offset; never server-local implicit dates |
| Heavy jobs | 202 + job ID for admitted bounded imports/rebuilds; polling and cancellation; no expensive synchronous upload processing |

Do not leak whether another user's private resource exists. Separate `UNKNOWN_POSTAL_CODE`, `GEOMETRY_UNAVAILABLE`, `INCOMPLETE_DATASET`, `OUT_OF_COVERAGE`, `NO_ROUTE`, `AMBIGUOUS_MATCH`, `STALE_GRAPH_BINDING` and dependency failure. A missing graph or failed cache is not an empty neighbour set or a zero-duration route.

Detailed error oracle: malformed JSON/type/format is HTTP 400; request byte/uncompressed-body limits are 413 `PAYLOAD_TOO_LARGE`; validly parsed but excessive vertex/part/hole/candidate/computation or explicitly requested inline-output budget is 422 `TOO_COMPLEX`; invalid topology is 422 `INVALID_GEOMETRY`; a cursor from an incompatible release is 409 `RELEASE_MISMATCH`. Use 429 for quota and 503 for unavailable dependencies. Never replace these errors with a successful empty result or silently downgrade an explicit response format.

Custom-attribute mutation uses explicit JSON Patch `add`/`replace`/`remove` or an equivalently specified set/remove contract; setting an attribute to null preserves null, while `remove` deletes it. Do not use JSON Merge Patch semantics for arbitrary attributes, because its null-as-delete rule would lose requested values. Typed required envelope fields may independently reject null. Parse JSON numbers exactly enough to check finite/range and integer safety before lossy conversion: bare NaN/Infinity are malformed 400; valid JSON such as `1e309`, `-1e309` or unsafe integer values hidden by exponent/fraction notation is 422 `UNSAFE_NUMBER` under the declared numeric contract.

## Endpoint inventory

| Domain | Proposed routes | Access and response requirements |
|---|---|---|
| Capabilities | `GET /capabilities`, `/coverage`, `/releases/current` | Public; explicit available modes, bounds, datasets and disabled features |
| Hosted map assets | Versioned `/maps/{release}/style.json`, TileJSON, XYZ tiles, glyphs and sprites | Public-safe stable URLs, correct content types/CORS/cache/encoding and matching layer schema |
| Public feature details | `GET /features/{source}/{type}/{id}` | Owned-source reference, safe public properties, release/date and unknown-field handling |
| POI discovery | `GET /pois?category=...&bbox=...` or bounded centre/radius | Indexed owned dataset, geographic/area/result limits and cursor pagination |
| PIN lookup | `GET /countries/IN/postal-codes/{code}` | Source-labelled logical code, offices and geometry availability |
| Postal boundaries | `GET /countries/IN/postal-codes/{code}/geometry` | Full canonical geometry only on explicit bounded request; separate ETag/release |
| Neighbours | `GET /countries/IN/postal-codes/{code}/neighbors` | Exact edges/default summaries; explicit corner flag; `include_geometry=true&format=geojson` returns bounded inline FeatureCollection for the requested page |
| Spatial lookup | `GET /postal-codes/at-point?lon=...&lat=...` | Coverage, boundary ambiguity and source states explicit |
| Ad hoc relation | `POST /spatial/relations` | Approved authenticated analysis of explicit shapes or bounded source candidates; exact edge/corner/overlap/gap and separate metric proximity diagnostic; no arbitrary SQL, unbounded join or adjacency-cache mutation |
| Areas | `POST/GET /areas`, `GET/PATCH/DELETE /areas/{id}` | Scope plus resource permission; revisions and soft-delete policy |
| Area queries | `GET /areas/at-point`, `GET /areas/{id}/revisions` | Authorised only; geometry/address permissions applied |
| Area export | `GET /areas/{id}/export` | Re-authorise; content disposition and no public caching |
| Private overlays | `GET /overlays/areas/{z}/{x}/{y}.mvt` | Session-derived access, revision refresh, no shared cache initially |
| Route calculation | `POST /routes/calculate` | Whitelisted modes/options, coverage/snap limits and provenance-release context |
| Saved routes | `POST/GET /saved-routes`, `GET/PATCH/DELETE /saved-routes/{id}` | Owner/grants; selected path is immutable within revision |
| Route annotations | `POST/PATCH/DELETE /saved-routes/{id}/annotations/...` | Annotation ACL, path revision and typed scope |
| Road registry | `POST/GET /road-sections`, `GET/PATCH /road-sections/{id}` | Approved-editor scope; revisions, exact road selection and audit |
| Metadata records | `POST/GET /road-sections/{id}/metadata`, equivalent area/saved-route routes | Arbitrary bounded fields, optional template, temporal history and correction |
| Metadata templates | `POST/GET /metadata-templates`, versioned updates | Approved schema editors; free-form records remain supported |
| Metadata publication | `POST /metadata-records/{id}/publish` | Domain-routed authorisation; separate publish permission and public/private field policy |
| Route provenance | `GET /calculated-routes/{id}/road-records` or calculation include option | Return records only for matched intervals; explicit unknown/unpublished states; bounded response |
| Advanced routing | `POST /routes/matrix`, `/isochrones`, `/match`, `/optimise` | Feature flags, quotas, cost budgets and endpoint-specific validation |
| Route elevation profile | Bounded `/routes/elevation` adapter | Explicit data-gated source-narrative capability; source/datum/units/sample alignment/no-data states; terrain styling does not substitute for profile output |
| Explicit routing controls | Protected `/routing-controls` and approve/withdraw operations | Whitelisted typed rules, separate approval, validity/graph checks and revision-aware cache keys |
| Location search | `GET /search`, `/reverse` | Local engine; core forward/reverse search, authorised content, coverage and bounded results |
| Jobs/admin | `GET /jobs/{id}`, protected release/QA endpoints | No secrets or raw internal catalogues; explicit admin permission |
| Layer/style administration | Protected catalogue/candidate/preview/publish/rollback endpoints | Source rights and QA gates, versioned candidates and audited publisher actions |

Legacy names such as `/pincodes/{code}/neighbors` can be first-party aliases if client compatibility is needed. Choose one canonical API before implementation; the proposed country-qualified path prevents later global postal ambiguity.

When neighbour geometry is explicitly requested, return actual inline canonical geometries in the documented format, bounded by release-pinned pagination and output budget. Every FeatureCollection feature identifies a returned neighbour and relation; target information is separate so counts are unambiguous. If a page cannot fit, return typed `TOO_COMPLEX` with a remedy, rather than substitute links, simplified shapes or summary silently. Geometry links are additional conveniences. Ad-hoc relation analysis is read-only and cannot publish/rewrite official postal relationships.

### Hosting-client contract

Document one public integration contract for TileJSON, compatible style JSON, XYZ vector tiles, fonts/glyphs, sprites, bounds/zooms, attribution, encodings and release URLs. Publish an independent minimal MapLibre client as an integration fixture, including an authorised second-origin CORS case. Define API base paths behind proxies, external host/protocol generation, ETag/conditional requests and PMTiles range behaviour explicitly.

The public map may use anonymous read access under quotas. If protected machine-to-machine endpoints are offered, give clients scoped credentials with expiry/rotation/revocation and per-client limits. Browser-exposed tokens are public identifiers; origin/referrer checks or an API key alone cannot authorise private user content. No billing/developer-portal system is implied. The serving contract must not expose internal database URLs, credentials or private source catalogues.

## Permissions

| Actor | Public map/PIN/routes | Private resource reads | Create/edit own content | Edit others | Publish/share | Publish road records |
|---|---|---|---|---|---|---|
| Anonymous | Yes within quota | No | No | No | No | No |
| Viewer | Yes | Only granted | No by initial default | No | No | No |
| Approved editor | Yes | Own/granted | Yes | Explicit grants only | Own + permission | No |
| Organisation administrator | Yes | Per organisation policy | Within scope | Explicit organisation authority | Within scope | No by default |
| Platform operator | Yes | Explicit support/admin policy with audit | As granted | Audited controlled access | Controlled | Explicit publisher permission |
| Road-data publisher | Yes | Needed review scope | As granted | As granted | As granted | Yes, after provenance checks |

The confirmed first-release audience is public map + approved editors. Reading a route geometry and reading its sensitive metadata can have distinct permissions. Approved-editor status does not automatically grant publication or editing another editor's records.

Reuse the Java OTP/JWT identity flow through one server-side browser adapter and the Java ApiGateway. Freeze verified identity propagation, current session/account validation and Maps audience/freshness before enabling protected routes. Do not implement another account store, OTP/token issuer or generic gateway. OIDC Authorization Code + PKCE is conditional on explicitly selecting OIDC; the existing Java API is not assumed to be an OIDC provider. Cookies are HttpOnly/Secure with chosen SameSite policy; cookie-authenticated mutations have CSRF protection. Validate issuer/audience/signature/expiry on service tokens; use short lifetimes and key rotation. Resource grants are checked in current application state, so revocation does not wait for a long-lived role token to expire. MFA is required for production privileged roles.

## Cache and tile security

| Data | Key strategy | Invalidation / privacy |
|---|---|---|
| Immutable public basemap | Dataset/style/source hash + z/x/y or archive path/range | Immutable URL; activate a different release URL |
| Public postal neighbours | Country + postal release + adjacency algorithm + code + corner flag | Release-based namespace; bounded negative cache only for complete known results |
| Public filtered tiles | Release + canonical allowed filters + tile + encoding | Whitelist/canonicalise parameters; prevent cache fragmentation and poisoning |
| Private areas/metadata | No shared response cache initially | Check grants every request; `Cache-Control: private, no-store`; clear client sources on logout/revocation |
| Internal edge metadata | Graph release + visibility scope + provenance/annotation revision + edge | Never a global edge-only value returned to all users; bounded pipelining |
| Route computations | Exact canonical inputs + graph/profile + approved control revision + relevant time bucket + visibility scope | Route geometry and metadata enrichment cached separately; descriptive corrections invalidate enrichment only, control changes invalidate affected route computations |

Do not merge public and private layers into a publicly cached composite source. Client-side visibility filters improve UX but do not remove geometry or attributes already downloaded. Sensitive area names, addresses and arbitrary metadata do not belong in public tiles. Prevent shared proxy caching of authenticated tile responses even when the URL is identical for two users.

## Extensible metadata and route enrichment

Construction responsibility is only one metadata example. Support plain records with arbitrary bounded JSON fields, plus optional reusable templates for form guidance and validation. Do not require a contractor, project, authority or source document to save an unrelated note.

Fixed envelope fields are record ID, subject type/ID/revision, scope, owner, ACL, optional template revision, record revision, authored/updated UTC, optional effective dates, optional provenance and publication state. Custom fields may use text, long text, number with optional unit, boolean, date/time, enum, URL, references and bounded nested JSON. A template can add validation without making every record conform to that template. Schema evolution never reinterprets stored historical values silently.

Example templates include construction (`contractor`, `project_reference`, `completion_date`), operations (`inspection_date`, `condition`, `notes`) and any future operator-defined fields. An editor can also create `{ "local_name": "Market access road", "custom_note": "Gate usually closes in the evening" }` without either template. Descriptive fields such as `speed_override` remain data until a separately authorised future feature explicitly interprets them.

Example template-free record (illustrative IDs):

```json
{
  "subject": {
    "type": "road_section",
    "id": "section-example-id",
    "revision": 3,
    "scope": "whole_subject"
  },
  "template_revision_id": null,
  "attributes": {
    "local_name": "Market access road",
    "inspection_score": 7.5,
    "needs_follow_up": true,
    "custom_note": "Operator-entered information",
    "extra_details": { "reference_code": "ABC-123" }
  },
  "sources": [],
  "visibility": "private",
  "state": "draft"
}
```

The server generates record/owner/audit fields from the authenticated actor. Public projections expose only fields permitted by the record's publication/visibility contract. At launch, record-level visibility is sufficient; mixed-sensitivity information can use separate records. Field-level ACLs require a later explicit contract rather than a browser-only hide rule.

Scopes are whole road/identified road section, selected point or interval on that section, whole saved route, point/segment on a specific path revision, or a custom area. A whole-route note is not automatically a factual claim about every road in the route. The same road section can appear in many routes; metadata tied to the section can enrich each of them.

Distinguish effective time from recorded time; preserve corrections, prior revisions and unknowns. Optional provenance distinguishes editor-supplied, externally sourced and reviewed records. Do not require external proof for a private note or mark an unsourced record verified. Field-level visibility, if supported, must be enforced on server projections as well as forms.

For road scope, an editor selects sections using route/edge selection and editable start/end anchors, previews the snapped geometry, declares one/both directions and relevant carriageway, then saves a draft. Show bridges, flyovers, parallel service roads and divided carriageways clearly. Geometric crossing alone cannot propagate one road's metadata to another. Separate publication permission determines which records/fields appear publicly.

For path enrichment, compute a route against one graph release, obtain ordered directed bindings on that release, fetch authorised published section records and annotations, and return deduplicated records with precise matched path intervals. Include subject/template/record IDs, provenance/review status where present, and effective dates. Preserve multiple records and explicit conflicts; show sections with no metadata honestly. Unpublished records never leak through route enrichment or tiles.

Custom descriptive metadata does not automatically change path choice, safety restrictions or ETA. Preserve the original file's explicit routing-control capability separately: supported vehicle limits/profile preferences, polygon exclusions and validated segment preference/cost controls. These use a typed, separately authorised rule contract and are collected before pathfinding. A field called `max_axle_tons` or `speed_override` in an ordinary note does not silently become an enforced rule.

P02-W08 must prove each advertised control against the selected engine version on known alternate corridors, including direction, time validity and graph changes. R37 is not satisfied by merely displaying metadata after calculation. Native engine support is preferred; if a required rule needs an extension/fork, record the precise feasibility/effort decision and leave that acceptance gate open rather than silently dropping the source requirement. Live observed traffic still requires an independent feed; preference factors do not establish calibrated ETA or legal enforcement.

If a road section or annotation is bound to graph G1, it cannot be read as an edge record on graph G2 without rebinding. Keep the original section geometry/revision, stable subject/record identity, path revision when applicable, engine/profile, ordered anchors, OSM references where available and confidence information. Rebinding is `pending → matched/review_required/rejected`; ambiguous changes are never silently accepted.

## Frontend design

Use a map workspace with a layer/style control, search/PIN input, selected-feature panel, neighbour table, route panel, editable-area studio and permission-aware metadata inspector. Keep the map as a rendering boundary behind adapter interfaces; business state does not live only inside MapLibre callbacks.

Persist draft form/geometry deliberately, distinguish unsaved from committed revision, support undo/redo and detect session expiry before discarding work. After saving an area, show the committed geometry immediately in a transient authorised source; refresh the canonical overlay by revision and then remove the transient copy.

Use stable feature IDs for hover/selection, release stale event listeners on style change, cancel superseded search/route requests and protect against stale responses arriving out of order. Reconstruct custom sources/layers after a style swap. Bound the number of detailed features in memory and move expensive non-authoritative preview work off the UI thread when measured necessary.

Provide keyboard-usable forms and lists, adequate focus/contrast and a textual equivalent for postal and route results. Colour alone cannot communicate neighbour relation. Support touch editing and explicit geometry import for users unable to draw precisely. Mobile layout, large text, reduced motion, unsupported WebGL and context loss have defined states.

Make ordinary map interactions explicit: pan/zoom/rotate, compass reset, metric scale, coordinate pick and user-initiated current-location lookup. A denied/timed-out location permission must leave the map usable; do not start background tracking or retain location history by default. Public view links preserve centre/zoom/style and safe public selections, with no access tokens, private geometry or sensitive metadata in URLs. Opening a private resource reference still requires current authorisation.

Place/address search returns selectable locations with source/coverage states and can fill route endpoints. Clicking public road/POI features opens safe details from owned data. Category/nearby discovery queries a bounded indexed POI subset; geocoder relevance results and rendered-tile features are not an exhaustive POI inventory.

Source/layer/style administration includes inventory, source/release dates, licence/admission status, bounds/zooms, rendering health, candidate preview and controlled publication/reversion. Catalogue publication cannot auto-enable an unvalidated mounted file or private dataset.
