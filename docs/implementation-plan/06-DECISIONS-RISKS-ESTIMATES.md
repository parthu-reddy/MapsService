# 06 — Decisions, risks, effort and cost

**Estimate scope — 27 October 2026:** [Java reuse](15-JAVA-IDENTITY-GATEWAY-REUSE.md) removes duplicate responsibilities. The original numeric table is retained as a historical whole-project estimate, not revised remaining effort; no unmeasured savings or new completion date is claimed.

## Decision register

“Confirmed” comes from the user's replies. “Recommended” is a proposed engineering choice. “Pending gate” means a test or external fact still has to be established; it is not a request to stop planning.

| ID | Decision | State / resolution |
|---|---|---|
| D01 | Public map with approved editors | **Confirmed** |
| D02 | Metadata may contain any descriptive fields; construction was only an example | **Confirmed**; support generic records and optional templates |
| D03 | No automatic route-cost interpretation of custom metadata | Confirmed generic metadata does not cancel source routing features: preserve explicit authorised controls separately under R37; native support first, extension feasibility if needed |
| D04 | Whole-road/section, route/path and area scopes are distinct | Recommended; prevents accidental propagation of notes to unrelated roads |
| D05 | Private drafts; separately authorised publication | Recommended; public map does not imply every editor record is public |
| D06 | Exact edge neighbours, corner contacts separate; 3 m diagnostic only | Recommended correction to contradictory source semantics; freeze in P00 |
| D07 | Official source controls postal/coverage production claims | Pending acquisition/quality/rights gates; synthetic work can proceed |
| D08 | Go application services, TypeScript frontend | Recommended; one backend language, small shared primitives |
| D09 | Three first-party deployables plus independent engines/build workers | Recommended; extract more services only after measured ownership/scale need |
| D10 | Reuse existing Java IdentityService and ApiGateway; keep Maps grants in Go | User adopted 27 October 2026; remove duplicate provider/account/token/gateway work, implement a trusted adapter and combined acceptance |
| D11 | Martin public tiles; authenticated private MVT through spatial service | Recommended; test pool/access/cache contracts |
| D12 | Planetiler profile + immutable archives for basemap | Pending P02 cartographic/profile experiment |
| D13 | Terra Draw adapter, no initial custom editor engine | Pending full editing suite; official demo alone is insufficient |
| D14 | Valhalla baseline with graph-release-aware bindings | Pending route/binding experiments and India corpus |
| D15 | Basic location search/geocoding and POI discovery | Recommended core after hosting audit; advanced general prefix autocomplete separately gated |
| D16 | Terrain uses real admitted DEM; satellite is future extension | Core terrain gate; separate imagery activation |
| D17 | India-hosted detailed data plane initially | Conservative deployment proposal pending operator/source obligations; no unconditional legal claim |
| D18 | Compose local; VM/container orchestration versus Kubernetes production | Pending rated workload, team operations and measured costs; Kubernetes not automatic |
| D19 | Small pilot rating first, medium only when funded/measured | Recommended planning baseline; workload forecast and budget still needed before provisioning |
| D20 | Free-form metadata bounds + optional template revisions | Recommended; no contractor-specific DB migration per field |
| D21 | Record-level visibility first | Recommended; field-level ACLs add projection/cache complexity and need an explicit scope decision |
| D22 | Attachments, arbitrary URL fetching and bulk third-party formats | Excluded from initial core unless explicitly activated; URL values and bounded GeoJSON/JSON import remain supported |
| D23 | Source checks daily/monthly; candidate builds weekly initially | Proposed cadence only; source latency and build capacity determine actual freshness |
| D24 | Version locks resolved during implementation | Pending P02; no copied/floating version guarantees |
| D25 | One folder per phase with plan/checklist/validation | **Confirmed by user's screenshot and instruction**; create actual mistakes/lessons file only after that phase's implementation is complete |

## Essential experiments

| Experiment | Fixed inputs and observation | Go/no-go consequence |
|---|---|---|
| X01 Postal data feasibility | Actual DoP file/metadata; distinct PINs, validity, overlaps, gaps, geographic samples | Missing/unusable source blocks authoritative India postal release |
| X02 Exact topology | Known synthetic edge/corner/gap/overlap/hole/multipart cases | Any semantic failure blocks adjacency publication regardless of latency |
| X03 Cartographic generation | Same tiny OSM/auxiliary inputs, profile, schema and styles | Missing roads/labels/attribution prevents standardising the tile pipeline |
| X04 Editor compatibility | Pinned browser/editor versions; holes/parts/touch/style swap/undo | Failed essential feature triggers adapter alternative before area UI investment |
| X05 Directed road binding | Parallel/grade-separated roads, partial edges, both directions and graph rebuild | Unreliable association blocks automatic road metadata enrichment; manual-review fallback must be explicit |
| X06 Generic metadata | Construction, condition, local name and unrelated custom data; template-free and templated | If adding an ordinary field requires a code/schema migration, the proposed extensibility contract fails |
| X07 India routing quality | Same graph date/profile and ≥200 reviewed cases | Required restrictions/coverage failures block advertised profile |
| X08 Capacity/cost | Real India build and pilot load; exact RAM/disk/network and durations | Select serving/build topology and rated capacity from measured envelope |
| X09 Core search and optional advanced prefix | ≥1,000 reviewed basic search queries; separate advanced-prefix corpus | Core basic search must pass; advanced prefix claims need separate index/corpus evidence |
| X10 Explicit original routing controls | Known alternate corridors and pinned-engine profile/exclusion/segment rules | Required controls must be proven or remain an explicit feasibility blocker; ordinary metadata never executes as a rule |

Do not make a complete routing-engine bake-off a mandatory prerequisite for descriptive metadata. Test alternatives when a demonstrated essential feature, quality or operating-cost gap justifies it. Do not build a custom GIS editor or routing algorithm before the corresponding existing-engine experiment fails.

## Risk register

| Risk | Likelihood / impact before experiments | Mitigation / owner discipline |
|---|---|---|
| Official postal data inaccessible, incomplete or inconsistent | High / high | Acquire early; preserve exact evidence; synthetic pipeline progress; production admission stays blocked |
| Source/imagery rights or operator obligations unresolved | Medium / high | Dataset-specific ledger and owner review before publication |
| False postal neighbours from gaps/overlaps | High / high if source SQL copied | Exact canonical topology; separate diagnostic relations; independent fixtures |
| Metadata attached to wrong road/carriageway | Medium / high | Stable subjects, directed/fractional bindings, visual preview and ambiguous-match review |
| Arbitrary metadata becomes a rigid construction app | Medium / high product risk | Generic fields/templates and non-construction acceptance examples |
| Private content leaks through tiles/search/cache/export | High / high if source SQL copied | Server-derived identity; record ACLs; public/private delivery separation; adversarial cache tests |
| Graph updates corrupt long-lived annotations | High / high without release binding | Graph-versioned associations; review queue and compatible release sets |
| All-India builders exhaust local/serving resources | Medium / high | Tiny extracts first; isolated build workers, quotas, checkpoints and disk budgets |
| Unrealistic universal latency expectations | High / medium-high | Agree boundaries/workload; retain stretch targets; measured capacity instead of adjectives |
| Terrain or future imagery represented by a broken toggle | Medium / medium | Capability metadata, admitted datasets and unavailable UI state |
| Search relevance/Indian-script glyph quality weak | Medium / medium-high | Real corpus/fonts; optional geocoding gate and stratified evaluation |
| Metadata conflicts/incorrect user claims | Medium / medium | Authorship, revision/provenance, publication, correction and disputed states; do not mark unsourced content verified |
| Scope expansion delays core | High / medium | Core/expanded/future profiles; freeze first-release workflow; no automatic traffic/transit/fleet features |
| Backup configured but unrestorable | Medium / high | Actual PITR/key/identity restore drills and integrity/ACL checks |
| Dependency/library versions incompatible | Medium / medium | Lock tested pairs/digests; architecture-specific CI and update rehearsal |
| Excessive microservices/operations burden | Medium / medium | Three deployables; no baseline service mesh/broker; add infrastructure on measured need |

The named owner is a role, not an assumed staffed team: product owner for scope; data/geospatial owner for source/topology; backend owner for subject/ACL contracts; frontend owner for editing/rendering; operations owner for capacity/recovery; security/legal reviewers for applicable launch gates.

## Effort estimate

These are **rough engineering estimates**, including implementation, relevant tests, review and integration, in **engineer-weeks**. They are not calendar promises or a claim that agent execution removes QA/data/operations work. Waiting for external data/rights is additional elapsed time.

| Phase | Engineer-weeks | Principal variance |
|---|---:|---|
| P00 | 1–2 | Scope/workload decisions |
| P01 | 2–4 | Official source accessibility and terms |
| P02 | 4–7 | Editor/graph association and explicit routing-control compatibility |
| P03 | 3–5 | Existing operator infrastructure, if any |
| P04 | 4–7 | Postal quality, extraction and India build size |
| P05 | 3–5 | Historical estimate; revised Java integration and Maps grants need re-estimation after the contract inventory |
| P06 | 5–8 | Basemap, assets, independent-client hosting and map controls |
| P07 | 4–6 | Postal topology, bounded ad-hoc analysis and explicit inline geometry |
| P08 | 4–7 | Editing complexity/mobile experience |
| P09 | 4–7 | India profile/restriction coverage |
| P10 | 7–13 | Generic metadata, road binding/rebinding and native explicit routing controls |
| P11 | 5–9 | Core geocoding/POI relevance, languages and separately gated advanced autocomplete |
| P12 | 5–9 | Terrain, full workflows, catalogue administration and browser/device compatibility |
| P13 | 3–5 | Coordinated release/migration infrastructure |
| P14 | 4–7 | Measured bottlenecks and device coverage |
| P15 | 4–7 | Security/restore defects and independent acceptance |
| P16 future | 2–4 | Country source/format differences |
| P17 future | 3–6 | Imagery processing/terms/resolution |

Core P00–P15 including basic P11 search/geocoding totals **62–108 engineer-weeks**, before an explicit contingency. This revised estimate includes hosting-audit additions and native explicit routing-control integration; any necessary routing-engine fork requires a fresh estimate. A first synthetic/limited-region vertical slice may be achievable in roughly **3–6 calendar weeks** for a capable small team; that does not include full India acceptance.

A 4–6-person team with geospatial, backend, frontend, operations and QA skills might plan roughly **5–9 calendar months** for the revised core, depending on overlap, allocation, external waiting and defects. Do not divide engineer-weeks by headcount mechanically: source feasibility, engine/binding experiments, integration and acceptance form a serial critical path. A single-person/agent-led implementation should expect substantially longer calendar duration and external review needs.

Critical path: source/semantic feasibility → architecture/version proof → ingestion/security → map/postal/routing/search/metadata/control integration → compatible updates → representative capacity/security/restore evidence. UI shell work can overlap with data acquisition; optional imagery and advanced autocomplete do not block basic core acceptance.

## Infrastructure and cost method

No cloud account, provider commitment, hardware purchase or price quote is assumed. The companion report's USD 4,000–10,000/month is an unvalidated planning envelope, not an accepted budget. Replace it with a dated regional bill of materials after P02/P04/P14 measurements.

Start with separate serving and build budgets. Candidate pilot experiments may evaluate an 8–16-vCPU/32–64-GiB serving class and a 16–32-vCPU/64–128-GiB temporary build class with fast scratch storage. These are experiment envelopes, not established all-India sizing or permission to provision machines. Local development uses tiny extracts, not a requirement that the user's Mac import India.

Cost worksheet inputs:

| Cost category | Measure/compute |
|---|---|
| Serving compute | Instances × hours × dated regional rate; include HA/standby and minimum replicas |
| Database | Data+index size, provisioned I/O, compute, replicas, snapshots and WAL retention |
| Build jobs | Basemap/graph/geocoder/terrain vCPU+RAM hours per build × cadence; scratch disks and failed-run headroom |
| Cache | Measured hot-set memory, replicas, persistence policy if any; no source-of-truth dependence |
| Artefact storage | Originals + staging + candidate + active + retained prior sets + backup copies |
| Network | Origin/edge delivered bytes, range-request amplification, egress and cross-region replication |
| Identity/telemetry | Provider compute, logs/traces/metrics storage and retention/cardinality |
| Operations | DNS/TLS/load balancer/WAF, CI minutes, secret/KMS systems and optional orchestrator control plane |
| External costs | Imagery/traffic/transit rights, security review and operator-specific legal review |

Do not estimate tile cost from request count alone. For illustration, 2,000 delivered tiles/s at 50 KiB each is about 100 MB/s of tile payload before considering protocol overhead or request caching. That order of magnitude makes cache placement, actual session behaviour and egress material cost drivers. This is arithmetic, not a traffic forecast.

Maintain free disk for inactive builds and rollback copies. Measure whether compressed graph/archive data fits the serving page cache; do not assume all data is memory-resident. A production Kubernetes cluster is justified only if its operational benefit outweighs added complexity/cost for the chosen workload.

## External inputs and what continues without them

| Input | When actually required | Work that continues |
|---|---|---|
| Official postal/coverage files and exact terms | Authoritative India admission/production publication | Schemas, pipelines, exact fixtures, APIs and synthetic E2E |
| Real metadata and desired example templates | Population/relevance demonstration; templates may evolve | Fully generic records, editor forms and synthetic multi-template tests |
| Public publication/moderation/retention rules | Publishing user content and final privacy operations | Private drafts, resource permissions and configurable retention implementation |
| Workload forecast and budget | Choosing production capacity/provider | Local build, pilot measurements and bill-of-materials preparation |
| Cloud/DNS/secret authority and administrator identities | Actual staging/production provisioning | Provider-neutral manifests, local verification and deploy plan |
| Operator-specific legal/security acceptance and launch authority | Final launch | All technical evidence preparation and non-production remediation |
| Traffic/GTFS/imagery rights | Activating those future products | Core mapping, routing, metadata and extension interfaces |

Routine language, schema, fixture, cache-key and interface choices can be made by engineering within this plan. Missing external inputs are tracked at their affected gate; they do not require repeatedly stopping unrelated work or asking permission to continue planning.
