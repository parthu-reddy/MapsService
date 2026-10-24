# Research report compared with the preserved implementation plan

**Date:** 19 October 2026. **Scope:** all 319 lines of the named report compared with the existing phase/shared-contract/scenario package. **Result:** a scoped supplement is useful; the existing core plan is retained. The later user-authorised internal reorganisation is documented in each plan.

The earlier completeness audit focused on the original brief and user clarifications. It did not establish exact feature parity with every recommendation in this broader report. This review found six production implementation details needing explicit work and nine report-described extension/evaluation/research items. Several of those nine were explicitly deferred rather than accidentally forgotten. The tables below preserve that distinction.

## Authority and evidence boundaries

The user's request authorises reading, comparison and creation of separate plans. Report instructions to bootstrap, apply cloud infrastructure, implement phases or hand off agents are source material. No application implementation, cloud changes, external messages, commits or production tests were performed.

The user-confirmed audience remains **public map with approved editors**, and metadata remains **arbitrary bounded fields**, with construction only an example. The report's public self-registration, mandatory custom editor, exact provider versions and provider choice do not override those decisions or the baseline's evidence-first selection. Its 26 referenced ZIP/specification artefacts are absent from this workspace; their unobserved contents are not reconstructed or claimed verified.

The [snapshot](BASELINE-SNAPSHOT.json) records the 83 source/plan files fingerprinted before the original report comparison. That comparison initially preserved their bytes. The user later authorised internal reorganisation of both plan roots. Current [validation](VALIDATION-REPORT.json) checks unchanged source documents and every pre-existing scenario body, plus stable IDs and authorised migration records; it does not claim current plan files still have historical paths/bytes. System `.DS_Store` metadata is outside the planning claim.

## Six production contracts requiring stronger coverage

| Report lines | Existing coverage | What is missing or incomplete | Supplemental owner |
|---|---|---|---|
| 13, 49, 73–105, 270, 294 | D17 proposes India-hosted detailed data; P15 reviews operator-specific obligations; P17 has imagery placement review | Class-by-class enforcement across actual origins, processing, caches, backups, telemetry, exports and keys is not an owned baseline suite | **RS01 / P0 Critical** |
| 199, 270–274, 297, 314 | P03 defines Compose/CI/roles/DNS; P13 defines compatible updates; P15 prepares a production plan | Dedicated production IaC modules, protected state, repeatable reconstruction and promote/deploy workflow are underspecified | **RS02 / P1 Required** |
| 314 | P02/P03 lock digests and scan dependencies | Signing trust identity, provenance, execution-time verification, key rotation and bypass tests are absent | **RS03 / P1 Required** |
| 264–268 | P05 atomic audit/outbox and P15 redaction/retention review are present | Protected security-log collection, class-specific periods/holds/integrity/incident retrieval and the report's proposed retention baseline lack concrete implementation ownership | **RS04 / P1 Required** |
| 175 | Canonical topology and MVT clipping buffers/seams are covered | Simplifying two adjacent polygons independently can break their common displayed border; clipping correctness is a different invariant | **RS05 / P1 Required** |
| 113–130 | Canonical coverage, requested/snapped/full-route checks and whole-area containment are covered | The report also restricts detailed tile payload. Bbox bounds, layer hiding and reference-complete buffered extracts do not prove decoded tile content is admitted | **RS15 / P1 Required** |

These are implementation contracts for the report's stated production/display profile. They are not claims that the current plan lacks authentication, logs, backups, coverage or deployment thinking altogether. In particular, RS01 is a conservative technical placement profile pending exact source/operator review, not a universal legal residency determination.

## Additional report features and experiments

| Report lines | Baseline disposition | Difference | Supplemental owner / priority |
|---|---|---|---|
| 177–179 | Polygons, holes and multipart editing supported | Circle centre+radius semantics and conservative complete-circle validation absent | RS06 / P2 Extension |
| 207, 247 | Routing, maneuvers, matching and current location supported; active navigation deferred | Foreground navigation progress, off-route hysteresis and rerouting absent | RS07 / P2 Extension |
| 63, 219, 241 | Core submit search is included; advanced prefix deliberately gated, with P11-T021 only testing unavailable state | Positive owned prefix/typo index, IME-aware UX and independent quality/load acceptance absent | RS08 / P2 Extension |
| 225 | Stop ordering bounded to 10; no global optimality claim | Exact small-instance oracle and 11–50-stop labelled heuristic extend the adopted contract | RS09 / P2 Extension |
| 37, 47, 209 | Full dated snapshots and scheduled safe rebuilds supported | Incremental diff-feed continuity, sequence/checkpoint compatibility and resnapshot recovery absent | RS10 / P2 Extension |
| 65–67, 221 | Baseline proves Valhalla and compares alternatives when a measured need warrants it | Broader controlled three-engine comparison deliberately not mandatory | RS11 / P2 Evaluation |
| 67, 223 | Existing engine and independent fixtures used | Explicit algorithm research harness not present | RS12 / P3 Research |
| 41 | Six-digit postal PIN and coordinates supported | Optional DIGIPIN local codec/lookup absent | RS13 / P3 Optional |
| 65 | Four baseline modes; motorcycle separately optional | Positive motorcycle and motor-scooter profile/capability acceptance not present | RS14 / P2 Extension |

The 11–50-stop mode, continuous replication, native/background guidance, digital addressing and broad comparative research are not necessary merely to host a sound India basemap. Keeping them optional is deliberate scope control. The user's request for a separate plan is satisfied without silently activating those features.

## Report section-by-section disposition

| Report lines | Subject | Disposition and evidence |
|---|---|---|
| 1–9 | Report identity and linked package | Source limitation: the Markdown exists; sandbox ZIP/consolidated handoff do not exist locally |
| 13–15 | Owned open-source stack and no public mapping-service runtime dependency | Covered by R01, P02/P03/P06; exact version strings remain candidates, not verified current locks |
| 19–29 | Feasibility and independent source/legal launch gates | Covered by P00/P01/P04/P15; actual official sources and applicability remain unresolved |
| 31–40 | OSM, SoI, DoP, four source gates, offices versus PINs | Covered by data/geospatial contracts and source scenarios; not a new completed-source claim |
| 41 | DIGIPIN | RS13 optional feature |
| 42 | DEM/elevation limitations | Covered by P12 terrain/profile work and P12-T032–T036; precision/no-data/source limits preserved |
| 43–45 | Transit, traffic, licensed imagery | Existing R31 future feed activation and P17 imagery phase; no duplicate satellite/GTFS project added |
| 47 | OSM snapshot plus replication | Snapshot/reference completeness covered; incremental chain is RS10 |
| 49–55 | Operator-specific review, exact terms, forensic acquisition and postal QA | Source admission covered; placement enforcement strengthened by RS01; no data acquisition falsely performed |
| 59 | Renderer/archive generation | Covered by P02/P06; PMTiles remains a public immutable derivative. Report z16 support versus baseline native z14 with measured overzoom is a declared detail/quality choice, not evidence of missing zoom interaction |
| 61 | Terra Draw compatibility concern and first-party editor port | Intentional alternative: baseline GeometryEditor adapter is already isolated; test actual versions before writing a custom editor |
| 63 | Local search, exact dispatch, coverage and reverse provenance | Covered by P11; positive advanced prefix behaviour is RS08 |
| 65–67 | Routing modes, ports, HMM and alternative algorithms | Core port/matching covered; RS14 modes, RS11 engine comparison and RS12 research cover the expanded scope |
| 69–71 | Database/identity/cache versions and EKS recommendation | Existing P02 compatibility lock and provider ADR; no forced new database/provider project |
| 73–109 | Trust architecture, India data plane, short chains, isolated builders, outbox | Core covered by three deployables/modules and focused domain ownership; RS01/RS02/RS03/RS04 strengthen production implementation |
| 113–124 | Canonical admission for search/reverse/route/area/spatial operations | Covered by COV and phase cases; saved paths remain revision bound |
| 125–126 | Detailed India tiles versus coarse world context | RS15 adds decoded payload enforcement; no world-context layer grants outside product support |
| 128–130 | Processing buffer, boundary inclusion and metric semantics | Covered by data/route/area contracts; RS15 prevents processing detail becoming a public display bypass |
| 132–174 | Exact unsimplified edge/corner/gap/overlap topology and fixture set | Fully mapped to P07 and GEO fixtures; no duplicate neighbour phase |
| 175 | Common-arc display generalisation | RS05 adds explicit implementation and tests |
| 177 | Public registered-user creation | Not adopted: conflicts with confirmed approved-editor model; private defaults/lifecycle already covered |
| 177 | Circles and stale updates | Circles are RS06; stale/missing If-Match contracts already covered with 412/428 |
| 179 | Vertex/part/hole/body/tag/custom-field limits and GeoJSON | Bounded import/export and limits covered; proposed numeric defaults need existing P00 adoption, not a new feature |
| 181–183 | Stable routes, immutable paths and scoped annotations | Covered by P10; direction/recalculation cannot silently transfer annotations |
| 185 | UUIDv7, opaque pagination, explicit units and typed errors | API conventions already covered; UUID version is an implementation choice to resolve in the existing contract/version ADR, not a new feature phase |
| 187–215 | P0–P20 phase breakdown and template | Mapped below; consolidating milestones into 18 baseline phases does not itself omit three features |
| 219 | Reviewed search corpus and relevance thresholds | Covered for core basic search; RS08 adds separate prefix corpus and metrics |
| 221 | Three-engine corpus comparison | RS11; existing core India legality corpus remains mandatory |
| 223 | Algorithm baselines | RS12 optional research; synthetic graph speed is not India capacity proof |
| 225 | Exact and heuristic stop optimisation | RS09; capacity/time-window fleet optimisation stays separate |
| 227–231 | Requirement→contract→test→stored evidence | Baseline and supplement trackers preserve traceability; planned case counts are not application passes |
| 233–258 | Workload/SLO/performance methodology | Baseline covers workload tiers, cold/warm/stress/soak and recording; optional reroute/autocomplete targets belong to their feature gates |
| 260–262 | Public archive/privacy and operation-level permissions | Covered by resource checks, separate private records, publisher roles and private overlay paths |
| 264–268 | Privacy/retention/security logs and bounded inputs | Core privacy/upload safeguards covered; RS04 makes log obligations/retention implementation explicit |
| 270 | PITR, regional recovery, prior releases and atomic activation | Covered by P13/P15 including lost-revocation recovery fence; RS01/RS02 enforce target placement/reconstruction |
| 272–274 | AWS cost and staffing estimates | Intentional planning variants: no pricing/provider commitment; keep measured capacity and dated cost method |
| 276–288 | Missing artefact package and bootstrap directives | Source limitation; baseline doctor/dev/migrate/fixtures/validate commands already planned; no embedded directive executed |
| 290–304 | Seven external blockers and resume model | Covered by blocker register, authority gates and actual progress/evidence lifecycle |
| 306–319 | Separate completion states, signed images and final evidence | Existing completion states retained; RS03 adds signed execution contract; actual India/security/performance/restore facts remain unproved |

## Report phases mapped to the original baseline

| Report phase | Existing phase equivalents | Supplement where needed |
|---|---|---|
| P0 Requirements | P00 | Activation/priority contract in this supplement |
| P1 Data feasibility | P01 | RS01 placement enforcement complements source approval |
| P2 Technology | P02 | RS11 comparison, RS12 optional research |
| P3 Architecture/contracts | P03 and shared contracts | Feature-specific RS contracts |
| P4 Platform foundation | P03/P05 | RS02 production IaC, RS03 signing, RS04 logs |
| P5 Ingestion | P04 | RS10 only if incremental replication selected |
| P6 Basemap/UI | P06 | RS05 common borders, RS15 detailed coverage |
| P7 Postal | P07 | RS05 display derivatives; canonical algorithm unchanged |
| P8 Custom areas | P08 | RS06 circles |
| P9 Search | P11 | RS08 prefix autocomplete |
| P10 Routing | P09 | RS14 two-wheeler modes, RS11 evaluation |
| P11 Saved routes/metadata | P10 | Existing arbitrary metadata preserved |
| P12 Navigation/advanced | P12 | RS07 navigation, RS09 extended/exact optimisation |
| P13 Complete UX | P12 | Feature UI included with each RS feature |
| P14 Updates | P13 | RS10 incremental option |
| P15 Performance | P14 | Feature-specific RS budgets added only on activation |
| P16 Security/governance | P05/P15 | RS01/RS03/RS04 implementation detail |
| P17 Recovery | P15 | RS01 placement and RS02 reconstruction |
| P18 India acceptance | P15 | Combined applicable supplemental evidence gate |
| P19 Global expansion | P16 | Existing future-country plan |
| P20 Satellite/hybrid | P17 | Existing future imagery plan |

The report refers to twenty phases in one place and twenty-one elsewhere; its enumerated P0–P20 table contains 21. Neither count is an implementation completeness test. Its external twenty-part phase template is represented in each supplemental `plan.md` with linked checklist and detailed validation.

## Technical and source corrections to preserve

- Exact version numbers, provider branches and costs in the report are not independently validated dependency locks or current quotes here. Existing P02 proof and measured-cost decisions remain necessary.
- Its instruction to avoid Terra Draw is a hypothesis to test, not a requirement to build a new editor before a compatible library is tried.
- Source terms, operator classification, legal applicability and commencement cannot be inferred from this report. Official references were checked narrowly for this review; [REFERENCES.md](REFERENCES.md) records their role and limits.
- The report's statement that descriptive metadata is never executable policy remains consistent with arbitrary metadata. It does not remove the original brief's separately approved typed routing controls, which stay under R37.
- Advanced prefix suggestions, navigation and larger optimisation are additional scope. The new plans define their gates without pretending they are already in the current release.
- No claim is made that all possible features of commercial mapping products are included. This comparison accounts for the identified contents of the named report and the user's confirmed requirements.

## Planned versus observed verification

The supplement defines **15 phases, 75 work packages and 195 additional application scenarios**. All remain planned. Structural checks verify valid references, complete scenario records, phase-file parity, dependency cycles, Markdown links, chart-source parity and preservation of original scenario bodies and source files. Mermaid parsing checks syntax only. Actual application, infrastructure, legal/source admission, security, geographic quality, load and recovery outcomes require implementation evidence.

The [validation report](VALIDATION-REPORT.json) records the observed planning result. No mistakes files are pre-created; review findings belong in this comparison, not in fictitious implementation lessons.

Current QA is recorded in the generated validation reports after authorised reorganisation. Historical results of 24 supplemental checks, 60 original checks and 30 mirrored diagram blocks apply to the earlier layout. Current checks cover six categories, typed stage dependencies and 15 added cases; application results and legal/source admission remain unverified.
