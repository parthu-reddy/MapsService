# 04 — Detailed delivery sequence

**Scope amendment — 27 October 2026:** [Reuse existing Java identity and gateway](15-JAVA-IDENTITY-GATEWAY-REUSE.md). The P05 work table is revised in place; original IDs/dependencies remain. P05 historical acceptance does not establish Java integration.

**Current schedule — 20 October 2026:** [Maps first; login and sessions last](13-MAPS-FIRST-EXECUTION.md).
P05 and protected product integration are deferred until maps implementation
finishes. The tables below retain stable deliverables and final acceptance;
`maps_first_execution` in the tracker supplies scoped implementation prerequisites.


This is a work breakdown, not execution authorisation. All work is initially planned. Phase estimates in Document 06 include review, tests and integration. No phase is complete merely because its listed files exist.

The [phased-plan index](../../phased-plan/README.md) provides 35 implementation folders by feature/work type, each with `plan.md`, `checklist.md` and `validation.md`. This file remains the consolidated overview of the 18 stable P00–P17 milestones. Actual lessons files are created only in an owning folder after its implementation and required validation complete.

Every phase produces an evidence index containing code commit, relevant dependency/data/release IDs, environment, commands/actions, outcomes, limitations and next safe action. Each work package below also has a machine-readable entry in `PLAN-TRACKER.json`. Gate names identify proposed test suites in Document 05.

## P00 — Freeze the product and acceptance contract

**Outcome:** implementation begins with a coherent product definition rather than contradictory examples. **Entry:** the two source documents and user clarification. **Requirements:** R01–R37.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P00-W01 | Freeze requirement manifest with original-feature checklist, hosting additions and core/future classifications | Every R01–R37 has an owner phase and acceptance suite; original requests remain distinguishable from recommendations |
| P00-W02 | Record public map + approved editors; define publisher/editor/owner permissions | Actor×operation matrix covers create, view, edit, export, publish and revoke |
| P00-W03 | Freeze exact postal, coverage and extensible metadata semantics | Gap/corner/overlap and descriptive-metadata-vs-engine-control meanings are explicit |
| P00-W04 | Define workload tiers, payloads, device profile and source-date expectations | Each performance target names measurement boundary and load |
| P00-W05 | Produce initial ADRs, blocker ledger, task/evidence schema and completion states | Task graph validates; unresolved inputs have defaults and precise affected gates |

**Exit gates:** no ambiguity about audience or road metadata; original routing controls retained separately; original latency numbers distinguished from proposed targets; basic search recommended core and advanced autocomplete/traffic/transit/imagery clearly classified. **Recovery:** revise specifications and record decisions; no runtime state exists to reset.

## P01 — Establish source feasibility and permissions

**Outcome:** a verified source ledger and explicit admission blockers. **Entry:** P00 requirements; ordinary authorised source access. **Requirements:** R02, R03, R07, R20, R27, R31.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P01-W01 | Create source/resource/licence manifest schema and immutable storage convention | Original and transformed objects cannot be confused; required fields validated |
| P01-W02 | Acquire official postal directory/boundary resource and exact metadata/terms | Original bytes/hash obtained, or acquisition remains explicitly blocked; no fabricated pass |
| P01-W03 | Acquire approved coverage/political and administrative data | Product/version/terms and country coverage documented |
| P01-W04 | Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake | Each source has a clear development/production role; free-form editor records need no construction-specific source |
| P01-W05 | Produce feasibility dossier: counts, sample geography, costs and source blockers | Each production dataset passes all four admission gates or is a named launch blocker |

**Exit gates:** acquisition/provenance/rights/QA are independently recorded. Missing official data blocks source admission, not synthetic platform development. **Failure/recovery:** preserve downloads and diagnostics; retry only failed acquisition steps. **External input:** licensed access, exact official resource terms and actual road-project evidence may require the operator.

## P02 — Retire high-risk technology assumptions

**Outcome:** a tested stack and evidence for the difficult interfaces. **Entry:** P00; synthetic fixtures and small permitted samples are sufficient. **Requirements:** R01, R04, R11, R16, R18, R20–R22.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P02-W01 | Resolve dependency versions/digests and local/production architecture matrix | Images start; extension/client/format compatibility passes |
| P02-W02 | Build and render a tiny Planetiler archive through Martin with matching styles | Tiles decode; roads/labels render; asset network stays operator-controlled |
| P02-W03 | Exercise Terra Draw adapter against the pinned MapLibre pair | Polygon, holes, parts, vertex edits, undo, touch and style switching preserve geometry |
| P02-W04 | Test Valhalla routes, matching, matrix and route-edge extraction on fixtures | Endpoint names, coordinate precision, profiles and ordered graph bindings verified |
| P02-W05 | Prove extensible metadata and road-section association on parallel-road/flyover/partial-edge fixtures | Diverse arbitrary records attach only to intended subjects/sections and matched route intervals |
| P02-W06 | Measure postal exact-topology candidates and small representative spatial queries | GEO fixture outcomes exact; no tolerance-created adjacency |
| P02-W07 | Record ADRs, limitations, reproducible commands and version lock | No dependency/engine/editor choice depends solely on the input report's assertions |
| P02-W08 | Prove explicit original routing controls on known alternate-corridor fixtures using the pinned engine | Vehicle/profile rules, polygon exclusions and advertised segment-cost controls act before pathfinding; unsupported required controls stay open, not silently removed |

**Exit gates:** a failed essential editor/graph/control capability triggers a strategy decision before dependent code. Compare another routing engine only if Valhalla fails required quality/feature gates; a broad three-engine benchmark is not mandatory. **Recovery:** isolated disposable experiment volumes only; preserve evidence before cleanup.

## P03 — Build the reproducible engineering foundation

**Outcome:** a fresh checkout supports predictable local development and CI. **Entry:** P00 and sufficient P02 version evidence. **Requirements:** R01, R23–R25.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P03-W01 | Initialise repository, navigation/progress records, formatting and dependency locks | No source documents/large data/secrets overwritten or committed accidentally |
| P03-W02 | Scaffold edge/spatial/routing services, web client and typed OpenAPI contract | Minimal requests validate against the contract; domain boundaries compile |
| P03-W03 | Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract | Fresh environment isolates database/cache; external host/base paths, redirects and certificate-renewal procedure specified |
| P03-W04 | Add forward SQL migrations, service DB roles and deterministic fixture seed | Empty database migrates; repeated fixtures are idempotent; serving role grants are minimal |
| P03-W05 | Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output | Deliberately broken contract/secret fixture fails CI |
| P03-W06 | Implement/document doctor, dev-up/down, migrate, fixtures and validate commands | On a clean workspace doctor reports requirements; dev-down preserves data; destructive reset is explicit |

**Exit gates:** restart preserves user fixtures; missing dataset produces not-ready/unavailable rather than false success; CI tests meaningful behaviour. **Recovery:** backed-up local data and reversible migrations; no automatic volume deletion. Development tools are not assumed present until doctor confirms them.

## P04 — Implement source ingestion and accepted data releases

**Outcome:** repeatable imports that cannot corrupt serving data. **Entry:** P03; P01-admitted sources required for production promotion, synthetic inputs sufficient for pipeline work. **Requirements:** R02, R03, R07, R13, R18, R32.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P04-W01 | Implement acquired-object validation, checksums and release-scoped staging | Wrong hash/format/CRS/oversized input rejected before activation |
| P04-W02 | Import postal directory, boundaries and coverage with provenance | Offices/PINs/parts remain distinct; invalid and missing data reported |
| P04-W03 | Add quality/repair-review workflow, geometry metrics and stratified review report | No invalid official feature silently repaired/published |
| P04-W04 | Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset | Source/config hashes reproducible; stable feature IDs/categories; grade-separated roads never indiscriminately snapped |
| P04-W05 | Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup | Restart after interruption does not duplicate features or damage active data |
| P04-W06 | Produce admitted source release manifests and compatible dataset pointers | Full QA/rights gates pass; missing originals keep affected production gate open |

**Exit gates:** DATA and COV suites; invalid coordinates, mixed CRS, duplicate identifiers, missing files, disk-full and interrupted ingestion tested. **Recovery:** drop only failed inactive staging partition; retain originals and previous release. **Capacity:** record elapsed time, peak RAM, scratch volume and persistent/index size per build.

## P05 — Identity, resource permissions and audit

**Outcome:** public reads and approved-editor writes are enforced consistently. **Entry:** P03. **Requirements:** R14, R23, R29, R30.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P05-W01 | Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals | Combined Java/Go login, logout, expiry, key rotation and privileged authentication work; no tokens in URLs or browser persistent storage |
| P05-W02 | Map verified Java identities to existing Maps ownership, grants and separate publisher permissions | Java identity cannot self-grant Maps authority; viewer, editor A, editor B and publisher matrix passes with current resource grants |
| P05-W03 | Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access | Verified gateway identity and current Maps grants protect every representation; spoofed headers, direct access and expired or revoked machine credentials fail closed |
| P05-W04 | Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits | Java/Go trust and control owners are explicit; mutations audit once; CSRF, replay, origin and payload limits retain safe correlated failures |
| P05-W05 | Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery | Java session or account revocation and current Maps grant revocation deny protected access; private UI clears within the defined bound while public maps remain available |

**Exit gates:** AUTHZ mandatory-deny cases all pass before exposing mutations. **Recovery:** key/session invalidation and least-privilege config rollback; never disable authorisation to recover service. Public browsing can continue if login is unavailable, subject to public-read dependencies.

## P06 — Deliver the first complete self-hosted map slice

**Outcome:** real browser map using owned assets and a tested tile chain. **Entry:** P02, P03 and a small P04 dataset. **Requirements:** R01, R04–R06, R15, R30.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P06-W01 | Implement tile schema/profile and reproducible regional archive build | Representative tiles contain expected layers, IDs and geometry |
| P06-W02 | Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers | Read-only role; public schema/style agreement; correct 200/206/304 and no private catalogue leakage |
| P06-W03 | Bundle streets/dark styles, fonts, glyphs, sprites and attribution | No runtime third-party map/font fetch; required Indian glyph fixtures render |
| P06-W04 | Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities | Independent ACL/filter checks; stable feature references; consent/deny/timeout and ordinary controls work |
| P06-W05 | Add private overlay adapter, revision refresh and style-switch reconstruction | No cross-user cache leak; saved edits update without full basemap rebuild |
| P06-W06 | Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback | HOST/TILE/STYLE/FILTER/MAPCTRL suites pass; authorised second-origin integration uses no app-internal assumptions |

**Exit gates:** public basemap and private overlay boundaries demonstrated; map is usable at low/high zoom without seeding z22. **Recovery:** switch archive/style manifest to prior version; no mutation of active PMTiles bytes. **Evidence:** decoded tile samples, network audit, screenshots and performance traces.

## P07 — Postal topology API and explorer

**Outcome:** trustworthy direct-neighbour results and an explanatory UI. **Entry:** P04 postal release (synthetic for development), P05, P06. **Requirements:** R07–R10.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P07-W01 | Implement code/directory/geometry states and country-qualified APIs | Unknown, geometry unavailable, incomplete and complete-empty states differ |
| P07-W02 | Build exact relationship graph, corner relations and separate quality diagnostics | GEO all fixtures pass; no duplicate/self relation; lengths and symmetry correct |
| P07-W03 | Implement versioned cache/fallback, query bounds and response schemas | Cache loss returns same data; source/release mismatch is rejected |
| P07-W04 | Build select/search/highlight/sidebar neighbour explorer | Edges/corners visually distinguished; accessible list and shared lengths match API |
| P07-W05 | Review actual India sample pairs and establish production acceptance set | No hard-coded Bengaluru list without source evidence; coverage gaps displayed honestly |
| P07-W06 | Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON | Exact edge/corner/overlap/gap; source/ACL/complexity/release checks; no silent geometry downgrade or canonical adjacency mutation |

**Exit gates:** exact synthetic suite and admitted real-source review both required for India acceptance. **Recovery:** activate prior postal+adjacency release together; clear only its version namespace. **Performance:** summary reads exclude bulk neighbour geometry unless explicitly requested.

## P08 — Custom-area studio and secure spatial queries

**Outcome:** approved editors can create and maintain precise owned areas. **Entry:** P05, P06 and editor P02 evidence. **Requirements:** R11–R15, R29, R30.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P08-W01 | Add area/revision/grant schemas and typed name/address/metadata contracts | Private default; owner required; idempotency and bounds validated |
| P08-W02 | Implement server geometry/coverage validation and geodesic metrics | Holes/parts preserved; self-intersection and outside-coverage errors are useful |
| P08-W03 | Implement drawing, edits, undo, import/export and repair preview | Saved canonical geometry round-trips; repair requires explicit acceptance |
| P08-W04 | Add CRUD/history, optimistic concurrency, archive/restore and point queries | Stale ETag cannot overwrite; boundary points follow covers contract |
| P08-W05 | Integrate authorised overlays, read-your-write and permission-aware UI | Reload retains record; revoked/non-owner users cannot inspect geometry or metadata |
| P08-W06 | Run area E2E, mobile/keyboard and complexity/abuse acceptance | Huge/malformed payloads fail before expensive processing; legitimate drafts survive session expiry |

**Exit gates:** AREA, EDITOR and AUTHZ suites; public/private transition fully tested. **Recovery:** append correction revisions and revoke grants; deleted content follows retention policy. **Publication:** own-area publication requires a distinct permission; it is not implicit in create scope.

## P09 — Routing, profiles and directions

**Outcome:** self-hosted route results with explicit geographic/profile quality. **Entry:** P02 routing evidence, P04 graph release, P05 and P06. **Requirements:** R16, R18, R21.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P09-W01 | Build versioned graph artefacts and candidate serving pool | Source/config/engine hashes recorded; status tied to actual graph availability |
| P09-W02 | Implement bounded first-party routing adapter and capability discovery | Only validated modes/options accepted; coordinate conversion and units exact |
| P09-W03 | Implement input/snapped/path coverage and no-route states | A route leaving admitted coverage cannot be returned as supported |
| P09-W04 | Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately | One-way, restrictions, flyovers, carriageways, access and truck dimensions pass corpus |
| P09-W05 | Build route panel, alternatives, instructions, waypoint editing and cancellation | Selected path/instructions correspond; stale requests cannot replace a newer result |
| P09-W06 | Run reviewed India route corpus and short/long/dense/unreachable measurements | Mandatory legality failures zero; engine errors distinguished from genuine no-route |

**Exit gates:** ROUTE corpus and MATCH basics; profiles not validated remain unavailable, never silently map to car routing. ETA is explicitly a static-model estimate without a traffic feed. **Recovery:** revert candidate graph pool; in-flight route/trace remain pinned. The baseline does not promise legal or physical road safety from incomplete source tags.

## P10 — Extensible metadata, road subjects and saved routes

**Outcome:** arbitrary approved-editor metadata can be attached to precise subjects and retrieved on the map or a traversing route. **Entry:** P05 permissions, P09 and P02 binding proof. **Requirements:** R17–R20, R29, R37.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P10-W01 | Implement subject/metadata-record/revision and optional template contracts | Untemplated arbitrary JSON and typed template fields both work; no contractor-only mandatory fields |
| P10-W02 | Implement road/section selection, point/interval scopes and graph-release bindings | Direction/carriageway/partial-edge scope preserved; ambiguous matching requires review |
| P10-W03 | Implement editor forms, optional schema builder, history, effective dates and publication | New custom fields need no DB migration; invalid types/oversize rejected; prior values retained |
| P10-W04 | Implement saved-route identity, immutable path revisions and path-specific annotations | Same endpoints/different paths remain distinct; reversed/recalculated paths do not inherit invalid annotations |
| P10-W05 | Enrich route/map responses with permitted matching metadata and generic inspection UI | Record IDs/intervals deduplicated; private/unpublished data never leaks; custom fields do not change path/ETA |
| P10-W06 | Add correction/revocation, graph rebinding and metadata import/export tests | Road split/merge/deletion is reviewed; withdrawn records disappear from new responses/cache |
| P10-W07 | Integrate typed authorised routing controls, approval/withdrawal and graph/time/profile-scoped compilation | Approved controls affect pathfinding as advertised; descriptive fields remain data; route/cache exposes control revision and never ignores unsupported required rules |

**Exit gates:** META, ROAD, SAVED, POLICY and AUTHZ suites. Test construction fields as one example, alongside unrelated inspection, local-name and arbitrary custom records. Test point, segment, whole-route and area scope; do not transform whole-route notes into road-wide facts. **Recovery:** immutable corrections/withdrawal; retain historical record identity and quarantine ambiguous graph rebindings. **Data dependency:** real metadata is not required for engineering, but actual populated coverage cannot be claimed from fixture records.

## P11 — Core location search, geocoding and POI discovery

**Outcome:** first-party basic search/geocoding and owned POI exploration. **Entry:** P01 admitted OSM/search inputs and P03–P05. Basic location search is recommended core after the completeness audit; advanced general autocomplete remains separately gated. **Requirements:** R28, R30, R35.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P11-W01 | Build separately managed local geocoder/index release | No public Nominatim production dependency; import/update/recovery recorded |
| P11-W02 | Implement coordinate/PIN/content/place/address dispatch, feature details and bounded category/nearby POI discovery | Deterministic exact parsing; ACL/source/coverage checks; owned indexed POI results bounded and paginated |
| P11-W03 | Add coverage enforcement, language preferences and source/confidence labels | No unsupported geography admitted; reverse result does not claim exact verified address |
| P11-W04 | Build reviewed multilingual/typo/address corpus and tune relevance | Agreed recall/MRR targets pass by geography and language, not only aggregate |
| P11-W05 | Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately | Core submit search/forward/reverse and PIN/name suggestions pass; no advanced prefix claim without suitable local index/corpus |

**Exit gates:** SEARCH and POI corpora. A self-hosted geocoder is not automatically a strong prefix/autocomplete product or an exhaustive POI index. Basic search remains core if an advanced index is deferred. The public Nominatim service is not a substitute. **Recovery:** previous compatible search/POI release; route-by-coordinate and PIN lookup remain independently available.

## P12 — Complete workflows, terrain and bounded advanced features

**Outcome:** coherent core workflows across devices. **Entry:** P07–P11; admitted DEM for terrain. **Requirements:** R05, R06, R10–R21, R28, R30, R33–R36.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P12-W01 | Complete search/POI/PIN/area/metadata/saved-route workflows and safe map-view links | Selection and view round-trip through reload/style swap; links carry no credentials/private payloads |
| P12-W02 | Add admitted terrain/hillshade assets and honest imagery capability state | Terrain shows real DEM-derived content; satellite unavailable state has no broken network loop |
| P12-W03 | Expose bounded matrix, isochrone, matching, stop ordering and data-gated route elevation profiles | Limits/units/coverage/unreachable and elevation source/datum/sample/no-data states explicit; no fleet optimisation, false precision or terrain-as-profile substitution |
| P12-W04 | Implement source/layer/style catalogue, candidate preview, admission/publish/revert and job/rebinding review | Authorised lifecycle only; source rights/health/zoom/bounds visible; rejected or private candidates never become public |
| P12-W05 | Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility | Textual/non-colour feedback; permission-denied location, high-DPR, resize/orientation and context-loss recovery tested |
| P12-W06 | Run full vertical E2E with real service dependencies and reviewed fixtures | No mock-only capability counted; public and editor workflows pass after restarts |

**Exit gates:** end-to-end journeys, ADV and STYLE/accessibility gates. **Limits proposed:** synchronous matrix up to 25×25, trace up to 5,000 points under strict time budget, simple stop ordering up to 10 stops initially; tune downward/upward only through measured ADRs. Large fleet constraints, GTFS transit, live traffic and native navigation remain separate.

**Coverage caveat:** matrix/isochrone outputs need their own coverage proof. Checking only matrix endpoints or clipping an isochrone picture does not prove paths stayed inside coverage. Use a product-admitted graph, inspect supported returned paths, or restrict the feature until the invariant is provable. Do not advertise covered-only analysis based on a visual mask.

## P13 — Data publication, upgrades and rollback

**Outcome:** safe routine updates and reversible releases. **Entry:** stable domain/artefact contracts. **Requirements:** R03, R18, R23–R25, R32.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P13-W01 | Implement compatible release-set manifest and atomic active pointer | Mixed incompatible postal/adjacency/graph/style combinations cannot activate |
| P13-W02 | Automate candidate builds, QA, freshness checks and source-change reports | Failed/new malformed source never replaces known-good data |
| P13-W03 | Implement blue/green graph/tile/search pools and client release pinning | In-flight requests and old browser sessions remain on compatible assets |
| P13-W04 | Implement section/path rebinding and review queue for graph upgrades | Changed geometry does not silently move metadata; record availability explicit |
| P13-W05 | Add expand/migrate/contract database upgrade and application rollback tests | Old/new application overlap safe; user data retained through data rollback |
| P13-W06 | Execute update, bad-release rejection and rollback drill | Actual timings/artifact IDs captured; old assets retained for tested recovery window |

**Exit gates:** RELEASE suite with source changes, graph-ID changes, half-finished publication and old-client access. **Recovery:** switch compatible manifest/pool; never revert user content to undo an OSM update. **Cadence:** run proposals in Document 03 only after real duration/cost measurements.

## P14 — Capacity and performance hardening

**Outcome:** rated capacity supported by evidence under representative data and failures. **Entry:** actual India-sized datasets and complete mandatory workflows. **Requirements:** R09, R22–R24.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P14-W01 | Freeze benchmark environment, request corpus, mixture and data/version metadata | Results reproducible; server and network-inclusive latencies separate |
| P14-W02 | Run warm/cold/hotspot tests and query-plan/memory profiling | Serving database/engine pool limits visible; no unbounded connection growth |
| P14-W03 | Run rated-load, step-stress, recovery and eight-hour soak | Error/latency budgets pass; backpressure/429 recover cleanly; memory/disk do not drift; final accepted runs match the post-tuning code/config/data/workload context |
| P14-W04 | Tune indexes, tile generalisation, caches and bounded batch metadata fetch | Same GEO/AUTHZ/META/ROUTE results before and after optimisation |
| P14-W05 | Measure real browser viewport/panning/editing across agreed devices/networks | Frame time, long tasks, memory and usable-view targets recorded; revalidate affected client measurements after final renderer/style/data/config changes |
| P14-W06 | Establish capacity envelope, autoscale/rate limits and measured regional cost model | Published load rating justified; no fixed all-India RAM/cost assertion without build sizes; server and client proof names the final release and rejects stale affected evidence |

**Exit gates:** PERF budgets and zero invariant regressions; failed stretch goals recorded rather than falsified. **Recovery:** revert optimisation or scale changes with previous known-good config; avoid destructive tuning. A 60-second smoke run is not a soak or availability measurement.

## P15 — Security, resilience and India launch acceptance

**Outcome:** a concrete production-readiness dossier and a go/no-go decision. **Entry:** mandatory core requirements and P13/P14 evidence. **Requirements:** all core requirements, especially R03, R14, R20, R23, R24, R30, R32.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P15-W01 | Complete threat model, dependency review and API/upload/cache penetration scenarios | No unresolved mandatory critical/high security issue; exceptions explicitly owned |
| P15-W02 | Exercise encrypted backups, PITR and environment/region restore | Restore from actual backup; measured user-state RPO/RTO; integrity and ACL checks pass |
| P15-W03 | Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills | Truthful degradation; no lost acknowledged write/leak; certificate renewal/alerts and redirect/base-path correctness demonstrated |
| P15-W04 | Complete source/licence, privacy, metadata-publication and geographic acceptance | Operator-specific review complete; unsupported source/geography visibly excluded |
| P15-W05 | Produce requirement-to-test-to-evidence dossier and rehearse incident runbooks | Every mandatory R has traceable passing result; designated owner can operate recovery |
| P15-W06 | Prepare production plan, canary, rollback triggers and go-live decision | Concrete release artefacts reviewable; deployment authority and real environment supplied before launch |
| P15-W07 | Audit every original requested feature and clarification against contracts, work packages and stored evidence | No source feature silently dropped or declared complete from a plan; proposed semantic/performance changes and future activations explicitly identified |

**Exit gates:** staging and deployment readiness are separate from actual production validation. After authorised launch, canary and ongoing telemetry establish production behaviour. **Recovery:** published rollback plan exercised before traffic; stop promotion if permissions/data/backup gates fail. Independent legal/security acceptance may be externally dependent; engineering continues on unaffected work.

## P16 — Future-country onboarding proof

**Outcome:** reusable contracts tested beyond Indian naming assumptions. **Entry:** stable core, no requirement to ingest the planet. **Requirements:** R02, R26.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P16-W01 | Add synthetic second-country codes, coverage and source strategy | Alphanumeric/leading-zero postal formats and same code in two countries remain distinct |
| P16-W02 | Test antimeridian/high-latitude, languages, units and cross-border policy | Core APIs do not assume India bbox, six digits or one country per route |
| P16-W03 | Rehearse isolated country import/build/release with quotas | Country failure cannot corrupt India release; graph format/release compatibility validated |
| P16-W04 | Produce real-country onboarding and planetary capacity plan | Source rights and measurements precede real expansion; no “bbox-only” scalability claim |

**Exit gates:** contract proof may be completed before India launch; real geographic expansion remains separately activated. **Recovery:** disable/revert only the new country release.

## P17 — Satellite/hybrid imagery extension

**Outcome:** lawful, technically complete imagery when separately commissioned. **Entry:** imagery product rights, budget, data and serving policy. **Requirements:** R05, R27.

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P17-W01 | Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms | Exact selected product rights established; no guessed provider permissions |
| P17-W02 | Generate/validate raster archive or approved COG-serving path | CRS/resampling/no-data/zoom/bounds correct; storage/egress measured |
| P17-W03 | Integrate satellite/hybrid styles and compatible road/label overlays | No missing attribution; source dates/resolution and unavailable coverage visible |
| P17-W04 | Run visual/performance/cost/residency and rollback acceptance | Explicit activation gate passes; arbitrary mounted file cannot enable production imagery |

**Exit gates:** IMAGE suite and operator activation decision. **Recovery:** revert imagery manifest while streets/terrain/routing remain usable. “Pre-wired toggle” alone is readiness for an extension, not a working imagery product.

## Folder ownership and final-proof sequencing

P00–P17 remain milestones, not folder boundaries. The [implementation-unit index](../../phased-plan/README.md) assigns all 104 work packages exactly once. P14-W04 tuning precedes P14-W03 final rated/soak acceptance; P14-W05 and P14-W06 require affected client/server measurements to match the final code, config, data, renderer and workload. Earlier evidence remains retained but cannot certify changed inputs.
