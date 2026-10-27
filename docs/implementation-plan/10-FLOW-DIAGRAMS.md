# Intended flows and cross-component contracts

**State:** planning only. 24 preserved milestone/global flows and 35 implementation-owner flows. Charts specify intended behaviour; syntax checking does not validate runtime or visual layout.

### FD-P00 — Requirements and scope admission

```mermaid
flowchart TD
    A["Read original file and user clarifications"] --> B["Map every requested item to stable requirement IDs"]
    B --> C{"Ambiguity or source contradiction?"}
    C -->|Yes| D["Record proposed correction and affected gate"]
    D --> E["Adopt explicit scope and acceptance contract"]
    C -->|No| E
    E --> F["Define workload, permissions and test oracles"]
    F --> G["Validate traceability and dependencies"]
    G --> H["Implementation-ready work packages; no runtime claims"]
```

- Keep user-confirmed choices separate from recommendations and source corrections; a plan is not implemented evidence.

### FD-P01 — Source feasibility and admission

```mermaid
flowchart TD
    A["Find publisher resource and exact terms"] --> B{"Authorised acquisition succeeds?"}
    B -->|No| C["Record acquisition blocker; continue synthetic engineering"]
    B -->|Yes| D["Preserve original bytes, metadata and hash"]
    D --> E["Check authority, permission and technical sample"]
    E --> F{"All required source gates pass?"}
    F -->|No| G["Quarantine or keep production admission blocked"]
    F -->|Yes| H["Admit versioned source for its declared role"]
```

- A download, official announcement or licence assumption alone cannot establish a production-admitted dataset.

### FD-P02 — Technology feasibility before architecture lock

```mermaid
flowchart TD
    A["Resolve pinned versions and architectures"] --> B["Run tile, editor, graph and topology fixtures"]
    B --> C["Prove road binding and explicit routing controls"]
    C --> D{"Required capability and correctness pass?"}
    D -->|No| E["Capture failure; choose adapter or explicit feasibility decision"]
    E --> B
    D -->|Yes| F["Record resource measurements and limitations"]
    F --> G["Complete W08 controls proof before W07 final lock"]
```

- No dependency is accepted solely because an example uses it; unsupported required controls remain an open gate.

### FD-P03 — Non-destructive engineering bootstrap

```mermaid
flowchart TD
    A["Inspect workspace and preserve existing state"] --> B["Doctor validates tools and environment"]
    B --> C{"Prerequisites available?"}
    C -->|No| D["Report exact missing dependency; preserve state"]
    C -->|Yes| E["Start isolated services and least-privilege roles"]
    E --> F["Apply compatible migrations and idempotent fixtures"]
    F --> G["Exercise CI, contracts and secret checks"]
    G --> H["Restart and verify persistence; record bootstrap evidence"]
```

- Developer commands and CI are mandatory final-acceptance ancestors; failed setup never automatically deletes volumes.

### FD-P04 — Ingest without changing active data

```mermaid
flowchart TD
    A["Immutable admitted source"] --> B["Parse under byte, time and resource limits"]
    B --> C["Load release-scoped staging"]
    C --> D["Validate IDs, CRS, topology, rights and completeness"]
    D --> E{"Quality accepted?"}
    E -->|No| F["Quarantine; preserve originals and active release"]
    E -->|Yes| G["Build canonical data and display/search/graph inputs"]
    G --> H["Checkpoint and publish compatible candidate manifest"]
```

- Retries are idempotent and operate on inactive staging; display repair or simplification cannot replace canonical meaning.

### FD-P05 — Identity and resource authorisation

```mermaid
flowchart TD
    A["Incoming API, tile, search, export or job request"] --> B{"Public-safe operation?"}
    B -->|Yes| C["Apply public quota and safe projection"]
    B -->|No| D["Validate session or scoped machine credential"]
    D --> E{"Scope, ownership and current grant allow action?"}
    E -->|No| F["Deny without private existence or data leakage"]
    E -->|Yes| G["Execute under least-privilege service role"]
    C --> H["Return scoped response; record redacted telemetry"]
    G --> H
```

- Browser keys and role query parameters never grant private access; revocation is checked before returning data.

### FD-P06 — Public hosting and private overlay paths

```mermaid
flowchart TD
    A["Browser or independent client"] --> B["Fetch versioned style and source metadata"]
    B --> C["Load operator-hosted glyphs and sprites"]
    C --> D{"Requested content visibility?"}
    D -->|Public| E["Martin: immutable archive or public dynamic MVT"]
    D -->|Private| F["Authenticated spatial API: current resource grants"]
    E --> G["Correct encoding, range, CORS and cache contract"]
    F --> H["Private no-store projection and revision refresh"]
    G --> I["Render with controls, filters and honest coverage"]
    H --> I
```

- Do not merge private records into public composite caches; schema, bounds and max zoom must match the style.

### FD-P07 — Exact postal relations and bounded diagnostics

```mermaid
flowchart TD
    A["Canonical valid postal polygons or bounded authorised query"] --> B{"Interiors overlap?"}
    B -->|Yes| C["Overlap defect; never an exact neighbour"]
    B -->|No| D{"Common lineal boundary has positive length?"}
    D -->|Yes| E["Edge neighbour; geodesic shared length"]
    D -->|No| F{"Boundary point contact?"}
    F -->|Yes| G["Corner contact; separate from default neighbours"]
    F -->|No| H["Disjoint or gap; optional separate metric proximity finding"]
    E --> I["Version-pinned summary or requested inline GeoJSON"]
    G --> I
    H --> I
```

- Ad-hoc queries cannot mutate canonical adjacency. A gap is not a neighbour; explicit geometry requests cannot be silently downgraded.

### FD-P08 — Area edit, validation and overlay refresh

```mermaid
flowchart TD
    A["Approved editor draws or imports draft"] --> B["Client preview, area and metadata form"]
    B --> C["Server: authorisation, limits, topology and coverage"]
    C --> D{"Valid intended geometry?"}
    D -->|No| E["Return diagnostics or explicit repair preview"]
    E --> B
    D -->|Yes| F["Check current grant, revision and idempotency; commit area, audit and outbox"]
    F --> G["Show committed authorised geometry"]
    G --> H["Refresh private overlay by revision; deduplicate events"]
```

- Server validation is authoritative; null fields, stale edits and private access retain explicit semantics.

### FD-P09 — Route request admission and legal path selection

```mermaid
flowchart TD
    A["Locations, ordered waypoints and selected profile"] --> B["Validate limits, coverage, time and snapping"]
    B --> C["Pin graph and supported profile/control context"]
    C --> D["Valhalla pathfinding with hard legality constraints"]
    D --> E{"Legal reachable path within supported coverage?"}
    E -->|No| F["Typed no-route, coverage or dependency state"]
    E -->|Yes| G["Validate full path and derive matching instructions/metrics"]
    G --> H["Return versioned result; cancel stale UI requests"]
```

- No unsupported profile silently becomes car routing; endpoint checks alone do not establish whole-path coverage.

### FD-P10 — Descriptive metadata versus explicit controls

```mermaid
flowchart TD
    A["Approved editor input"] --> B{"Record type?"}
    B -->|Descriptive metadata| C["Bind subject, revision, direction and interval"]
    C --> D["Validate arbitrary fields, ACL, history and publication"]
    D --> E["Enrich permitted matching route intervals after calculation"]
    B -->|Explicit routing control| F["Validate typed rule and obtain separate approval"]
    F --> G["Resolve legality, conflicts, effective time and graph version"]
    G --> H["Compile supported controls before pathfinding"]
    H --> I["Return pinned control revision or explicit unsupported/conflict error"]
```

- Ordinary attributes remain data. Preferences never override hard road legality, and graph rebuilds cannot silently move records.

### FD-P11 — Search dispatch and POI discovery

```mermaid
flowchart TD
    A["Query, clicked point or POI category"] --> B{"Query class?"}
    B -->|PIN or coordinates| C["Deterministic first-party parser and postal lookup"]
    B -->|Address or place| D["Local forward or reverse geocoder"]
    B -->|POI category or nearby| E["Bounded indexed owned POI query"]
    B -->|Private content| F["Authorised first-party name search"]
    C --> G["Coverage, permissions, provenance and bounded result projection"]
    D --> G
    E --> G
    F --> G
    G --> H["Select result or route endpoint; discard stale responses"]
```

- Basic search is distinct from separately tested advanced autocomplete; reverse results do not prove a legal street address.

### FD-P12 — Complete workflows and guarded advanced features

```mermaid
flowchart TD
    A["Public or approved-editor map workflow"] --> B["Search, select, inspect, edit or route"]
    B --> C{"Additional capability requested?"}
    C -->|Terrain or elevation profile| D["Require admitted DEM and honest units/no-data"]
    C -->|Matrix, match, isochrone or stop order| E["Validate quotas, algorithm limits and coverage proof"]
    C -->|Layer administration| F["Authorised candidate preview and admission"]
    D --> G["Browser/mobile/accessibility and E2E verification"]
    E --> G
    F --> G
    C -->|Ordinary workflow| G
    G --> H["Core journey evidence; unavailable extensions stay explicit"]
```

- Terrain visuals are not route-height profiles; clipped isochrone output alone cannot prove path coverage.

### FD-P13 — Compatible release activation and rollback

```mermaid
flowchart TD
    A["New source, graph, style, search or control candidate"] --> B["Build immutable artefacts and validate manifest"]
    B --> C["Rebind section/path/control references and review ambiguity"]
    C --> D{"Compatibility and acceptance pass?"}
    D -->|No| E["Reject candidate; retain known-good active release"]
    D -->|Yes| F["Compare-and-swap active manifest and serving pools"]
    F --> G["Pin in-flight requests and preserve old browser assets"]
    G --> H{"Operational regression?"}
    H -->|Yes| I["Revert compatible manifest/pools; retain user state"]
    H -->|No| J["Retain evidence and required rollback sets"]
```

- Source rollback never rolls back user-created rows; multiple publishers cannot switch the same revision unnoticed.

### FD-P14 — Rated capacity and regression-safe optimisation

```mermaid
flowchart TD
    A["Freeze corpus, versions, hardware and arrival-rate mixture"] --> B["Warm, cold, hotspot and independent service tests"]
    B --> C["Rated load, step stress, recovery and long soak"]
    C --> D["Record latency, errors, resource growth and omitted work"]
    D --> E{"Correctness, privacy and performance pass?"}
    E -->|No| F["Locate bottleneck; tune or revise capacity explicitly"]
    F --> B
    E -->|Yes| G["Real browser/device verification and measured cost envelope"]
```

- Do not improve performance by dropping features, illegal routes, failed requests or privacy checks.

### FD-P15 — Final acceptance cannot skip core gates

```mermaid
flowchart TD
    A["All required core work-package evidence"] --> B["Verify source checklist and full dependency closure"]
    B --> C["Review security, source rights and publication obligations"]
    C --> D["Restore actual backups and rehearse failure/TLS/rollback"]
    D --> E{"Any required failure, missing evidence or external blocker?"}
    E -->|Yes| F["No-go; preserve evidence and remediate precise gate"]
    E -->|No| G["Concrete deployment/canary plan and actual operator authority"]
    G --> H["Staging readiness; production validation follows authorised traffic"]
```

- CI, version lock, developer validation and area E2E are mandatory ancestors; planning checks do not certify the application.

### FD-P16 — Isolated future country onboarding

```mermaid
flowchart TD
    A["Country-specific source and product policy"] --> B["Validate postal formats, coverage, language and rights"]
    B --> C["Test antimeridian, high latitude and cross-border semantics"]
    C --> D["Build isolated country candidate with quotas"]
    D --> E{"Country acceptance passes?"}
    E -->|No| F["Reject new country candidate; India unaffected"]
    E -->|Yes| G["Activate approved country release and rollback plan"]
```

- Global readiness is not a bbox-only switch; future activation does not block core India acceptance.

### FD-P17 — Lawful imagery and hybrid activation

```mermaid
flowchart TD
    A["Selected imagery product and exact permitted use"] --> B{"Rights, coverage, data and budget admitted?"}
    B -->|No| C["Keep imagery unavailable; preserve base map"]
    B -->|Yes| D["Build raster/archive or approved COG delivery"]
    D --> E["Validate CRS, no-data, date, resolution and attribution"]
    E --> F["Test hybrid labels, performance, costs and rollback"]
    F --> G{"Activation approved and accepted?"}
    G -->|No| C
    G -->|Yes| H["Publish versioned imagery capability"]
```

- An arbitrary mounted file or pre-wired toggle is not admitted satellite imagery.

### FD-SYSTEM — Runtime trust boundaries

```mermaid
flowchart TD
    U["Public browser or approved editor"] --> I["Existing Java ApiGateway: TLS ingress and request limits"]
    I --> T["Public Martin tile and asset delivery"]
    T --> A["Immutable admitted public archives / public read views"]
    I --> B["Go Maps orchestration and secure browser adapter"]
    B --> ID["Existing Java IdentityService"]
    B --> S["Spatial service: coverage, postal, areas"]
    B --> R["Routing service: paths, road metadata and explicit controls"]
    B --> Q["Local search and owned POI adapter"]
    S --> DB["Least-privilege PostgreSQL and PostGIS"]
    R --> DB
    R --> V["Valhalla pinned graph pool"]
    Q --> N["Local geocoder and POI index"]
    S --> C["Disposable versioned cache"]
    R --> C
    J["Isolated acquisition and build jobs"] --> K["Inactive candidates and QA"]
    K --> M["Compatible active-release manifest"]
    M --> A
    M --> V
    M --> N
```

- Private overlays use authenticated spatial reads, not the public tile cache; build workers never run on the request path.

### FD-WRITE — Atomic write, retry and outbox

```mermaid
flowchart TD
    A["Authenticated mutation with idempotency key and expected revision"] --> B["Validate current grant, body, limits and domain rules"]
    B --> C{"Same actor, operation and key already committed?"}
    C -->|Yes, same body| D["Reauthorise and return prior result; no duplicate effect"]
    C -->|Yes, changed body| E["409 idempotency conflict"]
    C -->|No| F["Transaction: lock revision and current authorisation epoch"]
    F --> G{"Revision current?"}
    G -->|No| H["412 stale revision or 428 missing precondition"]
    G -->|Yes| R{"Current grant valid and authorisation epoch matches?"}
    R -->|No| S["Deny and roll back under revoke serialisation"]
    R -->|Yes| I["Commit resource revision, audit and outbox together"]
    I --> J["Return committed response"]
    I --> K["Worker retries/deduplicates event by ID and revision"]
    K --> L["Invalidate derived data; stale events cannot resurrect withdrawn records"]
    J -->|Response lost| A
```

- A lost response does not mean an uncommitted mutation. Duplicate/reordered events cannot duplicate writes or re-publish stale private state.
- Commit-time grant validation shares revoke serialisation; locking an epoch without validating it does not authorise a write.

### FD-ROUTE — Route controls before selection, metadata after

```mermaid
flowchart TD
    A["Route request: locations, mode and time"] --> B["Admission and snap checks"]
    B --> C["Pin graph, profile and approved control revision"]
    C --> D["Validate control support, conflicts and effective time"]
    D --> E{"All required controls representable and legal?"}
    E -->|No| F["Explicit typed error; never ignore a rule"]
    E -->|Yes| G["Pathfinding preserves hard road legality"]
    G --> H{"Reachable full path covered?"}
    H -->|No| I["Typed no-route or out-of-coverage state"]
    H -->|Yes| J["Obtain exact same-graph directed edge intervals"]
    J --> K["Read currently authorised descriptive metadata"]
    K --> L["Return directions, metrics, scoped metadata and all relevant versions"]
```

- Custom field names are inert unless deliberately represented as an approved typed rule. Preference cannot bypass access, direction or turn restrictions.

### FD-RELEASE — Rebinding, review and version-safe rollback

```mermaid
flowchart TD
    A["Candidate graph G2; serving graph G1 remains active"] --> B["Rebind durable road/path subjects using original anchors"]
    B --> C{"Association exact and reviewed?"}
    C -->|Yes| D["Write G2 binding without overwriting G1 history"]
    C -->|Ambiguous or missing| E["Review-required; no silent metadata transfer"]
    D --> F["Validate graph, control, postal, style and search compatibility"]
    E --> F
    F --> G{"Candidate meets declared readiness policy?"}
    G -->|No| H["Keep G1 release active"]
    G -->|Yes| I["Atomic manifest switch; pin each in-flight chain"]
    I --> J["Rollback manifest and pools if needed; retain user revisions"]
```

- Metadata bindings are graph-versioned derivatives of stable subjects. An engine edge ID alone is not a durable road identifier.

### FD-LESSONS — Phase implementation and actual lessons lifecycle

```mermaid
flowchart TD
    A["Read plan, checklist, validation and completed predecessor lessons"] --> B["Implement bounded work package"]
    B --> C["Execute required validation and preserve actual evidence"]
    C --> D{"Entire phase and every required work package complete?"}
    D -->|No| E["Record failure/blocker; fix and resume safely"]
    E --> B
    D -->|Yes| F["Record actual implementation completion time"]
    F --> G["Create mistakes_and_improvements.md from observed events"]
    G --> H["Close phase handoff with evidence and prevention steps"]
    H --> I["Later phases read these actual lessons before starting"]
```

- No mistakes file exists during planning; a speculative lesson is not an observed implementation mistake.

### FD-FINAL-GATE — Mandatory evidence closure and independent review

```mermaid
flowchart TD
    A["Final dependency and source-feature audit"] --> V["Final version and ADR lock"]
    A --> CI["CI and validation commands accepted"]
    A --> AR["Area E2E, mobile and abuse checks accepted"]
    A --> PF["All other mandatory core gates and external admissions"]
    V --> D["Complete evidence dossier and final crosscheck"]
    CI --> D
    AR --> D
    PF --> D
    D --> Q{"Any missing prerequisite or failed scenario?"}
    Q -->|Yes| N["No-go; fix the exact gate"]
    Q -->|No| R["Review concrete release, canary and rollback authority"]
```

- The final gate checks transitive closure over every required core work package, not only narrative phase summaries.

### FD-OG01 — RequirementsAndScope ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P00_W01["P00-W01: Freeze requirement manifest with original-feature checklist, hosting additions and core/future classifications"]
    READY -->|Yes| P00_W01
    P00_W02["P00-W02: Record public map + approved editors; define publisher/editor/owner permissions"]
    P00_W01 --> P00_W02
    P00_W03["P00-W03: Freeze exact postal, coverage and extensible metadata semantics"]
    P00_W01 --> P00_W03
    P00_W04["P00-W04: Define workload tiers, payloads, device profile and source-date expectations"]
    P00_W01 --> P00_W04
    P00_W05["P00-W05: Produce initial ADRs, blocker ledger, task/evidence schema and completion states"]
    P00_W02 --> P00_W05
    P00_W03 --> P00_W05
    P00_W04 --> P00_W05
    P00_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG02 — SourceFeasibilityAndRights ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P01_W01["P01-W01: Create source/resource/licence manifest schema and immutable storage convention"]
    READY -->|Yes| P01_W01
    P01_W02["P01-W02: Acquire official postal directory/boundary resource and exact metadata/terms"]
    P01_W01 --> P01_W02
    P01_W03["P01-W03: Acquire approved coverage/political and administrative data"]
    P01_W01 --> P01_W03
    P01_W04["P01-W04: Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake"]
    P01_W01 --> P01_W04
    P01_W05["P01-W05: Produce feasibility dossier: counts, sample geography, costs and source blockers"]
    P01_W02 --> P01_W05
    P01_W03 --> P01_W05
    P01_W04 --> P01_W05
    P01_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG03 — TechnologyProofAndVersionLock ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P02_W01["P02-W01: Resolve dependency versions/digests and local/production architecture matrix"]
    READY -->|Yes| P02_W01
    P02_W02["P02-W02: Build and render a tiny Planetiler archive through Martin with matching styles"]
    P02_W01 --> P02_W02
    P02_W03["P02-W03: Exercise Terra Draw adapter against the pinned MapLibre pair"]
    P02_W01 --> P02_W03
    P02_W04["P02-W04: Test Valhalla routes, matching, matrix and route-edge extraction on fixtures"]
    P02_W01 --> P02_W04
    P02_W05["P02-W05: Prove extensible metadata and road-section association on parallel-road/flyover/partial-edge fixtures"]
    P02_W04 --> P02_W05
    P02_W06["P02-W06: Measure postal exact-topology candidates and small representative spatial queries"]
    P02_W01 --> P02_W06
    P02_W07["P02-W07: Record ADRs, limitations, reproducible commands and version lock"]
    P02_W02 --> P02_W07
    P02_W03 --> P02_W07
    P02_W04 --> P02_W07
    P02_W05 --> P02_W07
    P02_W06 --> P02_W07
    P02_W08 --> P02_W07
    P02_W08["P02-W08: Prove explicit original routing controls on known alternate-corridor fixtures using the pinned engine"]
    P02_W04 --> P02_W08
    P02_W05 --> P02_W08
    P02_W07 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG04 — EngineeringFoundation ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P03_W01["P03-W01: Initialise repository, navigation/progress records, formatting and dependency locks"]
    READY -->|Yes| P03_W01
    P03_W02["P03-W02: Scaffold edge/spatial/routing services, web client and typed OpenAPI contract"]
    P03_W01 --> P03_W02
    P03_W03["P03-W03: Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract"]
    P03_W01 --> P03_W03
    P03_W04["P03-W04: Add forward SQL migrations, service DB roles and deterministic fixture seed"]
    P03_W03 --> P03_W04
    P03_W05["P03-W05: Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output"]
    P03_W02 --> P03_W05
    P03_W06["P03-W06: Implement/document doctor, dev-up/down, migrate, fixtures and validate commands"]
    P03_W04 --> P03_W06
    P03_W05 --> P03_W06
    P03_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG05 — IdentityAndResourcePermissions ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P05_W01["P05-W01: Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals"]
    READY -->|Yes| P05_W01
    P05_W02["P05-W02: Map verified Java identities to existing Maps ownership, grants and separate publisher permissions"]
    P05_W01 --> P05_W02
    P05_W03["P05-W03: Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access"]
    P05_W02 --> P05_W03
    P05_W04["P05-W04: Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits"]
    P05_W02 --> P05_W04
    P05_W05["P05-W05: Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery"]
    P05_W03 --> P05_W05
    P05_W04 --> P05_W05
    P05_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG06 — DataIngestionAndQuality ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P04_W01["P04-W01: Implement acquired-object validation, checksums and release-scoped staging"]
    READY -->|Yes| P04_W01
    P04_W02["P04-W02: Import postal directory, boundaries and coverage with provenance"]
    P04_W01 --> P04_W02
    P04_W03["P04-W03: Add quality/repair-review workflow, geometry metrics and stratified review report"]
    P04_W02 --> P04_W03
    P04_W04["P04-W04: Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset"]
    P04_W01 --> P04_W04
    P04_W05["P04-W05: Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup"]
    P04_W01 --> P04_W05
    P04_W06["P04-W06: Produce admitted source release manifests and compatible dataset pointers"]
    P04_W03 --> P04_W06
    P04_W04 --> P04_W06
    P04_W05 --> P04_W06
    P04_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG07 — UpdatesAndCompatibleRollback ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P13_W01["P13-W01: Implement compatible release-set manifest and atomic active pointer"]
    READY -->|Yes| P13_W01
    P13_W02["P13-W02: Automate candidate builds, QA, freshness checks and source-change reports"]
    P13_W01 --> P13_W02
    P13_W03["P13-W03: Implement blue/green graph/tile/search pools and client release pinning"]
    P13_W01 --> P13_W03
    P13_W04["P13-W04: Implement section/path rebinding and review queue for graph upgrades"]
    P13_W01 --> P13_W04
    P13_W05["P13-W05: Add expand/migrate/contract database upgrade and application rollback tests"]
    P13_W01 --> P13_W05
    P13_W06["P13-W06: Execute update, bad-release rejection and rollback drill"]
    P13_W02 --> P13_W06
    P13_W03 --> P13_W06
    P13_W04 --> P13_W06
    P13_W05 --> P13_W06
    P13_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG08 — PublicMapHosting ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W01["P06-W01: Implement tile schema/profile and reproducible regional archive build"]
    READY -->|Yes| P06_W01
    P06_W02["P06-W02: Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers"]
    P06_W01 --> P06_W02
    P06_W03["P06-W03: Bundle streets/dark styles, fonts, glyphs, sprites and attribution"]
    P06_W01 --> P06_W03
    P06_W02 --> CHECK["Run owned scenarios and participating regressions"]
    P06_W03 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG09 — MapExperienceAndFeatureInspection ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W04["P06-W04: Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities"]
    READY -->|Yes| P06_W04
    P06_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG10 — PrivateOverlays ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W05["P06-W05: Add private overlay adapter, revision refresh and style-switch reconstruction"]
    READY -->|Yes| P06_W05
    P06_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG11 — PostalBoundaryExplorer ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P07_W01["P07-W01: Implement code/directory/geometry states and country-qualified APIs"]
    READY -->|Yes| P07_W01
    P07_W02["P07-W02: Build exact relationship graph, corner relations and separate quality diagnostics"]
    P07_W01 --> P07_W02
    P07_W03["P07-W03: Implement versioned cache/fallback, query bounds and response schemas"]
    P07_W02 --> P07_W03
    P07_W04["P07-W04: Build select/search/highlight/sidebar neighbour explorer"]
    P07_W03 --> P07_W04
    P07_W05["P07-W05: Review actual India sample pairs and establish production acceptance set"]
    P07_W04 --> P07_W05
    P07_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG12 — BoundedSpatialRelations ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P07_W06["P07-W06: Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON"]
    READY -->|Yes| P07_W06
    P07_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG13 — CustomAreas ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P08_W01["P08-W01: Add area/revision/grant schemas and typed name/address/metadata contracts"]
    READY -->|Yes| P08_W01
    P08_W02["P08-W02: Implement server geometry/coverage validation and geodesic metrics"]
    P08_W01 --> P08_W02
    P08_W03["P08-W03: Implement drawing, edits, undo, import/export and repair preview"]
    P08_W02 --> P08_W03
    P08_W04["P08-W04: Add CRUD/history, optimistic concurrency, archive/restore and point queries"]
    P08_W02 --> P08_W04
    P08_W05["P08-W05: Integrate authorised overlays, read-your-write and permission-aware UI"]
    P08_W03 --> P08_W05
    P08_W04 --> P08_W05
    P08_W06["P08-W06: Run area E2E, mobile/keyboard and complexity/abuse acceptance"]
    P08_W05 --> P08_W06
    P08_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG14 — RoutingAndDirections ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P09_W01["P09-W01: Build versioned graph artefacts and candidate serving pool"]
    READY -->|Yes| P09_W01
    P09_W02["P09-W02: Implement bounded first-party routing adapter and capability discovery"]
    P09_W01 --> P09_W02
    P09_W03["P09-W03: Implement input/snapped/path coverage and no-route states"]
    P09_W02 --> P09_W03
    P09_W04["P09-W04: Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately"]
    P09_W03 --> P09_W04
    P09_W05["P09-W05: Build route panel, alternatives, instructions, waypoint editing and cancellation"]
    P09_W04 --> P09_W05
    P09_W06["P09-W06: Run reviewed India route corpus and short/long/dense/unreachable measurements"]
    P09_W05 --> P09_W06
    P09_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG15 — LocationSearchAndPOIs ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P11_W01["P11-W01: Build separately managed local geocoder/index release"]
    READY -->|Yes| P11_W01
    P11_W02["P11-W02: Implement coordinate/PIN/content/place/address dispatch, feature details and bounded category/nearby POI discovery"]
    P11_W01 --> P11_W02
    P11_W03["P11-W03: Add coverage enforcement, language preferences and source/confidence labels"]
    P11_W02 --> P11_W03
    P11_W04["P11-W04: Build reviewed multilingual/typo/address corpus and tune relevance"]
    P11_W03 --> P11_W04
    P11_W05["P11-W05: Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately"]
    P11_W04 --> P11_W05
    P11_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG16 — TerrainAndHillshade ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W02["P12-W02: Add admitted terrain/hillshade assets and honest imagery capability state"]
    READY -->|Yes| P12_W02
    P12_W02 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG17 — BoundedRoutingAnalyses ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W03["P12-W03: Expose bounded matrix, isochrone, matching, stop ordering and data-gated route elevation profiles"]
    READY -->|Yes| P12_W03
    P12_W03 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG18 — SourceLayerStyleAdministration ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W04["P12-W04: Implement source/layer/style catalogue, candidate preview, admission/publish/revert and job/rebinding review"]
    READY -->|Yes| P12_W04
    P12_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG19 — GenericMetadataAndTemplates ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W01["P10-W01: Implement subject/metadata-record/revision and optional template contracts"]
    READY -->|Yes| P10_W01
    P10_W03["P10-W03: Implement editor forms, optional schema builder, history, effective dates and publication"]
    P10_W01 --> P10_W03
    P10_W03 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG20 — RoadSectionIdentityAndBinding ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W02["P10-W02: Implement road/section selection, point/interval scopes and graph-release bindings"]
    READY -->|Yes| P10_W02
    P10_W02 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG21 — SavedRoutesAndAnnotations ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W04["P10-W04: Implement saved-route identity, immutable path revisions and path-specific annotations"]
    READY -->|Yes| P10_W04
    P10_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG22 — MetadataEnrichmentAndCorrections ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W05["P10-W05: Enrich route/map responses with permitted matching metadata and generic inspection UI"]
    READY -->|Yes| P10_W05
    P10_W06["P10-W06: Add correction/revocation, graph rebinding and metadata import/export tests"]
    P10_W05 --> P10_W06
    P10_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG23 — TypedRoutingControls ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P10_W07["P10-W07: Integrate typed authorised routing controls, approval/withdrawal and graph/time/profile-scoped compilation"]
    READY -->|Yes| P10_W07
    P10_W07 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG24 — IntegratedUserJourneys ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W01["P12-W01: Complete search/POI/PIN/area/metadata/saved-route workflows and safe map-view links"]
    READY -->|Yes| P12_W01
    P12_W01 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG25 — ClientAccessibilityAndCompatibility ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W05["P12-W05: Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility"]
    READY -->|Yes| P12_W05
    P12_W05 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG26 — VerticalEndToEndAcceptance ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P12_W06["P12-W06: Run full vertical E2E with real service dependencies and reviewed fixtures"]
    READY -->|Yes| P12_W06
    P12_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG27 — IndependentHostingIntegration ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W06["P06-W06: Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback"]
    READY -->|Yes| P06_W06
    P06_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG28 — PerformanceAndCapacity ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P14_W01["P14-W01: Freeze benchmark environment, request corpus, mixture and data/version metadata"]
    READY -->|Yes| P14_W01
    P14_W02["P14-W02: Run warm/cold/hotspot tests and query-plan/memory profiling"]
    P14_W01 --> P14_W02
    P14_W03["P14-W03: Run rated-load, step-stress, recovery and eight-hour soak"]
    P14_W02 --> P14_W03
    P14_W04 --> P14_W03
    P14_W04["P14-W04: Tune indexes, tile generalisation, caches and bounded batch metadata fetch"]
    P14_W02 --> P14_W04
    P14_W05["P14-W05: Measure real browser viewport/panning/editing across agreed devices/networks"]
    P14_W01 --> P14_W05
    P14_W06["P14-W06: Establish capacity envelope, autoscale/rate limits and measured regional cost model"]
    P14_W03 --> P14_W06
    P14_W04 --> P14_W06
    P14_W05 --> P14_W06
    P14_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG29 — SecurityAcceptance ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W01["P15-W01: Complete threat model, dependency review and API/upload/cache penetration scenarios"]
    READY -->|Yes| P15_W01
    P15_W01 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG30 — RecoveryAndResilienceAcceptance ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W02["P15-W02: Exercise encrypted backups, PITR and environment/region restore"]
    READY -->|Yes| P15_W02
    P15_W03["P15-W03: Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills"]
    P15_W02 --> P15_W03
    P15_W03 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG31 — SourcePrivacyAndGeographicAcceptance ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W04["P15-W04: Complete source/licence, privacy, metadata-publication and geographic acceptance"]
    READY -->|Yes| P15_W04
    P15_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG32 — EvidenceDossierAndRunbookReview ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W05["P15-W05: Produce requirement-to-test-to-evidence dossier and rehearse incident runbooks"]
    READY -->|Yes| P15_W05
    P15_W07["P15-W07: Audit every original requested feature and clarification against contracts, work packages and stored evidence"]
    P15_W05 --> P15_W07
    P15_W07 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG33 — ProductionReleaseDecision ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P15_W06["P15-W06: Prepare production plan, canary, rollback triggers and go-live decision"]
    READY -->|Yes| P15_W06
    P15_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG34 — CountryExpansion ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P16_W01["P16-W01: Add synthetic second-country codes, coverage and source strategy"]
    READY -->|Yes| P16_W01
    P16_W02["P16-W02: Test antimeridian/high-latitude, languages, units and cross-border policy"]
    P16_W01 --> P16_W02
    P16_W03["P16-W03: Rehearse isolated country import/build/release with quotas"]
    P16_W02 --> P16_W03
    P16_W04["P16-W04: Produce real-country onboarding and planetary capacity plan"]
    P16_W03 --> P16_W04
    P16_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.

### FD-OG35 — SatelliteAndHybrid ownership and acceptance

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P17_W01["P17-W01: Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms"]
    READY -->|Yes| P17_W01
    P17_W02["P17-W02: Generate/validate raster archive or approved COG-serving path"]
    P17_W01 --> P17_W02
    P17_W03["P17-W03: Integrate satellite/hybrid styles and compatible road/label overlays"]
    P17_W02 --> P17_W03
    P17_W04["P17-W04: Run visual/performance/cost/residency and rollback acceptance"]
    P17_W03 --> P17_W04
    P17_W04 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

- One implementation owner per work package and scenario.
- Acceptance uses actual current evidence; planning is not execution.
- External rights, permissions and activation gates remain applicable.
