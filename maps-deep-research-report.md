# Production-Grade Self-Operated Mapping Platform for India

**Research and implementation specification, checked 19 October 2026.** This report treats “worldwide availability” and “India-only geographic coverage” as different requirements and follows the uploaded specification as the authoritative product brief, including the mandatory postal-neighbour semantics, user-created boundaries, saved-route metadata, twenty implementation phases, production gates, and downstream-agent handoff requirements. fileciteturn0file0

The complete implementation handoff has also been generated as executable engineering artefacts:

[Download the complete implementation handoff ZIP](sandbox:/mnt/data/mapping-platform-handoff-2026-10-19.zip)

[Read the consolidated engineering specification](sandbox:/mnt/data/mapping-platform-handoff/16_CONSOLIDATED_REPORT.md)

## Executive recommendation and research questions

The recommended baseline is an **India-resident, predominantly open-source geospatial data plane** in which the operator owns the map data pipeline, tile artefacts, search index, routing graphs, postal topology, user geometries and saved-route state. The browser uses **MapLibre GL JS 6.15.0**; immutable base maps use **PMTiles v3** produced from owned OpenStreetMap snapshots with **Planetiler 0.10.2**; first-party application services use **Go 1.26.x**; authoritative application/spatial state uses **PostgreSQL 18/PostGIS 3.6.x**; geocoding uses **Nominatim 5.3.3**; routing uses **Valhalla 3.9.0**; identity uses **Keycloak 26.8.1**; and disposable caching uses **Valkey 9.1.2**. MapLibre's current documentation demonstrates the 6.15.0 API; Planetiler's current release is 0.10.2 and supports high-zoom vector-tile generation; Nominatim identifies 5.3.3 as its current release; and Valhalla 3.9.0 was released on 19 September 2026. citeturn24search0turn24search1turn20search11turn21search0

The architecture deliberately does **not** depend on OSM Foundation public tile or public Nominatim infrastructure for production. OSMF's tile policy explicitly says the community tile servers are capacity-limited, provide no SLA, prohibit certain heavy/bulk use and recommend self-hosting or another provider for unsuitable workloads; OSM data itself is separately available under the ODbL. citeturn0search0turn0search8turn0search16

Five research questions close the main architectural uncertainties:

| Research question | Current conclusion | Confidence | Remaining evidence/action |
|---|---|---|---|
| Can essential mapping be owned rather than delegated to a hosted mapping API? | **Yes.** Rendering, tiles, search, geocoding, routing, postal topology and user geometry all have viable self-hosted implementations. | **High — verified/maintainer evidence.** | Production benchmarks and source/licence gates remain. |
| Can users worldwide access the service while supported geography remains India-only? | **Yes.** Treat worldwide network reach and geographic admission independently; use a versioned India MultiPolygon, never a bbox, for supported operations. | **High for architecture; legal posture needs review.** | Obtain/approve official SoI boundary product and operator-specific Indian geospatial advice. |
| Can direct PIN neighbours be calculated exactly? | **Yes, provided usable official polygons are obtained.** GiST candidate filtering plus exact polygon topology satisfies the requested semantics. | **High for algorithm; source is blocked.** | Acquire and QA the actual DoP GeoJSON. |
| Which search/routing engines best fit India and the feature list? | **Nominatim + Valhalla** are the baseline because they minimise extra infrastructure while covering the required core breadth. | **Medium-high — maintainer capability evidence; performance unproved.** | Execute Indian search/routing corpus experiments before final acceptance. |
| What production design gives high performance without unnecessary distributed-systems complexity? | A small domain-service set, PostgreSQL/PostGIS, immutable release artefacts, short request chains and no baseline Kafka/service mesh/event sourcing. | **High as a design recommendation.** | P15 load/soak testing must establish actual capacity. |

The most important feasibility finding is that **the software stack is not the principal launch risk**. The principal launch risks are authoritative Indian data, permissions and evidence: the actual current Department of Posts PIN-boundary file was not successfully acquired and inspected during this research; the Survey of India product's exact production/redistribution terms still need to be captured; and the operator's legal-entity status materially affects how the DST geospatial rules should be applied. The government announcement confirms that the Department of Posts created national postal-jurisdiction geofencing and uploaded an “All India PIN Code Boundary geo-json” dataset to OGD in 2025, but that announcement is not a substitute for possessing and validating the current data resource itself. citeturn1search4turn2search2

Accordingly, the recommended result is **feasible but not yet launch-cleared**. Engineering can proceed almost entirely with exact synthetic and non-authoritative development fixtures while the three external source/legal gates are closed; no implementation agent should fabricate postal geometry or treat a third-party mirror as official.

## Evidence, India data and licensing strategy

The production pipeline must maintain four independent gates for every data source: **availability**, **authority/provenance**, **permission**, and **technical quality**. Passing one does not imply the others. Government Open Data License–India, for example, provides broad worldwide, royalty-free reuse, adaptation, publication and commercial-product rights for covered data, subject to attribution and exclusions, but it also disclaims warranties and continuity; an implementation still has to establish that the particular resource is actually released under those terms. citeturn3search0

| Source/domain | Recommended production role | Evidence status | Material limitation |
|---|---|---|---|
| **OpenStreetMap** | Roads, routing network, POIs, landmarks, buildings, names and much address content | **Verified primary/maintainer.** ODbL source, bulk planet/replication model available. citeturn0search8turn19search11 | Community data, not authoritative Indian political/postal geography; attribution/share-alike analysis required. |
| **Survey of India Administrative Boundary Database** | India coverage polygon and political/administrative presentation | **Verified official source exists.** SoI makes an ABDB product available through its official portal. citeturn12search1turn12search2turn12search7 | Exact product terms and downloaded file must be captured before production redistribution. |
| **Department of Posts PIN Boundary GeoJSON** | Canonical six-digit PIN polygons and adjacency | **Officially announced/catalogued but resource not yet acquired.** citeturn1search4turn2search2 | **Launch blocker:** geometry validity, completeness, freshness, CRS, counts and licence metadata are unverified. |
| **Department of Posts PIN directory** | PIN existence, postal offices and search enrichment | **Official OGD catalogue.** Metadata observed a monthly resource updated on 10 August 2026. citeturn2search1 | A PIN is not assumed to map one-to-one to an office, district or polygon. |
| **DIGIPIN** | Optional future digital-address lookup | **Official, separate system.** India Post describes it as a nationwide fine-grained digital-address grid, additive to conventional postal addressing. citeturn1search0turn1search3 | Must not be substituted for six-digit PINs or postal boundaries; DoP itself disclaims guarantees of precision/completeness. citeturn1search14 |
| **NASADEM/SRTM-derived NASA products** | Terrain, hillshade and routing elevation enrichment | **Verified primary scientific data.** NASA provides approximately 1-arc-second/30 m elevation products. citeturn22search16turn22search22 | Not road-grade elevation authority; static/slow-changing. |
| **Indian transit feeds** | Future transit routing | **Unresolved.** | No single authoritative pan-India GTFS source was established; activate feed-by-feed only after rights/quality review. |
| **Traffic/closures/observed speeds** | Future traffic-aware ETA and routing | **Unavailable in baseline.** Valhalla consumes separate live/historical traffic overlays rather than manufacturing traffic data. citeturn21search8 | Do not advertise live traffic or calibrated traffic ETA without a lawful feed/observation pipeline. |
| **NRSC/ISRO Bhoonidhi / NSIL** | Future satellite/hybrid imagery | **Verified official channel.** NRSC says Bhoonidhi remains the dissemination platform and commercial IRS activities are handled through NSIL under the current policy framework. citeturn22search0turn22search4turn22search6 | Product-level resolution, EULA, commercial rights, cost and caching conditions need procurement. |

**OpenStreetMap acquisition.** Production should ingest bulk source data rather than querying public hosted services. Use an OSM snapshot plus replication state, preserve the upstream timestamp and SHA-256, and make the India extract with Osmium using the approved polygon rather than a rectangular crop. Osmium natively supports Polygon/MultiPolygon extract regions and documents the reference-completeness trade-offs among its extraction strategies. citeturn19search0

**Indian geospatial-law posture.** The 2021 DST framework establishes accuracy thresholds and specific treatment of finer-than-threshold data, includes an Indian-entity regime and a different foreign-entity regime, and requires political maps to follow Survey of India-published political boundaries/data. The safest initial architecture is therefore to keep detailed geospatial databases, generated detailed map artefacts and processing in Indian infrastructure until qualified counsel has applied the rules to the actual operator and datasets. This is a **conservative design assumption, not a legal conclusion**. citeturn12search15turn12search13

The fact that the SoI ABDB is available for download does not, by itself, prove that every desired redistribution or derived-product use is authorised. The implementation agent must save the exact terms presented with the acquired product and obtain the required operator approval; OSM administrative boundaries are not an acceptable silent replacement for an authoritative Indian political representation. citeturn12search1turn12search7

**Data acquisition must be forensic and reproducible.** Every source record should capture publisher, original location, acquisition UTC, publication/update metadata, licence snapshot, HTTP metadata where available, byte length, SHA-256, parser/tool versions and immutable original bytes. A dynamic data.gov.in or Bhoonidhi page may be collected through ordinary headless-browser navigation, but the automation must not bypass authentication, CAPTCHA, licence acceptance or other controls. The exact process is specified in `05_SOURCE_COLLECTION_PLAN.md` in the downloadable handoff.

The postal source is the most important current blocker. The downstream sequence is explicit: retrieve the official DoP resource; preserve the untouched bytes; hash it; verify JSON structure and coordinate range; determine CRS/source metadata; count records and distinct PINs; detect duplicate/missing PIN IDs; run `ST_IsValid`; report holes, multipart geometry, disconnected components, overlaps and gaps; compare against the official PIN directory; visually inspect geographically stratified samples; and only then decide whether a postal release is publishable. **A name such as “All India PIN Code Boundary” is not evidence that every PIN has a valid authoritative polygon.**

## Selected stack, algorithms and production architecture

The renderer choice is **MapLibre GL JS 6.15.0**. It is a current TypeScript/WebGL vector-map renderer controlled by style documents rather than a hosted map product. citeturn24search0 The base-map build choice is **Planetiler 0.10.2**, using an in-repository tileset profile and operator-owned OSM input. The current release supports tiles through zoom 16 and tracks recent OpenMapTiles schema work. citeturn24search1 Immutable output is packaged as **PMTiles v3**: PMTiles is explicitly designed for range-request access to a static archive, which makes it attractive for immutable release artefacts but inappropriate as the authoritative store for changing private user data. citeturn24search40turn24search45

A noteworthy implementation choice is **not** to make initial custom-area editing depend on Terra Draw. Its current repository supports MapLibre adapters, but a 2026 issue specifically tracks MapLibre v6 compatibility, while current MapLibre is already v6.15.0. The baseline therefore defines a first-party `GeometryEditor` port over MapLibre sources/layers; a mature editor library may replace that adapter after a compatibility/editing suite passes without changing the area-domain contract. citeturn24search7turn24search20

For search, **Nominatim 5.3.3** is the baseline local OSM geocoder. Nominatim's current ICU tokenizer supports normalisation and configurable transliteration, and `countrycodes` is a genuine hard search filter rather than merely a ranking hint. citeturn20search5turn20search1 The public application search API is nevertheless first-party: it recognises coordinate syntax, exact six-digit PINs, authorised custom areas/saved routes and OSM place/address results, then performs the platform's official coverage-polygon post-filter. Nominatim reverse geocoding must be presented with correct provenance/confidence because it generally returns a suitable nearby OSM feature rather than proving an exact legal street address. citeturn9search7

For routing, **Valhalla 3.9.0** is preferred over OSRM or GraphHopper because one engine supplies more of the requested initial/near-term capability surface: runtime dynamic costing, driving/walking/cycling, motorcycle and motor-scooter modes, matrices, isochrones and map matching, with hooks for separately supplied traffic and GTFS data. citeturn21search0turn21search1turn21search6turn21search9turn21search10 This choice is about feature fit and operating coherence, **not a published claim that Valhalla is faster in India**.

The algorithm research supports keeping routing-engine replacement behind a port. Classic Contraction Hierarchies achieve very fast exact road-network queries by preprocessing shortcuts; CCH separates topology preprocessing from fast cost customisation and is particularly relevant when edge weights change; Customizable Route Planning similarly targets rapid adaptation of arbitrary metrics and turn costs. citeturn18search6turn18search0turn18search1 OSRM exposes CH and MLD, while GraphHopper exposes CH and landmark/flexible approaches; they remain credible alternatives if the controlled P2 experiment proves a material quality/latency advantage for the target workload. citeturn6search3turn6search10 For noisy GPS map matching, the Newson–Krumm HMM/Viterbi formulation remains a foundational reference, and Valhalla's Meili implementation itself documents Viterbi-style matching. citeturn18search2turn21search12

For first-party state, select **PostgreSQL 18/PostGIS 3.6.x**. PostgreSQL 18.6 was the current supported PostgreSQL 18 patch observed during research, while PostGIS 3.6 is the current stable branch; the deployment lockfile should freeze an actually supported cloud/extension combination rather than blindly assume a managed provider has every upstream patch immediately. citeturn4search14turn4search19

Identity is **Keycloak 26.8.1**; the October 2026 release also illustrates why exact patch upgrades must be part of security operations rather than a one-time install. citeturn14search9 Disposable cache is **Valkey 9.1.2**, whose release page records a September 2026 release. citeturn14search26 Kubernetes upstream currently maintains 1.35, 1.36 and 1.37 branches, with 1.37.1 the latest listed release; the baseline deliberately targets Kubernetes **1.36.x** on managed AWS EKS rather than demanding the newest upstream minor before provider compatibility has been verified. citeturn14search1

```mermaid
flowchart LR
    U[Users worldwide] --> CDN[Global CDN<br/>app shell only]
    U --> EDGE[WAF / network ingress]
    EDGE --> API[edge-api<br/>India region]

    API --> COV[coverage]
    API --> POS[postal]
    API --> AREA[areas]
    API --> SEA[search]
    API --> RTE[routing]
    API --> SR[saved-routes]

    SEA --> NOM[Nominatim 5.3.3]
    RTE --> VAL[Valhalla 3.9.0]

    COV --> PG[(PostgreSQL/PostGIS)]
    POS --> PG
    AREA --> PG
    SEA --> PG
    SR --> PG

    API --> KC[Keycloak]
    API --> CACHE[(Valkey)]

    TILE[India-resident tile/range delivery] --> OBJ[(Object storage<br/>PMTiles + graph releases)]
    U --> TILE
    VAL --> OBJ

    ING[Isolated ingestion/build jobs] --> OBJ
    ING --> PG
    ING --> NOM
```

This is a **microservice architecture, but intentionally not a microservice maximalist architecture**. The normal interactive path is no longer than edge API → one domain service → its database/engine adapter. Heavy OSM imports, Nominatim indexing, Valhalla graph builds, PMTiles generation and postal topology computation never occur synchronously in a user request. There is no baseline service mesh, Kafka cluster, event store or independent database technology per service.

The first-party domains are: **coverage**, **postal**, **areas**, **search**, **routing**, and **saved routes**. Identity and the external open-source engines are platform services; ingestion/publication is asynchronous infrastructure. Application-domain changes use a transactional PostgreSQL outbox and idempotent consumers. A message broker is added only if measured fan-out or backlog justifies it.

## Geographic semantics, postal topology and normative product contracts

The architecture closes the most important coverage question with one rule: **a versioned canonical coverage MultiPolygon, not a bounding rectangle, is the admission authority**.

| Operation | India-release behaviour |
|---|---|
| Forward search | Nominatim `countrycodes=in` is an upstream filter; every returned coordinate is post-filtered against active official coverage. |
| Reverse geocode | Coordinate outside coverage → `OUT_OF_COVERAGE` before lookup. |
| Route endpoints/waypoints | Every requested location must be covered. |
| Snapping | Snapped graph location must also be covered and within configured snap distance. |
| Complete route | Every candidate path is checked; a path leaving supported coverage is rejected. A wholly covered alternative may be selected instead. |
| Custom-area save/import | Whole canonical geometry must be covered. Partial intersection is rejected with diagnostics; never silently clipped. |
| Saved route | Only a currently accepted route path may become a new saved path revision. |
| Postal/spatial query | Query geometry or coordinate must satisfy the relevant admission policy. |
| Detailed tiles/overlays | India only. |
| Low-zoom world context | May show coarse global context but grants **no** supported search/routing/postal semantics outside India. |

For roads close to international boundaries, the route graph may internally contain a controlled processing buffer to retain graph/reference completeness. That does **not** expand product coverage. An endpoint-inside/route-outside result must therefore be detected at the resulting path rather than silently treated as a supported cross-border route.

For custom content, a point exactly on the approved coverage boundary is considered covered. The proposed database convention uses WGS84 geometry/SRID 4326 for canonical shapes and geography or explicitly documented projected coordinates for metric calculations. Bboxes, H3 cells and other coarse spatial keys are accelerators only and never final authorities.

**Postal adjacency is more stringent than `ST_Touches`.** PostGIS defines `ST_Touches` as geometries sharing at least one point while their interiors do not intersect, which includes a mere corner contact; its spatial predicates can use spatial indexes for candidate filtering. citeturn11search11turn11search3 Therefore the normative algorithm is:

```text
For every distinct canonical PIN pair A,B whose indexed bounding boxes intersect:

    if interiors overlap:
        relationship = OVERLAP_DEFECT

    else if ST_Touches(A,B):
        S = lineal component of
            ST_Intersection(ST_Boundary(A), ST_Boundary(B))

        if topological_dimension(S) == 1
           and geodesic_length(S) > 0:
            relationship = EDGE_NEIGHBOUR
            shared_border_m = geodesic_length(S)

        else:
            relationship = POINT_CONTACT

    else:
        relationship = NONE
```

PostGIS supplies the detailed DE-9IM/`ST_Relate` machinery when a precise topological relation needs to be inspected beyond a generic predicate, and line lengths can be calculated in metre-based geography semantics. citeturn11search17turn11search1

There is deliberately **no snap-distance or minimum business-length threshold** in the canonical adjacency decision. A genuine, however short, positive shared segment is a neighbour; a tiny gap is not. Tolerances are diagnostic tools for identifying suspect source data, not a way to manufacture adjacency. Original geometry is preserved. `ST_MakeValid` can create a candidate repair, but automatic repair is not publication: an invalid official source feature is quarantined until the repair is reviewed and versioned. PostGIS documents `ST_IsValid` and `ST_MakeValid` for exactly these validity operations. citeturn11search7turn11search23

The synthetic postal acceptance set is fixed rather than left to the implementation agent to invent:

| Fixture | Expected relationship |
|---|---|
| Two squares sharing a full edge | edge neighbour |
| Corner-only contact | point contact, **not** neighbour |
| Microscopic positive gap | no relationship |
| Interior overlap | overlap defect, **not** neighbour |
| Polygon filling a hole and sharing the hole ring | edge neighbour |
| Multipart PIN touching through one component | one postal-pair neighbour |
| Very short but positive edge | edge neighbour |
| Island with no contacts | complete empty neighbour set |
| Duplicate/self pair | forbidden |
| Recomputed pair in opposite query direction | symmetric result |

All postal adjacency is calculated from **canonical unsimplified geometry**. Display tiles may generalise boundaries, but they never feed adjacency or containment. Generalisation of adjacent public polygons should share a common arc representation so simplification cannot create visible seams by simplifying both sides independently.

**Custom areas.** Every registered user receives private-by-default areas. The canonical lifecycle is `draft → validate → metadata → preview → saved → published/shared → archived/deleted/restored`. Polygon/MultiPolygon, holes and disconnected parts are first-class. A circle is represented semantically as centre+radius, with display polygon as a derivative rather than pretending GeoJSON itself natively represents a circle. A stale `If-Match` revision returns a conflict; no CRDT is necessary for the initial product.

Launch limits are proposed as 25,000 canonical vertices per ordinary area, 100 parts, 100 holes, 10 MB uncompressed request, 50 tags and 64 custom attributes. Anything larger is an explicit asynchronous/import policy rather than an unbounded SQL request. GeoJSON is the mandatory import/export interchange for launch; richer formats can be added to isolated ingestion workers.

**Saved routes.** A durable `route_id` and immutable `path_revision_id` are separate from endpoint hashes or engine edge IDs. Every path revision records start/end/ordered waypoints, direction, mode/preferences, selected alternative, geometry, distance, duration, calculation UTC, routing-engine/profile version and routing-network release. Two paths with the same endpoints remain distinct.

Route annotations have three scopes: whole route, point and segment. Segment/path instructions are attached to a specific path revision. When direction, waypoints, mode, selected alternative or network recalculation changes the geometry, path-specific annotations become `review_required` rather than silently moving to the new path. This is one of the P11 no-go invariants.

**API conventions.** Creates use `Idempotency-Key`; mutable resources use ETag/`If-Match`; IDs are UUIDv7; public geometry coordinate arrays are longitude/latitude; pagination is opaque cursor-based; metre/millisecond units are explicit; stable typed problem responses distinguish `UNKNOWN`, `OUT_OF_COVERAGE`, `GEOMETRY_UNAVAILABLE`, `INCOMPLETE`, `CONFLICT`, `FORBIDDEN`, `TOO_COMPLEX` and service-unavailable states. The normative machine-readable contract is included in `contracts/openapi.yaml`.

## Implementation phases, experiments and traceability

All twenty-one required phases have been expanded in `13_PHASES.md` using the requested twenty-part template: objective/outcome; scope; prerequisites; decisions/experiments; services/contracts; ordered work packages; completion checklist; exact fixtures/actions/results; test classes; performance/quality thresholds; negative testing; observability; deployment/rollback/recovery; evidence; risks; go/no-go; effort; parallelism; downstream entry instruction; and resume state.

The dependency-ordered implementation is:

| Phase | Main deliverable | Hard exit condition |
|---|---|---|
| **P0 Requirements/coverage/workload** | Frozen requirement IDs, admission semantics, permission matrix and workload assumptions | No ambiguity between worldwide availability and India coverage |
| **P1 Data feasibility/licensing** | Source ledger and actual government data | DoP PIN + SoI source/rights either pass or become explicit launch blockers |
| **P2 Technology/algorithms** | Reproducible Indian renderer/search/routing/topology experiments | Selected baseline passes quality before performance comparison |
| **P3 Architecture/contracts** | Repository, OpenAPI, models, authz and event contracts | No undocumented cross-service write or missing revision semantics |
| **P4 Platform foundation** | IaC, CI/CD, secrets, identity, telemetry | Reproducible environment and rollback; no plaintext production secret |
| **P5 Ingestion/QA** | Immutable acquisition, quarantine and release manifests | Failed data never replaces last known good |
| **P6 Base map/UI** | PMTiles delivery and MapLibre map shell | Attribution, visual and initial-viewport budgets pass |
| **P7 Postal boundaries/neighbours** | PIN API, overlays and exact adjacency graph | Every topology fixture passes; no overlap exposed as neighbour |
| **P8 Custom areas** | Drawing, revisions, metadata, ACLs and spatial queries | Private-by-default, no silent repair, full revocation |
| **P9 Search/geocoding** | Local India search and reverse geocode | Relevance, multilingual, latency and leakage corpus passes |
| **P10 Routing** | Profiles, alternatives, instructions and coverage enforcement | Must-pass route legality/coverage failures = zero |
| **P11 Saved routes/metadata** | Snapshots, revisions, metadata and annotations | Different paths stay distinct; annotations never silently transfer |
| **P12 Navigation/advanced** | Map matching, reroute, matrices, isochrones, bounded optimisation | Noise/cancellation/limit tests pass |
| **P13 Complete views/UX** | Layers, languages, preferences, accessibility/admin | Mandatory workflows remain accessible and permission-correct |
| **P14 Updates/releases** | Scheduler, compatibility manifests, migration/rollback | No mixed incompatible release can become active |
| **P15 Performance hardening** | Peak/stress/soak/cold/degraded capacity evidence | All baseline budgets pass without correctness reductions |
| **P16 Security/governance** | Authz/privacy/abuse/dependency/licence dossier | No unaccepted critical/high issue or mandatory licence blocker |
| **P17 Resilience/recovery** | Failure drills and actual restores | RPO/RTO established by exercises, not configuration |
| **P18 India acceptance** | Geographically diverse full-system dossier | Every MUST requirement has passing traceability evidence |
| **P19 Global expansion** | Country-strategy onboarding | A second synthetic country integrates without weakening India rules |
| **P20 Satellite/hybrid** | Lawful imagery product extension | Rights, attribution, residency, cost and performance all pass before activation |

Several experiments remain intentionally unclaimed.

**Search experiment.** Build at least a 1,000-query reviewed India corpus covering metropolitan, urban, rural, village, landmark, address, PIN and coordinate searches, including English and major Indian scripts/transliterations where source data exists. The proposed release thresholds are exact PIN top-1 = 100%, coordinate parser top-1 = 100%, named-place/address MRR@5 ≥ 0.85, top-five recall ≥ 0.95 and one-edit typo top-five recall ≥ 0.80. Nominatim's ICU design makes multilingual/transliteration testing credible, but it does not establish those scores in advance. citeturn20search5

**Routing experiment.** Benchmark Valhalla, OSRM and GraphHopper against the same dated India OSM extract, OD corpus and hardware class. Because their default cost/profile semantics differ, do not declare a faster engine “more correct” based solely on route identity. A 200-case reviewed corpus must include one-way roads, turn restrictions, divided carriageways, grade-separated flyovers, bridges/tunnels, access/private roads, ferries, rural disconnections, mountain roads, islands and border cases. Valhalla's documented capabilities establish feature availability, not Indian map completeness or legality. citeturn21search13turn21search18

**Algorithm baselines.** Synthetic graph fixtures compare Dijkstra, bidirectional search, A*/landmarks, CH/CCH/multilevel concepts under equivalent costs. Equal-cost paths need not have the same geometry; the validation checks legality and declared objective cost. CCH's published motivation—separating topology preprocessing from comparatively lightweight metric customisation—makes it the main reconsideration candidate if frequently changing route costs later become the dominant workload. citeturn18search0

**Multi-stop optimisation.** The baseline does not pretend every vehicle-routing problem is solved optimally. For a plain unconstrained small route-order problem, use Held–Karp exact dynamic programming through 10 stops, with a brute-force fixture baseline for still smaller cases; for 11–50 stops, use a labelled heuristic such as insertion plus 2-opt under a time budget. Time windows, capacities and fleet optimisation become a separate constrained optimisation feature rather than being hidden in “route optimisation”.

**Traceability** is machine-readable in `02_REQUIREMENTS_TRACEABILITY.yaml` and human-readable in `17_TRACEABILITY_MATRIX.md`. The mandatory chain is:

`Requirement → source evidence → ADR → owning component → phase/work package → contract/model/UI → test → numerical/invariant threshold → stored evidence artefact`.

No phase can be marked completed simply because code exists.

## Performance, security, reliability and cost envelope

“Best performance” is translated into measurable gates rather than an architectural adjective. These are **proposed acceptance targets, not measured achievements**.

| Operation | Medium-baseline acceptance target |
|---|---:|
| PIN entity/neighbour API | p50 ≤35 ms; p95 ≤120 ms; p99 ≤250 ms |
| Area/saved-route read/write | p95 ≤200 ms; p99 ≤500 ms |
| Autocomplete server time | p95 ≤150 ms; p99 ≤300 ms |
| Full forward search | p95 ≤400 ms |
| Reverse geocode | p95 ≤250 ms |
| Short route under 50 km | p95 ≤300 ms |
| Long India route | p95 ≤800 ms |
| Two route alternatives | p95 ≤1.2 s |
| Reroute | p95 ≤400 ms |
| 10×10 matrix | p95 ≤1 s |
| 25×25 matrix | p95 ≤3 s |
| Initial usable viewport | p75 ≤3.0 s; p95 ≤5.0 s on the agreed mid-tier mobile/4G profile |
| Dynamic platform errors excluding caller 4xx | <0.5% at rated medium load |
| App/base-map availability objective | 99.95% monthly |
| Core dynamic API availability objective | 99.9% monthly |
| User-state disaster target | RPO ≤15 min; regional RTO ≤4 h, **demonstrated** before launch |

The planning workloads are deliberately numerical: **small** = 5,000 DAU/20 dynamic rps/200 tile requests per second; **medium baseline** = 50,000 DAU/150 dynamic rps/2,000 tile-range requests per second; **large trigger** = 500,000 DAU/1,000 dynamic rps/20,000 tile-range requests per second. These are explicitly **assumed for planning**, not forecasts or benchmarks.

P15 must report server-processing and network-inclusive times separately and record exact commit, container digests, data releases, instance types, region, client location, cache state, warm-up, concurrency, payload sizes, test duration and timeout accounting. Cold cache, warm cache, hotspot, stress, eight-hour soak, dependency degradation and cache-stampede tests are mandatory. Any optimisation that improves latency by silently weakening geographic correctness, security, freshness or routing restrictions fails the gate.

The base-map architecture makes an important privacy/security distinction: immutable public PMTiles are suitable for public source data, while **private custom areas and route metadata never enter a globally cacheable public archive**. Authenticated area overlays are produced by an authorised MVT/GeoJSON service or an access-controlled private artefact whose cache key includes visibility/tenant/release semantics.

Authentication uses OIDC Authorization Code + PKCE through Keycloak; platform administrators require MFA. Keycloak should supply identity and coarse roles, but area/route ownership and grants remain application-domain state so every service can perform resource-level decisions. The permission model separately covers viewing, metadata viewing, path editing, metadata editing, sharing, publication, delete/restore and access management.

India's final Digital Personal Data Protection Rules, 2025 were published by MeitY on 14 November 2025, so privacy implementation should be reviewed against the actual current Act/Rules rather than an old draft. citeturn15search0 The design consequently minimises stored personal/location data, separates private resources, supports deletion/retention workflows, redacts logs and requires an operator-specific legal retention/privacy decision before production.

CERT-In continues to publish directions under section 70B, and current 2026 advisories explicitly emphasise centralised logging, rate/automation controls, secrets management, environment isolation and tested recovery; one recent advisory specifies at least 180-day log retention as part of its recommended controls. citeturn15search2turn15search9turn15search13 The handoff therefore uses 180 days as a conservative security-log baseline while requiring the legal/security owner to establish exact statutory applicability.

Uploads are particularly constrained: no server-side arbitrary URL fetch at launch, which largely eliminates import-related SSRF; content length and geometry complexity are checked before expensive parsing; archive formats, when later enabled, require path traversal and decompression-bomb guards; parsing workers have restricted network egress; canonical area geometry is server-validated independently of the browser. Descriptive metadata is never executable routing policy.

For operations, user/application state needs PITR and cross-India-region recovery evidence; source/tiles/routing artefacts are immutable and content-addressed. Production keeps the current and at least two previous validated release sets readily recoverable. Database schema changes use expand/migrate/contract; a source publication is write-new-artefacts then atomic active-manifest switch, never mutation of an active release.

AWS is a recommended **infrastructure provider**, not a mapping dependency. AWS currently prices standard-support EKS control planes at USD 0.10 per cluster-hour, while EC2, RDS and S3 add usage-, configuration- and region-dependent charges. citeturn23search5turn23search0turn23search6turn23search1 Under the explicitly assumed medium workload, the engineering budget envelope is approximately **USD 4,000–10,000 per month**, excluding tax, enterprise support, abnormal egress, commercial traffic/transit/satellite data and external security assessment. This is **estimated**, not an AWS quote; Phase 2/4 must replace it with a dated regional calculator bill of materials after real graph/index/storage sizes are known.

A realistic organisational estimate is a **six-to-eight-person strong core team over roughly six to nine calendar months**, with geospatial/data, backend/distributed systems, web mapping/UX, SRE, QA/performance and security competencies. This too is planning rather than measured effort. The actual critical path runs through source/legal feasibility, core contracts and infrastructure, not merely UI implementation.

## Implementation-agent handoff, unresolved inputs and completion evidence

The generated package is designed to be used without this conversation. It contains **26 versioned specification artefacts** including the consolidated report, requirement manifest, decision records, source manifest, OpenAPI/event/model/geographic contracts, source-collection plan, dependency task graph, all implementation phases, bootstrap specification, validation package, operations runbooks, blocker register, resume state, cost/staffing analysis, traceability matrix, source register and package hash manifest.

[Download the complete implementation handoff ZIP](sandbox:/mnt/data/mapping-platform-handoff-2026-10-19.zip)

[Open the consolidated specification](sandbox:/mnt/data/mapping-platform-handoff/16_CONSOLIDATED_REPORT.md)

The downstream agent's exact starting order is:

`00_HANDOFF_INDEX.md` → `01_IMPLEMENTATION_AGENT_BRIEF.md` → `03_DECISION_RECORDS.md` → `04_REPOSITORY_SERVICE_BLUEPRINT.md` → `contracts/*` → `06_DATA_ACQUISITION_MANIFEST.yaml` → `07_TASK_GRAPH.yaml` → `13_PHASES.md` → `09_VALIDATION_PACKAGE.md` → `10_OPERATIONS_RUNBOOKS.md` → `11_HUMAN_INPUT_BLOCKERS.yaml` → `12_PROGRESS_STATE.json`.

The first code/work package is **P0-WP01: freeze requirement IDs and the capability matrix**, immediately followed where independent by official-source acquisition work. The bootstrap specification assigns the implementation agent to create and then validate concrete repository targets such as `make doctor`, `make dev-up`, `make migrate`, `make fixtures`, unit/contract/geographic/E2E/security tests, benchmark smoke tests, data acquisition, release build/publication and rollback. The specification deliberately does **not** claim those scripts exist today.

Only seven classes of input genuinely remain outside autonomous engineering:

| Blocker | Human/external action | What work may continue |
|---|---|---|
| **HUM-001 — launch blocker** | Establish operator legal-entity status and obtain qualified advice on DST/SoI/data-residency/territorial-representation obligations | All software, synthetic geography and non-production infrastructure |
| **HUM-002 — launch blocker** | Acquire current official DoP PIN Boundary GeoJSON plus exact metadata/licence | Full postal pipeline/API/topology against synthetic fixtures |
| **HUM-003 — launch blocker** | Acquire approved SoI boundary product and exact production terms | Coverage engine with synthetic test polygon |
| **HUM-004 — deployment blocker** | Supply authorised cloud account, DNS/domain, budgets, KMS/secret authority and production administrator identities | Local/staging-neutral IaC and all application code |
| **HUM-005 — product/legal input** | Public-publication/moderation, organisation ownership, retention/privacy notice and branding decisions | Private/direct-sharing implementation |
| **HUM-006 — optional feature blocker** | Obtain GTFS, traffic and satellite rights/data if those features are activated | Core map/search/routing; matrices/map matching; imagery extension code |
| **HUM-007 — go-live authority** | Production approval and required independent security/legal sign-off | All technical P0–P18 evidence preparation |

No routine schema, language, algorithm, test-fixture, cache, library or service-boundary choice is left as a human question.

The package's progress model is resumable. `12_PROGRESS_STATE.json` records completed tasks, current task, version environment, release IDs, evidence paths, failed checks, blockers and the next safe action. The implementation agent is instructed not to rerun destructive setup blindly, not to overwrite an existing valid environment, and never to mark a task done without its evidence manifest.

The final completion states are deliberately separate:

| Completion state | Required evidence |
|---|---|
| **Research/specification complete** | Selected baseline, normative contracts, task graph and all unresolved external inputs explicitly isolated — **this handoff meets that state** |
| **Application functionality implemented** | Every MUST capability exists in real code; mocks are not counted |
| **Verified local integration** | Synthetic fixtures and permitted local source samples pass unit, contract, topology and E2E tests |
| **Staging acceptance** | Actual authorised Indian source releases pass source, search, routing, visual, performance, security and restore gates |
| **Deployment readiness** | Signed immutable images, IaC plans, licences, secrets process, runbooks, migration/rollback and approvals complete |
| **Actual production validation** | Staged canary, real SLO evidence, production rollback readiness and live operational monitoring demonstrated |

The chosen baseline is therefore **MapLibre + operator-generated PMTiles, OSM bulk data, SoI official political/coverage data once licensed, Department of Posts PIN data once acquired and validated, PostgreSQL/PostGIS, Nominatim, Valhalla, Keycloak, Valkey and a small Go domain-service architecture**. MapLibre/PMTiles make high-performance map delivery independent of a hosted mapping API; Nominatim and Valhalla cover the required local search/routing foundations; PostGIS supplies the exact spatial topology needed for postal and custom-area operations; immutable versioned data releases prevent ingestion work and data inconsistency from contaminating request paths. citeturn24search0turn24search40turn20search7turn21search14turn11search17

What remains to be **proved rather than assumed** is equally explicit: Indian search relevance, Indian route legality/quality/latency, actual PIN geometry quality/completeness, exact SoI/DoP permissions, measured infrastructure size/cost, achieved RPO/RTO and the production security/SLO gates. The application is not entitled to call itself production-ready until those P1, P2, P7, P9, P10 and P15–P18 evidence artefacts exist and every mandatory requirement can be traced to an actual passing result.