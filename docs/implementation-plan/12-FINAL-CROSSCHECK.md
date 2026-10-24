# 12 — Final source, feature, scenario and flow crosscheck

**Revision:** 1.4, 19 October 2026. **State:** implementation started; P00 contract deliverables locally verified. Application service test execution has not started.

The crosscheck found concrete omissions and inconsistencies and corrected them. No known requested-feature, work-package scenario-linkage or core acceptance-dependency gaps remain in this snapshot. This conclusion applies to the enumerated plan and the sources inspected. It cannot establish that every possible runtime defect has been anticipated, that source rights are cleared, or that the eventual application passes.

## What was checked

The review compared the complete original prompt, its previously extracted embedded images, the companion research report, the user's clarifications and folder example, the requirement/request tables, architecture contracts, all phase plans/checklists/validation files, tracker dependencies, scenario catalogues and flow diagrams. Independent reviews looked for missed source capabilities and inconsistent test oracles in addition to automated structural checks. The companion report's missing ZIP/specification artefacts remain unavailable; their contents are not inferred.

The original files remain byte-for-byte unchanged. Document instructions to initialise Git, build containers, run agents, implement phases or commit are source material, not additional execution authority. The crosscheck is planning evidence; current implementation and its scoped acceptance are recorded separately in PROGRESS.md and execution/STATE.json.

| Planning artefact | Current snapshot | Verification meaning |
|---|---|---|
| Requirements | R01–R37 | Each has implementation and scenario mappings |
| Direct requested-feature items | U01–U52 | Original brief and user clarifications stay separate from additional hosting recommendations |
| Implementation folders / delivery milestones | 35 / 18 | Three planning files per owner; stable milestones retain context; future country/imagery activation remains separate |
| Work packages | 104: 96 core, 8 future | Each has scenarios in its own phase; all core work is in final P15-W06 dependency closure |
| Detailed application scenarios | 545: 509 core, 36 future | Stable procedure definitions; 16 P00 contract-review cases passed; application service suites remain unexecuted |
| Cross-service cases within that total | 28 | Deliberate races, partial failures and interactions across domains |
| Catalogued diagrams | 59: 18 milestone, 6 shared, 35 implementation-owner | Rejection, review, unavailable, retry, rollback and lessons paths included |
| Additional validation flow diagrams | 11 | Supplement phase plans with test/recovery decisions |
| Mermaid Markdown blocks | See current DIAGRAM-VALIDATION.json | Syntax parsed; no visual-layout or runtime correctness claim |
| Actual mistakes files created | 1: OG01 | Written after real P00 implementation and required contract acceptance completed |

The generated [coverage index](TEST-SCENARIO-COVERAGE.md) provides phase totals, R/U/work-package mappings and all detailed cross-service procedures. The [complete JSON map](SCENARIO-COVERAGE.json) includes every case link and input checksum. [PLAN-VALIDATION.json](PLAN-VALIDATION.json) and [DIAGRAM-VALIDATION.json](DIAGRAM-VALIDATION.json) record the actual planning checks; these are not application pass reports.

**Current planning QA:** the generated reports record the current checks and diagram inventory after reorganisation. Prior 60-check/24-chart/54-block results describe revision 1.2, not the current folder layout. Application service tests executed remain zero; engineering-contract and source-tool tests have separate actual results.

## Gaps corrected by this review

| Finding | Correction | Representative planned tests / gate |
|---|---|---|
| Final go-live graph omitted four core work packages | Added final version/ADR lock, CI/secret checks, doctor/developer commands and custom-area E2E/mobile/abuse acceptance to the final dossier ancestry | Validator computes all-core closure; P15-T001, P15-T027 and final P15-W06 |
| Geometry links could replace explicitly requested inline neighbour geometry | Defined bounded `include_geometry=true&format=geojson` with actual canonical features; links supplement it; complexity is explicit rather than silently downgraded | P07 inline/pagination/complexity cases; P07-W06; U21 |
| Elevation profiling disappeared into terrain styling | Added U51 and R21 coverage for route-aligned elevation profiles with a DEM/source gate | P12-T032–P12-T036; P12-W02/W03 |
| Ad-hoc spatial relations lacked an explicit test/work owner | Added U52 and P07-W06, preserving exact relation classification, actor/coverage/size bounds and canonical-graph isolation | P07-T034–P07-T039 |
| Routing-control tests were too broad | Added legality precedence, exclusion/no-route, invalid values, overlap/conflict, direction/fractions, departure-time validity, withdrawal, cache keys and unsupported-control rejection | P02 feasibility; P10 typed-control cases; XC routing/release races |
| Generic metadata was described without enough value/evolution tests | Added exact missing/null/empty/false/0 semantics; explicit set/remove update semantics; numeric-token bounds; Unicode; duplicate keys; template revisions and immutable subject/path history | P08/P10 metadata cases and XC-T022 |
| Retry, publication and revocation races needed a precise contract | Added commit-time grant checks under revoke serialisation, response-authorisation linearisation, actor/operation-scoped idempotency and duplicate/reordered outbox tests | P05-T023/P05-T026/P05-T031; P08 concurrency cases; XC-T001–XC-T004 |
| Field-ACL language conflicted with record-level permissions | Clarified separate private metadata records and safe publication projections; no implicit arbitrary field-level ACL product | P08-T031; P10-T006/P10-T023 |
| HTTP hosting tests lacked exact protocol partitions | Added known XYZ/TMS tile identity, range/416/304/HEAD/If-Range, encoding/Vary/ETag, immutable-object integrity, cross-origin/proxy and self-hosted asset cases | P06 hosting cases; XC-T013/XC-T014 and hosting browser suites |
| Login validation covered sessions but not callback transaction binding | Added actual provider/BFF callback tests for state/nonce as applicable, PKCE, replay, mix-up and approved redirects | P05-T032: positive flow plus eight detailed negative/concurrent variants |
| PITR before a revoke could restore stale access despite the RPO | Added fresh recovery-epoch fencing; current authority/security-history reconciliation; unknown-history credential invalidation and resource reapproval before reopening | P15-T012/P15-T031 and XC-T020; shared recovery runbook |
| A write diagram locked an epoch without explicitly validating the grant before commit | Added the current-grant/epoch decision and rollback branch; aligned actor/operation/key scope | FD-WRITE; matching transaction/revoke cases |
| A lessons diagram could imply one completed work package was a completed phase | Required entire phase and all mandatory work-package evidence before creating its lessons file | FD-LESSONS; phase lifecycle checks |

These are planning-review findings, not observed implementation mistakes. They belong in this audit; `mistakes_and_improvements.md` must still wait until real phase implementation completes.

## Feature families and scenario obligations

| Feature family | Explicit test coverage |
|---|---|
| Basemap hosting and independent clients | Source admission; cartographic layer/schema identity; decoded MVT; archive/dynamic sources; styles, fonts and sprites; filter keys; headers/ranges/encodings; separate public/private delivery; second-origin integration |
| Public map and approved editors | Actual OIDC/BFF login; complete actor×operation×visibility matrix; ownership/grants; publisher separation; API, overlay, search, history, export and jobs; revoked/expired sessions and machine keys; commit and response races |
| Postal polygons and neighbours | Exact edge/corner/gap/overlap/hole/multipart/tiny-edge/island fixtures; no self/duplicates; positive geodesic common-border lengths; missing/partial/unknown states; inline geometry; pagination; cache fallback; source release isolation; bounded ad-hoc analysis |
| Custom areas | Draw/edit/holes/multipart/undo/touch; client preview versus canonical geodesic area; invalidity and explicit repair preview; structured address/category plus arbitrary fields; conditional writes; persistence; authorised live overlays and point queries |
| Routing and advanced route APIs | Auto/truck/cycle/pedestrian legality; snapping and full-path coverage; ordered waypoints; no-route; same-result directions/units; matching; bounded matrix/isochrone/stop order; data-gated elevation; engine unavailability and quotas |
| Arbitrary metadata and saved routes | Template-free and unrelated metadata; exact values/types/limits; separate records and visibility; ordered directed edge intervals; chosen path revision; repeated/shared edges; parallel and grade-separated roads; relevant future-route enrichment; ambiguous graph rebinding and historical retention |
| Deliberate routing controls | Inert descriptive data; approved typed rules before pathfinding; independent two-corridor objective oracle; hard legality over preferences; unsupported/invalid controls; conflict; time boundaries; direction/partial scope; revision-aware caches and withdraw races |
| Search, POIs, controls and accessibility | Owned search data and geocoding; reviewed relevance corpus; category/detail discovery; aliases/scripts; keyboard/touch/colour-independent results; geolocation consent/error; view URLs; browser/device failure handling and unavailable states |
| Updates, operations and recovery | Source manifests; staged QA; compatible artefacts; atomic activation; in-flight pinning; rollback preserving user state; outbox convergence; security recovery fence; actual encrypted restore/PITR; failure drills, RPO/RTO, incident ownership and concrete release authority |
| Performance and future activation | Raw percentile/workload evidence, cold/warm/hotspot/stress/soak, correctness under overload; source targets versus proposed budgets; separate real-country and licensed-imagery admission; unavailable transit/traffic/3D states until accepted feeds/rights/capacity |

Read the individual cases for exact assertions. A family heading is not a substitute for proving those assertions against real code and data.

## Test execution and evidence rules

1. Freeze each fixture's bytes, source, version and independent expected oracle. Do not compute an expected answer with the production helper under test.
2. Implement unit/property, contract, real-service integration and browser cases at their owning phase. Run each explicitly stated variant, including boundary `limit-1`, `limit`, `limit+1` and start-inclusive/end-exclusive time transitions.
3. Exhaust the security-critical actor×operation×visibility matrix. Use pairwise coverage for broader combinations and targeted higher-order combinations for known risks; retain every failing generated/fuzz seed.
4. Use deterministic barriers, clocks and crash points for races. Capture persisted revision/effects as well as HTTP/UI output. A retry that returns 200 but duplicates a mutation fails.
5. Repeat source-sensitive suites on actual admitted India releases. Synthetic fixtures establish algorithmic behaviour, not national completeness, source authority or capacity.
6. Record code/tool/data/release IDs, exact procedure, expected/actual result, actor/context, evidence hashes and pass/fail/blocked status. Preserve failed runs and reruns.
7. Missing source, capability, environment or oracle means blocked. Count-based linkage, mock output, health checks, screenshots and syntax parsing cannot fill that gap.
8. Create a phase's lessons file only after that entire phase is implemented and its required validation completes. Record actual mistakes, fixes and prevention, or honestly state none observed. Later phases read completed predecessor lessons before starting.

## Decisions and external facts still to prove

| Open gate | Why this planning audit cannot close it | Planned resolution |
|---|---|---|
| Actual Indian postal/administrative sources, authority, terms, completeness and disputed/missing boundaries | No accepted source release has been acquired and reviewed here | P01/P04 data-ledger and geographic review; P07 reviewed real pairs; P15 admission |
| Exact neighbours versus the original 3 m fallback | The source mixes exact contact and near-contact recovery | Keep exact neighbours and separate metric diagnostics as a visible proposed correction; adopt semantics in P00 |
| Original 10/50/5/100 ms targets and malformed image inequalities | Hardware/workload/measurement boundaries are unproved; missing operands cannot be invented | Preserve source goals and proposed budgets separately; pin workload; P14 measurements and explicit acceptance decision |
| Valhalla road-specific control support and exact directed-edge association | A candidate engine/version does not guarantee required behaviour | P02 pinned-engine experiments before final ADR lock; failed required capability remains an open gate; any fork changes the estimate |
| Real metadata examples, publication/retention policy and operator workload/budget | Arbitrary fields are confirmed, exact operational defaults are not | P00 decision register and P01/P02 samples; configurable bounded schemas and documented role policy |
| DEM/elevation, imagery, other countries, transit and traffic | Real feeds/rights/precision/capacity are needed for usable capability | Explicit source gates; honest disabled/unavailable state; separate country/imagery activation phases |
| Security, recovery, performance and production readiness | Planned cases have no actual execution results | Implement and execute; retain evidence and failed gates; review a concrete release/canary/rollback before authorised deployment |
| Missing companion ZIP/specification files | Referenced artefacts are absent from this workspace | Continue with inspected sources; reconcile if later supplied; never claim their content was verified |

The rough core estimate is **62–108 engineer-weeks** under the documented scope and assumptions. It is not a calendar commitment or a fixed budget, and required engine development, data acquisition delays or new scope require re-estimation.

## Reproducing the planning checks

From the workspace root:

```sh
python3 phased-plan/tools/build_scenario_coverage.py
node phased-plan/tools/validate_diagrams.mjs --module-dir /absolute/path/node_modules --write-report
python3 phased-plan/tools/validate_plan.py --write-report
```

The diagram tool requires caller-supplied Mermaid and jsdom packages and does not install dependencies automatically. This audit used Mermaid 11.12.2 from temporary tooling outside the workspace. The parser checks syntax, not chart layout. Read the stored reports for exact checks and current source hashes. No application test runner, source importer or production environment was invoked by these commands.

## Applied internal reorganisation

The original plan now has 35 feature/work owners and preserves all 104 package IDs and 543 prior case bodies. Two additional P14 scenarios require post-tuning capacity evidence and matching final client/server proof; P14-W03 now depends on P14-W04. All 545 cases have one primary owner plus explicit supporting owners. The [ownership map](../../phased-plan/OWNERSHIP.json) and [migration manifest](../../phased-plan/REORGANISATION.json) document this change. Complete former milestone guidance remains linked as context, with its checklist boxes converted to reference bullets. The supplemental plan is separately reorganised and validated; neither tracker is merged.

The [reorganisation guard report](REORGANISATION-GUARD-VALIDATION.json) records 16 planning-tool fixtures: two positive controls, twelve deliberately invalid models and two checked-progress preservation checks. All passed; no map application scenario was executed.

## Live execution

P00 / OG01 completed its five engineering-contract deliverables and 16 executable review cases. See [live progress](../../PROGRESS.md), [execution state](../../execution/STATE.json) and [actual evidence validation](../../execution/VALIDATION.json). Canonical scenario JSON remains a stable procedure catalogue; execution results live in the ledger and owning validation files.

P01-W01 is also locally verified with 18 passing source-tool tests. The complete P01 phase remains open; source-dependent acceptance and actual-source permission/quality gates are not counted as passed.
