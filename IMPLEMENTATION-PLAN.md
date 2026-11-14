# Self-hosted maps platform — implementation plan

**Current integration workflow — 14 November 2026:** [Maps cross-repository integration branches](docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md). Implement and test required identity, gateway, shared-library and Food Delivery UI changes as each procedure needs them. Hand tested commits to the Java agent through review PRs.

**Current architecture amendment — 27 October 2026:** [Reuse existing Java IdentityService and ApiGateway](docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md). Duplicate account/provider/token/gateway construction is removed; remaining identity work is integration plus Maps permissions and combined acceptance. Historical evidence is retained. The maps-first runtime schedule and separate supplemental scope remain unchanged.

**Execution amendment — 20 October 2026:** [Maps first; login and sessions last](docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
Core maps implementation takes priority. Run affected identity/session and
product permission work alongside a procedure when its exact criteria require it.
The stable milestone numbers below identify scope, not the current schedule.


**Revision:** 1.6, 20 October 2026 (Asia/Kolkata), updated for the user’s maps-first execution order.  
**State:** implementation in progress; P00 contract deliverables locally verified. See [live progress](PROGRESS.md).  
**Primary brief:** [Self-Hosted Maps Server Prompt.md](<Self-Hosted Maps Server Prompt.md>).  
**Additional context:** [maps-deep-research-report.md](maps-deep-research-report.md).

The intended product is an operator-controlled mapping platform: an India basemap, postal boundaries and direct-border neighbour exploration, turn-by-turn routing, authorised custom-area editing, and durable route metadata. The operator controls data ingestion, spatial storage, tiles, routing graphs, application state and deployment. The design should accommodate other countries and licensed imagery later.

The broad architecture is feasible. The highest-risk assumptions concern the actual postal data, the meaning of direct adjacency, private-tile authorisation, graph-version stability, and reliably attaching metadata to its intended geographic subject. Those are early engineering gates, rather than problems to discover after building the full interface.

**Confirmed product decisions:** the first release is a public map with approved editors. Metadata is extensible: construction responsibility is one example, not a restriction. Editors can add arbitrary descriptive fields to roads/road sections, saved routes and custom areas. The baseline includes scoped metadata records and route enrichment; custom field names do not automatically change routing costs. Explicitly configured and authorised routing controls described in the original file remain a separate capability under R37; they were not cancelled by your metadata example.

This package turns the brief into an implementation sequence with explicit contracts, acceptance evidence, rollback expectations and external dependencies. It does not adopt claims of zero degradation, universal sub-millisecond responses, or a production-ready system based on container health checks.

## Reading order

Start with the [phased-plan index](phased-plan/README.md) for the requested folder layout. Each of the 35 feature/work folders has `plan.md`, `checklist.md` and `validation.md`. The 18 stable phases remain delivery milestones. Each owning folder’s `mistakes_and_improvements.md` is created only after actual phase implementation completes. The documents below provide shared architecture and source evidence across owners and milestones. The [research supplement](research-report-supplemental-plan/README.md) remains a separate plan with 15 feature folders under six categories.

| Document | What it resolves |
|---|---|
| [01 — Source review](docs/implementation-plan/01-SOURCE-REVIEW.md) | Detailed interpretation, contradictions, unsafe examples, missing referenced artefacts and requirement traceability |
| [02 — Architecture and contracts](docs/implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md) | Component boundaries, schemas, APIs, identity, resource permissions, caches and frontend design |
| [03 — Data and geospatial engineering](docs/implementation-plan/03-DATA-AND-GEOSPATIAL.md) | Source acquisition, topology, coverage, tile production, routing graphs and release compatibility |
| [04 — Delivery phases](docs/implementation-plan/04-DELIVERY-PHASES.md) | Dependency-ordered implementation work, outputs, validation and exit gates for each phase |
| [05 — Verification and operations](docs/implementation-plan/05-VERIFICATION-AND-OPERATIONS.md) | Proposed workloads and SLOs, fixture suites, E2E, security, observability, recovery and launch evidence |
| [06 — Decisions, risks and estimates](docs/implementation-plan/06-DECISIONS-RISKS-ESTIMATES.md) | Open choices, recommended defaults, feasibility experiments, effort and cost methodology |
| [07 — Evidence and references](docs/implementation-plan/07-EVIDENCE-AND-REFERENCES.md) | What was inspected, official references, source hashes, limitations and checked planning invariants |
| [08 — Primary feature coverage audit](docs/implementation-plan/08-MAP-HOSTING-COVERAGE-AUDIT.md) | Feature-by-feature hosting coverage, gaps corrected, core search/POI/client/admin contracts and explicit extensions |
| [09 — Your requested-feature checklist](docs/implementation-plan/09-REQUESTED-FEATURE-CHECKLIST.md) | Direct mapping from the original file and your clarifications to work packages, tests and any proposed corrections |
| [10 — Flow diagrams](docs/implementation-plan/10-FLOW-DIAGRAMS.md) | Phase flows, trust boundaries, atomic writes, controls, release rollback and lessons lifecycle |
| [11 — Detailed test strategy](docs/implementation-plan/11-TEST-STRATEGY-AND-FIXTURES.md) | Independent fixture oracles, input partitions, security/concurrency boundaries and execution evidence |
| [12 — Final crosscheck](docs/implementation-plan/12-FINAL-CROSSCHECK.md) | Omissions corrected, final coverage, unresolved external gates and reproducible planning checks |
| [13 — Maps-first execution](docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md) | Core maps implementation first; login/session work and protected integration at the end |
| [Scenario coverage and procedures](docs/implementation-plan/TEST-SCENARIO-COVERAGE.md) | All R/U/work-package mappings and detailed cross-service test scenarios |
| [Plan tracker](docs/implementation-plan/PLAN-TRACKER.json) | Machine-readable proposed work packages, dependencies, requirements and evidence targets |

## Scope and authority

The user has now authorised implementing the main plan phase by phase. Current execution and actual evidence are recorded separately from the stable planning procedures. The embedded prompt's instructions to initialise Git, provision containers, create agent rules, execute six phases, spawn evaluators and commit changes are proposed execution procedures inside a source document. They were evaluated as source material. They do not independently authorise optional supplement activation, external messaging, paid provisioning or production deployment.

The workspace initially contained only the two Markdown documents. It had no Git repository, source tree, migrations, tests, datasets or running application established by this inspection. The companion report names a downloadable ZIP and 26 specification artefacts, but those artefacts are not present here; its `sandbox:/mnt/data/...` links are not local workspace files. This plan does not assume their contents exist or have been verified.

No source documents were modified. No application services, cloud resources, accounts, deployments or external publications were created while preparing this plan.

## Release profiles

| Profile | Included | Completion meaning |
|---|---|---|
| **Recommended complete core product** | Self-hosted streets/dark/terrain views; map controls and safe view links; filters and POI details/discovery; place/address search and forward/reverse geocoding; PIN boundaries and exact neighbours; routing/directions; custom polygons; saved routes; arbitrary scoped metadata; hosting-client contracts; administration; security and production operations | Original core plus the explicitly documented hosting-audit recommendations have passing evidence or an accepted scope amendment |
| **Additional product expansion** | General high-quality prefix autocomplete, richer sharing, user self-service, advanced navigation, larger matrices/optimisation and additional localisation | Separate additions; not silently presented as user-confirmed requirements |
| **Later geographic/data extensions** | Additional countries, live traffic, GTFS transit, satellite/hybrid imagery and advanced 3D terrain | Feature-specific data, rights, quality and capacity gates must pass before activation |

Core includes basic bounded matrix, isochrone, map-matching and stop-order capabilities because the brief describes them. Revision 1.1 recommends core basic search/geocoding and explicit hosting/controls/POI/admin contracts after the user's completeness question; those additions are recommendations, distinct from the confirmed audience and metadata decisions. A fleet optimiser, native navigation app, live traffic product and pan-India transit system are separate projects. Satellite readiness means a tested extension contract and an honest unavailable state, followed by a real licensed-imagery activation gate.

## Recommended starting architecture

Use MapLibre with TypeScript/React for the browser, Martin for public tile delivery, PostgreSQL/PostGIS for domain state and exact spatial queries, Valhalla for routing, a Redis-compatible disposable cache, and Go for a small number of application services. Use an established OIDC provider rather than building password recovery, MFA and session security into the maps project.

Use a reproducible tile builder such as Planetiler for the basemap and retain Martin's dynamic SQL path for suitable public overlays. `martin-cp` copies tiles from sources; a cartographic layer schema, generalisation profile, fonts, sprites and styles still need to be built. Public archives and private editable content follow different delivery and cache policies. PMTiles is a read-only archive format suited to immutable releases. [PMTiles documentation](https://docs.protomaps.com/pmtiles/)

Keep three first-party deployable services initially: an edge/BFF API, a spatial API, and a routing API. Each contains focused domain modules and owns its write paths. External engines, build workers and identity remain separate processes. This preserves the brief's service separation without requiring a service mesh or a different database engine for every domain.

Exact library versions, container digests and database-extension pairs must be resolved and tested in Phase P02. Version strings from the two input documents are candidate inputs, not a validated dependency lock.

## Decisions that most affect delivery

1. **Canonical neighbours:** shared line segment, no interior overlap, positive geodesic shared-border length. Corner contacts are separately queryable. Near contacts remain data-quality diagnostics. The original 3 m fallback is retained as a proposed diagnostic feature, not silently used to manufacture direct-border relationships.
2. **Private content:** private by default; authenticated ownership/grants checked on every data path, including tiles, search, exports and caches. `?role=admin` never grants access.
3. **Route identity:** durable route IDs and immutable path revisions; engine edge IDs are bound to a graph release. Annotation display and route-cost policy are separate capabilities.
4. **Extensible metadata and routing controls:** combine arbitrary bounded custom fields with explicit scope, visibility and history. Contractor/project fields are an example template. Graph associations cannot silently move records to different roads. Explicit routing controls use separately validated typed rules; an upstream extension/fork is considered only if required controls fail the pinned-engine experiment.
5. **Data releases:** preserve original bytes; validate in staging; publish compatible immutable artefacts; switch an active manifest atomically; retain a known-good rollback set.
6. **Coverage:** use a versioned coverage polygon and explicit dataset completeness. A bounding box and a `country_iso` column help selection but do not establish geographic correctness or global readiness.

These are recommended planning decisions. Material deviations from the source brief are recorded in Document 01 and the decision register; they are not hidden implementation changes.

## Delivery map

| Phase | Principal outcome | Main dependency |
|---|---|---|
| P00 | Requirement IDs, scope, geographic semantics and workload assumptions | This planning package |
| P01 | Source feasibility and rights ledger | Official-source access |
| P02 | Engine, editor, tile and road-binding experiments; dependency lock | Small source samples/synthetic fixtures |
| P03 | Reproducible repository/platform foundation | P00 and sufficient P02 evidence |
| P04 | Versioned data ingestion and quality pipeline | P01, P03 |
| P06 | First usable self-hosted map and tile pipeline | P02, P03, sample P04 |
| P07 | Postal topology API and neighbour explorer | Postal P04 and P06; current identity where protected |
| P08 | Custom-area editing, metadata and revisions | P06 and geometry/schema prerequisites; current identity where protected |
| P09 | Validated routing, profiles and instructions | Routing P04 and P06; current identity where protected |
| P10 | Extensible road/route metadata, route enrichment, saved paths and graph rebinding | P09 and road-binding experiment |
| P11 | Core location search, geocoding and POI discovery; advanced autocomplete separately gated | P04 search inputs and postal identity; current identity for private content |
| P12 | Complete workflows, terrain and bounded advanced routing | P07–P11 |
| P13 | Automated release/update/migration and rollback procedures | Stable P04–P12 contracts |
| P05 | Identity, login/sessions and product permission integration | Exact affected procedure and work-package dependencies; retained P03/P05 engineering evidence |
| P14 | Capacity, browser performance and failure behaviour | Representative India data and P13 |
| P15 | Security, recovery, India acceptance and production decision | Mandatory P00–P14 evidence |
| P16 | Country onboarding proof and later scale expansion | Stable core architecture |
| P17 | Licensed satellite/hybrid extension | Separate imagery source/rights decision |

Phases are dependency milestones, not a requirement to finish every subtask before starting independent work. The first visible map should appear during P06 using a small admitted development extract. It should not wait for all-India ingestion, routing metadata or production infrastructure. Security foundations precede exposed user mutations.

## Current maps implementation increment

The current increment delivers a versioned basemap from a tiny owned extract, served and rendered with operator-controlled assets. Continue through postal exploration, routing, search, areas and metadata using the maps-first schedule. Private-area isolation and login/session product journeys follow after core maps implementation. This is engineering progress, not India-data acceptance.

The ordered work is:

1. Reuse the verified scope, technology, foundation and source-preparation evidence; keep remaining source and device gates explicit.
2. Implement P06-W01 regional archive/schema, then P06-W02 hosting and P06-W03 local styles/assets.
3. Implement P06-W04 map shell/controls/inspection and the independent public client slice.
4. Finish core postal, routing, search/POI, area, metadata/saved-route and remaining maps capabilities by the scoped implementation dependencies.
5. Verify the maps API/native/browser journeys and affected regressions with tiny owned fixtures.
6. After maps implementation, finish login/sessions, protected overlays and permission/product integration.
7. Run complete authenticated, vertical, capacity, security, recovery and source/launch acceptance, preserving all evidence.

Do not start by importing the whole planet, rasterising zoom 22, deploying Kubernetes, or copying the brief's SQL unchanged. The early increment must retire the risks that could otherwise force those systems to be rebuilt.

## Completion and evidence

The plan distinguishes **planned**, **implemented**, **locally verified**, **India-data accepted**, **staging accepted**, and **production validated**. Implementation is in progress; recorded states and evidence are in [PROGRESS.md](PROGRESS.md) and `execution/STATE.json`. This amendment changes scheduling, not completed-work or scenario results.

A work package is complete only when its deliverable exists, relevant tests pass, evidence identifies exact code/data/tool versions, and any resulting limitation is recorded. A health endpoint, HTTP 200, tile byte count or a green screenshot is insufficient proof of geographic, access-control or route correctness.

Revision 1.3 includes 104 work packages (96 core, 8 future), 545 individually identified planned scenarios, 59 catalogued flow diagrams and 11 retained validation flows. Execution is organised into 35 feature/work folders, with the 18 stable phases retained as milestones. All 37 requirements and 52 requested-feature items have specific scenario mappings. These counts describe the plan; current executed evidence is recorded separately in the progress and execution records. Read the final crosscheck for the concrete gaps corrected and remaining feasibility/source gates.

The most material remaining inputs are official postal/coverage files and terms, real metadata examples and publication preferences, and deployment workload/budget. Their absence does not prevent detailed planning or synthetic local engineering. It does prevent claims that the final India product is accepted or ready to launch.
