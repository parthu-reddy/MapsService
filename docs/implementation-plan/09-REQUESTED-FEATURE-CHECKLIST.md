# 09 — Requested-feature checklist

**Revision:** 1.2, 19 October 2026. This checklist maps the named original file and the user's direct clarifications to the plan. It is separate from the additional map-hosting recommendations in Document 08.

**Meaning of coverage:** a feature has a defined implementation owner and acceptance test. Every entry is still **planned**. “Future” follows the source's extension intent or depends on an independently obtained dataset; it is not a claim that the feature exists. Proposed corrections to flawed examples are visible in the last section and are not silently counted as user-approved amendments.

## Direct feature mapping

| ID | Requested feature | Source | Requirement / work packages | Acceptance obligation |
|---|---|---|---|---|
| U01 | Self-hosted mapping/routing with operator-controlled runtime data/assets | Lines 5–14, 65 | R01; P03-W03, P06-W01–W06 | Independent client renders; no production dependency on public third-party map/font/geocoder services |
| U02 | India-first initial deployment and validated Indian data | 28–30, 65, 133 | R02/R03; P01-W02–W05, P04-W06, P15-W04 | Actual admitted source coverage and India acceptance, not synthetic fixtures counted as national data |
| U03 | Architecture extensible to other countries/global coverage | 30, 495–497 | R02/R26; P16-W01–W04 | Second-country/code/coverage and antimeridian tests; real expansion gated by data/rights/capacity |
| U04 | WGS84 canonical geometry and Web Mercator tile derivatives | 30, 132, 153–159 | R02/R04/R13; P04-W02/W03, P06-W01 | Correct CRS/order/metric calculations; display derivatives do not replace canonical shapes |
| U05 | Martin/PostGIS plus MBTiles/PMTiles serving | 9, 20, 179–184 | R04; P02-W01/W02, P06-W01/W02 | Supported locked versions, actual archive/dynamic sources and decoded tiles |
| U06 | Roads, landcover/landuse, water, buildings, labels and POIs | 35, 162, 473 | R04/R06; P04-W04, P06-W01/W03/W04 | Agreed cartographic layers, properties and zoom behaviour render correctly |
| U07 | Static basemap combined with live/dynamic overlays | 33–38, 480 | R04/R15; P06-W02/W05 | Immutable basemap independent of user edits; committed overlays refresh correctly |
| U08 | Filter PINs, custom borders, POIs and highway classes | 181, 473 | R06; P06-W04/W06 | Layer/filter UI and decoded server content agree; no ACL bypass |
| U09 | State/administrative filtering | 181, 473 | R06; P04-W02, P06-W04 | Real administrative identifiers/geometry; consistent filter results |
| U10 | Standard streets, dark and terrain/topographic views | 473 | R05; P06-W03, P12-W02 | Complete styles; terrain uses admitted elevation-derived content |
| U11 | Map interaction across UI zoom 0–22 | 35 and embedded zoom expressions | R04/R22/R34; P06-W06, P14-W05 | Usable declared detail/overzoom throughout range; no claim that every level has native source precision |
| U12 | Satellite view extensibility and toggle | 37, 183, 480 | R05/R27; P12-W02, P17-W01–W04 | Honest unavailable state first; licensed raster activation and visual acceptance later |
| U13 | DEM/hillshade and future 3D-terrain compatibility | 37, 497 | R05/R27; P12-W02, P17 | Correct raster-dem encoding/no-data; advanced 3D is a separately tested future activation |
| U14 | Ingest postal polygons and state/district data | 133, 162 | R03/R07; P01-W02/W03, P04-W02/W03 | Original provenance, release counts, office/PIN distinction and quality report |
| U15 | Search/click a PIN and display its boundary | 474, 490 | R07/R10; P07-W01/W04/W05 | Selected real feature, source/date, missing/incomplete states and sidebar |
| U16 | Identify directly connecting border neighbours | 39–45, 292–294 | R08/R09; P07-W02/W05 | Exact shared-edge fixtures and reviewed India pairs pass |
| U17 | Separate shared-edge versus corner-touch relationships | 294, 296 | R08; P07-W01/W02 | Corner option explicit and absent from default edge-only set |
| U18 | Shared border lengths in metres | 294, 307, 322 | R09; P07-W02/W04 | True common line measured geodesically; no buffered-proximity length substituted |
| U19 | Detect and handle survey gaps/slivers/overlaps | 45, 293, 329–330 | R03/R08; P04-W03, P07-W02 | Invalidity and metre-based near-contact findings retained; proposed separation from exact neighbours documented |
| U20 | Precomputed adjacency, cache and database fallback | 45, 336 | R09; P07-W02/W03, P14-W02 | Equivalent versioned answers warm/cold/cache-down; no stale release pairing |
| U21 | JSON/GeoJSON neighbour results with geometry option | 296, 336 | R07–R10; P07-W01/W03/W06 | Actual bounded inline geometry/FeatureCollection when requested; links additional, not silent substitutes; typed complexity/pagination/release tests |
| U22 | Point lookup for postal/custom areas and address information | 413, 455 | R07/R12/R15; P07-W01, P08-W04 | Boundary-inclusive declared semantics, permitted records only and explicit ambiguity |
| U23 | Draw polygons, edit vertices and cut holes | 49, 472 | R11; P02-W03, P08-W03 | Holes/parts/undo/touch and save/reload preserve intended geometry |
| U24 | Real-time area preview while drawing | 49, 481 | R13; P08-W02/W03 | Client preview updates; server canonical geodesic area returned and displayed |
| U25 | Validate topology, repair/reject invalid shapes and normalise orientation | 414 | R13; P04-W03, P08-W02/W03 | Invalid shapes diagnosed; repair preview accepted before changing meaning |
| U26 | Custom-area create/read/edit/delete and persistence | 413, 434–448 | R11/R14/R15; P08-W01/W04–W06 | Restart/reload, stale edit, deletion/archive and authorised retrieval pass |
| U27 | Custom area name, structured/formatted address and category | 434–448, 475 | R12; P08-W01/W03 | Typed common fields plus canonical record retrieval/export |
| U28 | Arbitrary JSON/custom attributes | 373, 438, 440, 475–476; user clarification | R20; P08-W01, P10-W01/W03 | Template-free unrelated fields work without code or DB migration; limits explicit |
| U29 | Public map plus approved editors/admin roles and protected mutations | 411–455; user confirmation | R14/R29; P05-W01–W05 | Anonymous/viewer/editor A/editor B/publisher matrix passes |
| U30 | Public/private/role-restricted visibility | 238, 441, 455 | R14; P05-W03/W05, P06-W05 | Server-derived identity and resource grants protect API/tile/search/export/history |
| U31 | New custom borders appear without rebuilding basemap | 49, 465 | R15; P06-W05, P08-W05 | Committed edit visible to permitted users by revision refresh; no stale private cache |
| U32 | Multi-profile routing: auto/truck/bicycle/pedestrian | 19, 118, 476 | R16; P09-W02/W04/W06 | Actual supported profiles, restriction/vehicle corpus and no silent fallback to car |
| U33 | Route polylines, turn-by-turn maneuvers and metrics | 394, 476, 492 | R16; P09-W05/W06 | Path, narrative, distance and duration refer to the same result/release |
| U34 | Origin, destination and optional ordered waypoints | 393, 476 | R16/R17; P09-W02/W05, P10-W04 | Snapping/coverage/order validated; chosen route retained |
| U35 | Map matching and road/edge location | 353, 393 | R18/R21; P02-W04, P09-W02, P12-W03 | Matching/locate adapters with continuity, ambiguity, quotas and correct graph context |
| U36 | Persist metadata for a particular origin-to-destination route | 355, 365–394 | R17/R20; P10-W01/W04 | Stable route ID, exact selected path revision and metadata survive reload |
| U37 | Bind route metadata to traversed directed graph edges | 356, 383–393 | R18/R19; P02-W05, P10-W02/W06 | Directed ordered fractions, graph release and reviewed rebinding; no bare ID reuse |
| U38 | Show relevant metadata on future routes using the same road segments | 394, 404, 481 | R19; P10-W05 | Exact matched intervals and permissions; parallel/crossing roads do not inherit records |
| U39 | Explicit supported route customisation/constraints | 19, 50, 393–394 | R37; P02-W08, P09-W04, P10-W07 | Native vehicle/profile/exclusion/cost controls tested before pathfinding; no arbitrary-field auto-execution |
| U40 | Time/distance matrices | 19, 353 | R21; P09-W02, P12-W03 | Correct units/order/unreachable cells, request limits and coverage proof |
| U41 | Reachable isochrones | 19, 353 | R21; P12-W03 | Declared mode/time/distance and valid coverage; visual clipping alone not sufficient |
| U42 | Bounded stop-order/optimised-route capability | 19, 353 | R21; P12-W03 | Explicit small-route semantics/limits; no implied fleet/time-window optimiser |
| U43 | Transit/traffic extensibility described with the routing engine | 19 and later source roadmap | R31; P12 design, separate data activation | No transit/traffic availability claim without real feeds/rights/quality |
| U44 | Low-latency tiles/queries/routing and smooth map interaction | 5, 91–95, 286, 346, 405, 489 | R22; P14-W01–W06 | Source goals retained; precise workload/boundary measured; missing numeric operands not invented |
| U45 | End-to-end browser validation and 500-rps mixed-load check | 485–493 | R22/R25; P12-W06, P14-W03, P15-W07 | Real dependency journeys; declared 500-rps mixture plus stress/soak/correctness/security checks |
| U46 | Containers, health checks, separated domains and clean interfaces | 65, 69–84, 107–121 | R23/R25; P03-W01–W06 | Minimal isolated services, dependency interfaces, migration and CI evidence |
| U47 | Persistent task/progress/decision/test records | 66–105 | R25; P00-W05, P03-W01/W05, P15-W07 | Stable IDs, resumable state and evidence; document directives do not authorise implementation automatically |
| U48 | Global postal/country and archive expansion path | 138, 495–497 | R26/R32; P13/P16/P17 | Country-qualified identity, release contracts and format/capacity tests |
| U49 | Public map with approved editors | Direct user reply | R14/R29; P00-W02, P05-W02 | Approved-editor scope enforced without allowing arbitrary public writes |
| U50 | Any metadata; construction is just an example | Direct user correction | R20; P10-W01/W03, META-01–META-03 | No contractor-only schema; distinct arbitrary templates/plain records on correct subjects |
| U51 | Route/path elevation profiling, distinct from terrain styling | Source narrative, line 19 | R05/R21; P12-W02/W03 | Data-gated source/datum/units, path/sample alignment, void/no-data/limits and honest precision; not an unconditional six-phase checklist promise |
| U52 | Authenticated ad-hoc spatial-touch/relation analysis | Source line 336 | R08/R13/R14; P07-W06 | Bounded explicit shapes/source candidates; exact relations, ACL/invalidity/metric/complexity tests; no unbounded join or canonical graph mutation |

## Corrections and feasibility gates that must remain visible

- **Routing controls:** the prior draft treated costing extensions as outside the first release. The direct source audit restores an explicit R37 and dedicated experiments/integration work. Descriptive metadata and deliberately configured route controls are separate contracts. A failed required control is an open gate, not a completed feature.
- **Adjacency tolerance:** the original 3 m fallback conflicts with exact direct-border semantics. The plan recommends exact neighbours plus a separate 3 m diagnostic. Both requested capabilities remain represented, but collapsing them into one neighbour category is not assumed correct or approved.
- **Performance:** 10 ms cached tiles, 50 ms dynamic MVT, 5 ms adjacency and 100 ms routing remain recorded source goals. The plan proposes workload-specific budgets and explicit measurement boundaries; these proposals do not silently overwrite the requested targets or count as measured passes. Several source image expressions lack numeric operands.
- **Counts/benchmarks:** 19,312 polygons and the named Bengaluru neighbour set are source assertions to reconcile against the actual release, not fabricated fixed acceptance facts.
- **Geometry repair:** validation/repair capability is retained, with review/preview instead of silently changing an official boundary or user polygon.
- **Security:** role-based visibility is retained with trusted identity/resource checks; the insecure `?role=admin` example is not a viable implementation of authorisation.
- **Satellite/global/transit/traffic:** extension paths remain in the roadmap and require actual datasets/rights/acceptance. A toggle or engine endpoint does not prove usable source coverage.
- **Source technology/version examples:** intended capabilities and service boundaries are preserved; exact current versions, SQL declarations, memory settings and literal endpoint names must be validated rather than copied blindly.

P15-W07 cannot pass unless every U01–U52 row points to appropriate stored evidence or an explicitly identified future activation/accepted scope amendment. Additional hosting recommendations R28/R33–R36 supplement this checklist; they do not replace or erase original requests. U51/U52 were added by the final independent audit; the earlier 50-row checklist was therefore not treated as exhaustive proof.
