# 01 — Source interpretation and requirement traceability

**Status:** planning analysis, 19 October 2026. Line references identify the inspected input documents, not adopted execution authority.

## What the named document contains

The 592-line source has two kinds of material: an architectural research narrative and an embedded master execution prompt. It contains 23 inline PNG assets, including charts, an architecture diagram, mathematical expressions and acceptance thresholds. Those images were extracted and visually inspected as part of this review.

| Source section | Lines | Meaning for implementation planning |
|---|---:|---|
| Architectural synthesis and engine comparison | 3–21 | Motivates tile/routing separation and selects candidate technologies; performance superiority claims need measurements |
| Data formats and scale | 22–27 | Motivates compact tiles and ingestion; counts/sizes describe a claimed snapshot and cannot become universal invariants |
| CRS, coverage and global ambitions | 28–32 | Requires reusable geographic design; overstates how easily worldwide expansion follows |
| Hybrid vector/raster delivery | 33–38 | Requires static basemap delivery, dynamic overlays and future imagery/terrain support |
| Postal topology | 39–46 | Requires edge/corner classification, border lengths and precomputed adjacency; mixes exact and tolerance-based semantics |
| Custom polygons and route metadata | 47–51 | Requires editing, address/attributes, authorisation and routing-graph association |
| Agent harness | 52–122 | Proposes repository and execution governance; contains no additional user authorisation for this turn |
| Original Phase 1 | 125–174 | Infrastructure and ingestion |
| Original Phase 2 | 175–287 | Tile generation, filters and serving |
| Original Phase 3 | 288–347 | Postal topology service |
| Original Phase 4 | 348–406 | Routing, matching and route metadata |
| Original Phase 5 | 407–466 | Identity/RBAC and custom areas |
| Original Phase 6 | 467–494 | Frontend workflows and system validation |
| Scaling and bibliography | 495–546 | Future global/imagery direction and supporting references |

The companion report has 319 lines and offers a broader architecture, exact postal semantics, more careful production gates and a 21-phase P0–P20 breakdown. Its claims that a complete ZIP/specification package exists are not evidence that those files are in this workspace. Internal research citation tokens in that document are not usable source links here; important technical claims were checked against primary documentation independently.

The user's subsequent clarifications take precedence over both files: **public map with approved editors; any metadata may be added, with construction responsibility given only as an example.** Use extensible custom fields and optional templates on explicitly scoped geographic subjects. Arbitrary metadata does not automatically mutate routing costs. The file's explicit routing-customisation capability remains separately tracked under R37 rather than being treated as cancelled by the example. A durable road-section identity lets section metadata survive individual route calculations and appear on other routes traversing the same section.

## Important corrections and conflicts

| ID | Issue in source | Recommended handling and consequence |
|---|---|---|
| C01 | “Zero performance degradation”, sub-millisecond orchestration and blanket 60 FPS | Replace with workload-specific, percentile-based targets and measured device profiles; retain aggressive numbers as stretch goals |
| C02 | Fixed 19,312 polygon count and named Bengaluru neighbour list | Count source features, offices and unique PINs separately; derive reviewed expectations from an actual release, rather than hard-code the document's claims |
| C03 | `pincode` alone is a global primary key | Use country plus postal code plus dataset release; model many offices, multiple polygon parts and unavailable geometry |
| C04 | CRS=4326 described as guaranteeing accuracy | CRS identifies coordinate interpretation; accuracy depends on source, measurement methods and transformations |
| C05 | Degree literals `0.00003`/`0.00005` labelled as metre tolerances | Use geography or an appropriate metric CRS for diagnostics; values in degrees are not fixed distances |
| C06 | `ST_Touches OR ST_DWithin` treats gaps and even overlapping polygons as adjacent | Publish exact edge neighbours separately from corner contacts, overlap defects and near-contact diagnostics |
| C07 | Buffered boundary intersection called exact shared-border length | Compute the actual common lineal boundary and its geodesic length; buffered proximity is a different measurement |
| C08 | Automatic `ST_MakeValid` for all geometry | Preserve original; quarantine invalid official features; generate documented candidate repairs; require explicit acceptance of changes before publication |
| C09 | The sample MVT SQL accepts `role=admin` | Derive identity and permissions from a validated session; never accept client role parameters as authority |
| C10 | Private areas exposed to every editor by role | Enforce ownership and grants at resource level; role alone is insufficient for private resources |
| C11 | Private custom content defaults to public | Default private; publication is a deliberate separately authorised operation |
| C12 | Table-reading tile function marked `IMMUTABLE` | Normally use `STABLE` for read-only table queries; assess parallel safety separately; verify with prepared-plan/update fixtures |
| C13 | Tile selection uses the unbuffered envelope while clipping uses a buffer | Expand the candidate envelope consistently with MVT extent/buffer; test seams and boundary labels |
| C14 | A compressed `.pbf` with nonzero bytes proves the requested layer exists | Decode MVT and inspect geometry/properties/feature IDs; valid empty output is possible |
| C15 | Blind map pre-seeding through very high zoom | Define tile schema and native max zoom; benchmark sparse occupied coverage and overzoom; never seed every tile in a national rectangle through z22 |
| C16 | `martin-cp` assumed to create a full basemap automatically | Choose and test a cartographic tile profile before copying/seeding; serve glyphs, sprites and style JSON locally |
| C17 | Metadata discovered after routing assumed to alter the route already computed | Keep descriptive enrichment separate; R37 gathers approved explicit routing controls before pathfinding and tests actual engine support |
| C18 | Bare graph edge IDs persisted forever | Pair with graph release and direction; keep durable path revision and geographic anchors; rebind/review on rebuild |
| C19 | Round-tripping route geometry through HMM guaranteed to reproduce the exact path | Prefer same-graph edge walking when supported; check continuity and shape agreement; ambiguous results require review |
| C20 | Broad claims about edge weights, traffic, transit and optimisation | Validate actual pinned endpoints/profile behaviour; traffic/transit need independent data; optimisation has bounded semantics |
| C21 | `avoid_polygons` and `/matrix` used as engine assumptions | Adapter contract tests resolve actual engine names; current reference documents `exclude_polygons` and matrix action `/sources_to_targets` |
| C22 | Hard-coded database RAM settings and unconditional `CLUSTER` | Size from measured hardware and concurrency; perform maintenance on inactive data; never impose large locks on the serving release |
| C23 | `ST_Contains` for point lookup excludes boundary points | Define boundary behaviour explicitly; use covers semantics and expose multiple matches/ambiguity where appropriate |
| C24 | Country code plus wider bbox claimed to make planet scale automatic | Require country-specific postal formats, source rights, antimeridian/polar handling, cross-border policy and capacity tests |
| C25 | Dropping imagery into a directory claimed to activate a finished product | Require controlled admission, tile metadata, EULA/attribution, bounds, zooms, costs and browser acceptance |
| C26 | All six phases complete after a 60-second, 500-rps run | Require realistic workload classes, cold/degraded cases, sustained load/soak, security tests and restores |
| C27 | Agent reset after 25 actions | Use a diagnostic checkpoint and bounded retry policy; do not automatically reset containers or erase state based on a tool counter |
| C28 | Only `incomplete → complete` states allowed | Keep stable task IDs and history, but support blocked/review/failed/reopened states and explicit dependency invalidation |
| C29 | No mocks or TODOs anywhere | Production capabilities cannot be replaced by mocks; deterministic test doubles and intentionally incomplete work during development remain legitimate |
| C30 | Exact numeric acceptance expressions are embedded in malformed images | Several images show only `<`, `>` or `~` with no operand; retain legible JSON values (10/50/5/100 ms), and explicitly define missing numerical gates before implementation |
| C31 | Companion report assumes public self-service and full geocoding | Public self-service is outside confirmed approved-editor scope; basic geocoding is recommended core after the hosting audit, with advanced autocomplete separately gated |
| C32 | Companion rejects Terra Draw based on a compatibility concern | Test the actual dependency pair first: the current official MapLibre example demonstrates Terra Draw with MapLibre 6.15.0, but does not prove holes, touch interaction or the full editing suite |

PostgreSQL explains why table-dependent functions should not be labelled immutable. [Function volatility](https://www.postgresql.org/docs/current/xfunc-volatility.html) PostGIS distinguishes contact from distance, including the coordinate-system units of geometry distances. [ST_Touches](https://postgis.net/docs/ST_Touches.html), [ST_DWithin](https://postgis.net/docs/ST_DWithin.html)

Current engine references establish parameter names and available controls; support in a selected release still requires executable tests. [Valhalla route API](https://valhalla.github.io/valhalla/api/route/api-reference/), [Matrix API](https://valhalla.github.io/valhalla/api/matrix/) The editor concern should be resolved experimentally. [Official Terra Draw example](https://maplibre.org/maplibre-gl-js/docs/examples/draw-geometries-with-terra-draw/)

## Product requirements

Requirement IDs remain stable when wording is refined. Source-core requirements and recommended-core additions are identified separately; neither means implemented. “Extension” means separate activation or scope decision. Revision 1.1 promotes basic R28 search/geocoding to recommended core and adds R33–R36 after the hosting completeness audit. Acceptance suites are proposed targets described in Document 05 and the audit.

| ID | Requirement | Source/priority | Planned phases | Acceptance evidence |
|---|---|---|---|---|
| R01 | Operator-controlled map/routing runtime and local assets | Core, lines 5–14 | P02–P06, P15 | Offline-runtime network audit, reproducible environment |
| R02 | India-first supported geography with reusable country model | Core, 28–32 | P00–P04, P16 | COV suite and second-country contract fixture |
| R03 | Versioned source provenance, permissions and quality | Necessary production foundation | P01, P04, P13 | DATA manifests, rejection and rollback evidence |
| R04 | Static basemap and dynamic MVT delivery through Martin | Core, 33–38 | P02, P06 | TILE suite, decoder checks, cache headers |
| R05 | Streets, dark and terrain views; satellite extension contract | Core, 469–480 | P06, P12, P17 | STYLE visual suite and capability discovery |
| R06 | Layer, POI, highway and state filtering | Core, 180–184, 473 | P06, P12 | FILTER decoded-content and browser tests |
| R07 | PIN lookup and polygon display | Core, 39–46 | P04, P07 | POSTAL states, source counts and display fixtures |
| R08 | Direct shared-edge neighbours and separate corner classification | Core, 292–296 | P00, P04, P07 | GEO exact-topology suite |
| R09 | Shared-border lengths, precomputation and cache-backed reads | Core, 303–336 | P07, P14 | GEO symmetry/length; PERF warm/cold |
| R10 | Neighbour explorer with selected polygon and sidebar | Core, 474 | P07, P12 | E2E postal journey with decoded feature identities |
| R11 | Custom Polygon/MultiPolygon drawing, holes and vertex edits | Core, 47–49, 472 | P02, P08 | EDITOR suite, canonical round-trip |
| R12 | Area names, structured addresses, categories and JSON attributes | Core, 434–448 | P08 | AREA schema/CRUD/search/validation |
| R13 | Canonical geometry validation and geodesic area | Core, 414 | P04, P08 | GEO invalid/ring/hole/metric fixtures |
| R14 | Resource-level authorisation and protected writes | Core, 411–455 | P05, P08, P10 | AUTHZ actor×operation×visibility matrix |
| R15 | Live custom overlays and point-in-area queries | Core, 455, 465 | P06, P08 | AREA revision refresh; boundary and ACL tests |
| R16 | Route calculation and turn instructions for selected modes | Core, 348–405 | P02, P09 | ROUTE legality/profile/coverage corpus |
| R17 | Persistent routes with exact selected path and metadata | Core, 365–394 | P10 | SAVED path identity, replay and mutation suite |
| R18 | Directed road association and graph-version-aware rebinding | Core, 356 | P02, P10, P13 | MATCH continuity and release-switch fixtures |
| R19 | Authorised metadata enrichment on overlapping road segments | Core, 394, 404 | P10 | Direction, ACL, duplicate and graph tests |
| R20 | Arbitrary custom metadata, optional templates, scoped history and provenance | User clarification supersedes contractor-only/costing interpretations | P02, P08, P10 | META field/schema/scope suite; ROAD section matching and publication |
| R21 | Bounded matching, matrix, isochrone, stop ordering and data-gated route elevation profiling | Core bounded capabilities, 19/353; elevation is source-narrative capability with DEM gate | P09, P12 | ADV limits, unreachable cells, trace/noise and elevation alignment/units/no-data tests |
| R22 | Measured tile/API/browser performance under concurrency | Core, 91–95, 286, 493 | P14 | PERF reports with versions/hardware/workload |
| R23 | Secure repeatable deployment and health/readiness | Core/production foundation | P03, P05, P13, P15 | CI, deployment and least-privilege evidence |
| R24 | Monitoring, backup, restore and operational runbooks | Necessary production foundation | P03, P13–P15 | OPS drills, PITR restore, on-call simulation |
| R25 | Resumable evidence-backed development records | Core harness intent, 63–105 | P00, P03 and all | Valid task graph and evidence manifests |
| R26 | Global-country expansion without rewriting core domains | Core future, 495–497 | P16 | Country contract, antimeridian and compatibility proof |
| R27 | Licensed satellite/hybrid activation | Core future, 37, 480 | P17 | Imagery rights, ingestion, visual and cost evidence |
| R28 | Basic place/address search and forward/reverse geocoding; advanced prefix autocomplete separately gated | Recommended core after hosting audit; informed by companion | P11, P12, P15 | SEARCH relevance, coverage, privacy and route-endpoint selection |
| R29 | Rich sharing, publication and registered-user creation | Companion expansion; core ownership required | P05, P08, P10, P12 | Share/revoke and moderation decisions |
| R30 | Localised names, mobile access and accessible workflows | Core quality/companion expansion | P06, P12, P15 | Language/font and keyboard/mobile evidence |
| R31 | Traffic-aware ETA and public-transit routing | Optional source-dependent extension | P12 design only | Feed rights, calibration and feature-specific acceptance |
| R32 | Coordinated data/graph/tiles and schema updates | Necessary production foundation | P04, P13 | RELEASE compatibility, rollback and revocation |
| R33 | Documented versioned hosting assets, independent-client integration, headers and scoped client access | Recommended core hosting contract | P03, P05, P06, P13, P15 | HOST independent-client, headers, schema and credential/quota suite |
| R34 | Explicit map controls, current-location consent, coordinate picking, view links and browser matrix | Recommended core map usability | P06, P12, P14 | MAPCTRL and browser/mobile compatibility journeys |
| R35 | Road/POI feature details and bounded category/location discovery from owned data | Recommended core exploration | P04, P06, P11, P12 | POI stable-ID/detail/category/limit/coverage suite |
| R36 | Source/layer/style inventory, preview, admission, publish and rollback administration | Recommended core hosting operations | P06, P12, P13, P15 | CATALOG authorised lifecycle and failure/reversion suite |
| R37 | Explicit authorised routing customisation: vehicle/profile limits, polygon exclusions and validated road preference/cost controls | Original file, lines 19, 50, 393–394; separate from arbitrary descriptive fields | P02, P09, P10, P15 | POLICY pre-pathfinding two-corridor, restriction, ACL and graph-release tests |

## Original six-phase mapping

| Original phase | Detailed plan equivalent | Reason for reordering |
|---|---|---|
| 1 — Infrastructure/data | P00–P04 | Feasibility and supported dependency combinations precede all-India imports |
| 2 — Tiles | P02, P06, P13–P14 | Cartographic generation, access boundaries and release publication need separate gates |
| 3 — Postal neighbours | P04, P07 | Exact canonical semantics depend on accepted source geometry |
| 4 — Routing/metadata | P02, P09–P10, P12 | Road-binding feasibility precedes durable graph associations; metadata remains generic |
| 5 — Security/custom areas | P05, P08 | Security foundation moves before exposed editable resources |
| 6 — Frontend/E2E | P06–P12, P14–P15 | Deliver vertical slices early; finish capacity/security/recovery with representative data |

The additional P16/P17 milestones preserve the original future roadmap. The companion report's more expansive phases inform risk coverage, but this plan does not claim to reproduce its missing handoff package.
