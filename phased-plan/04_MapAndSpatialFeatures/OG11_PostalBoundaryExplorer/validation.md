# OG11 — Detailed validation

**Execution status:** P07-W01/W02/W03 locally verified in synthetic scope; W04 public maps implementation verified, with full work-package acceptance pending its original P06-W04 dependency. W04 has 80 fresh rendered root/subpath explorer cells, 120 map and 70 foundation regressions, current CI and scoped native evidence. All original full scenario statuses/preconditions below are preserved; no actual-source or full scenario pass is inferred. [Commands, failures and limits](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P07-W01 | Unknown, geometry unavailable, incomplete and complete-empty states differ | Locally verified, synthetic API scope; full source/UI/scenarios remain open |
| P07-W02 | GEO all fixtures pass; no duplicate/self relation; lengths and symmetry correct | Locally verified, synthetic graph scope; original full scenarios/source remain open |
| P07-W03 | Cache loss returns same data; source/release mismatch is rejected | Locally verified, synthetic Valkey/native/API scope; original full scenarios remain open |
| P07-W04 | Edges/corners visually distinguished; accessible list and shared lengths match API | Public maps implementation verified on tiny owned fixtures; full P06-W04 dependency and original source/scenario gates remain open |
| P07-W05 | No hard-coded Bengaluru list without source evidence; coverage gaps displayed honestly | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P07-T001](#p07-t001) — Known PIN lookup exposes directory and geometry release | happy_path | P07-W01 |
| [P07-T002](#p07-t002) — Malformed India code is distinct from unknown valid code | negative | P07-W01 |
| [P07-T003](#p07-t003) — Known code without geometry is not complete-empty island | boundary | P07-W01 |
| [P07-T004](#p07-t004) — Incomplete dataset cannot imply no neighbours | negative | P07-W01 |
| [P07-T005](#p07-t005) — Full shared edge is one symmetric positive-length relation | data_quality | P07-W02 |
| [P07-T006](#p07-t006) — Corner contact is absent from default edge response | boundary | P07-W02 |
| [P07-T007](#p07-t007) — Microscopic positive gap never becomes exact edge | boundary | P07-W02 |
| [P07-T008](#p07-t008) — Three-metre diagnostic threshold has explicit metre boundaries | boundary | P07-W02 |
| [P07-T009](#p07-t009) — Overlap with shared boundary segment is still a defect | negative | P07-W02 |
| [P07-T010](#p07-t010) — Containment and identical geometry are not neighbours | negative | P07-W02 |
| [P07-T011](#p07-t011) — Hole-filling polygon shares the true inner boundary | data_quality | P07-W02 |
| [P07-T012](#p07-t012) — Multipart contact is deduplicated at entity level | data_quality | P07-W02 |
| [P07-T013](#p07-t013) — Any positive common line survives display rounding | boundary | P07-W02 |
| [P07-T014](#p07-t014) — Complex shared line length follows independent oracle | data_quality | P07-W02 |
| [P07-T015](#p07-t015) — Invalid source geometry cannot enter published graph | negative | P07-W02 |
| [P07-T016](#p07-t016) — Recomputation is deterministic and duplicate-free | concurrency | P07-W02 |
| [P07-T017](#p07-t017) — Warm cold and cache-down answers are semantically equal | recovery | P07-W03 |
| [P07-T018](#p07-t018) — Postal and adjacency release mismatch cannot be cached as current | negative | P07-W03 |
| [P07-T019](#p07-t019) — Concurrent release switch pins each response to one pair | concurrency | P07-W03 |
| [P07-T020](#p07-t020) — Default neighbour summary excludes bulk geometry | performance | P07-W03 |
| [P07-T021](#p07-t021) — Explicit include_geometry returns real inline GeoJSON | happy_path | P07-W03 |
| [P07-T022](#p07-t022) — Inline geometry page counts and cursor preserve exact set | boundary | P07-W03 |
| [P07-T023](#p07-t023) — Too-complex explicit geometry never silently degrades | negative | P07-W03 |
| [P07-T024](#p07-t024) — Cursor tampering or another release cannot read inconsistent page | security | P07-W03 |
| [P07-T025](#p07-t025) — Canonical geometry cache preserves holes and precision | data_quality | P07-W03 |
| [P07-T026](#p07-t026) — Postal point lookup exposes shared-boundary ambiguity | boundary | P07-W01 |
| [P07-T027](#p07-t027) — Explorer list IDs and lengths match highlighted polygons | happy_path | P07-W04 |
| [P07-T028](#p07-t028) — Rapid PIN selection ignores older responses | concurrency | P07-W04 |
| [P07-T029](#p07-t029) — Postal explorer supports keyboard and clear missing states | compatibility | P07-W04 |
| [P07-T030](#p07-t030) — India sample acceptance requires reviewed actual boundaries | data_quality | P07-W05 |
| [P07-T031](#p07-t031) — Postal database failure is unavailable rather than no neighbours | recovery | P07-W03 |

## Reproducible procedures

<a id="p07-t001"></a>
### P07-T001 — Known PIN lookup exposes directory and geometry release

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T001/manifest.json). **Category:** happy_path. **Stable milestone:** P07. **Work:** P07-W01. **Coverage:** R07, R10, U15, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a six-digit Indian code with two offices and admitted canonical geometry.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Look up the code and explicitly request its geometry.

**Observable pass assertions**

- Code/offices/source/date/release are distinct and correct; geometry is the expected canonical Polygon/MultiPolygon.

**Planned evidence**

- `evidence/P07/scenarios/P07-T001/manifest.json`
- `evidence/P07/scenarios/P07-T001/postal-lookup-report.json`

<a id="p07-t002"></a>
### P07-T002 — Malformed India code is distinct from unknown valid code

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T002/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W01. **Coverage:** R07, U15.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use wrong-length/alphabetic/whitespace-invalid codes and a syntactically valid nonexistent code.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request each through canonical country-qualified endpoint.

**Observable pass assertions**

- Malformed input returns 400 with safe field issues; valid unknown returns UNKNOWN_POSTAL_CODE, not empty neighbours.

**Planned evidence**

- `evidence/P07/scenarios/P07-T002/manifest.json`
- `evidence/P07/scenarios/P07-T002/postal-code-validation.json`

<a id="p07-t003"></a>
### P07-T003 — Known code without geometry is not complete-empty island

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T003/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W01. **Coverage:** R07, R10, U15, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use directory-only PIN and a complete island PIN with zero contacts.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request geometry/neighbours for both.

**Observable pass assertions**

- First is GEOMETRY_UNAVAILABLE; island returns complete empty neighbours with dataset/release evidence.

**Planned evidence**

- `evidence/P07/scenarios/P07-T003/manifest.json`
- `evidence/P07/scenarios/P07-T003/postal-state-distinction.json`

<a id="p07-t004"></a>
### P07-T004 — Incomplete dataset cannot imply no neighbours

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T004/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W01. **Coverage:** R03, R07, U14, U15, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a PIN whose source coverage is explicitly incomplete.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Query neighbourhood and inspect UI/sidebar state.

**Observable pass assertions**

- INCOMPLETE_DATASET or declared partial state is visible; no complete-zero-neighbour claim is made.

**Planned evidence**

- `evidence/P07/scenarios/P07-T004/manifest.json`
- `evidence/P07/scenarios/P07-T004/postal-incomplete-report.json`

<a id="p07-t005"></a>
### P07-T005 — Full shared edge is one symmetric positive-length relation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T005/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use adjacent rectangles with a known common line and independent geodesic length.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build graph; query A→B and B→A.

**Observable pass assertions**

- Exactly one unordered pair exists; both queries return equal positive metre length within frozen tolerance.

**Planned evidence**

- `evidence/P07/scenarios/P07-T005/manifest.json`
- `evidence/P07/scenarios/P07-T005/geo-full-edge-report.json`

<a id="p07-t006"></a>
### P07-T006 — Corner contact is absent from default edge response

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T006/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, U16, U17.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use two polygons sharing exactly one point.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Query default neighbours then explicit corner inclusion.

**Observable pass assertions**

- Default excludes the pair; corner option returns POINT_CONTACT with zero shared-border length, never an edge label.

**Planned evidence**

- `evidence/P07/scenarios/P07-T006/manifest.json`
- `evidence/P07/scenarios/P07-T006/geo-corner-report.json`

<a id="p07-t007"></a>
### P07-T007 — Microscopic positive gap never becomes exact edge

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T007/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U19.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a documented small positive gap above the numerical fixture precision.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build exact graph and separately run near-contact diagnostics.

**Observable pass assertions**

- No EDGE_NEIGHBOUR exists; gap may appear only in the metric diagnostic with measured distance.

**Planned evidence**

- `evidence/P07/scenarios/P07-T007/manifest.json`
- `evidence/P07/scenarios/P07-T007/geo-microgap-report.json`

<a id="p07-t008"></a>
### P07-T008 — Three-metre diagnostic threshold has explicit metre boundaries

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T008/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U19.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use independently constructed gaps immediately below, at and above adopted 3 m diagnostic threshold at two latitudes.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compute diagnostic membership and exact neighbours.

**Observable pass assertions**

- Metric inclusion follows frozen inclusive/exclusive policy; all positive gaps remain excluded from exact neighbours.

**Planned evidence**

- `evidence/P07/scenarios/P07-T008/manifest.json`
- `evidence/P07/scenarios/P07-T008/geo-proximity-threshold.json`

<a id="p07-t009"></a>
### P07-T009 — Overlap with shared boundary segment is still a defect

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T009/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R13, U16, U19.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use polygons with overlapping interiors and a partly common boundary.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run classification and neighbour queries.

**Observable pass assertions**

- Interior overlap takes priority as OVERLAP_DEFECT; shared line does not falsely establish a direct neighbour.

**Planned evidence**

- `evidence/P07/scenarios/P07-T009/manifest.json`
- `evidence/P07/scenarios/P07-T009/geo-overlap-report.json`

<a id="p07-t010"></a>
### P07-T010 — Containment and identical geometry are not neighbours

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T010/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R13, U16, U19.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use contained, identical and same-entity pairs.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build relations and inspect classification/self-pair exclusions.

**Observable pass assertions**

- Containment/duplicate defects are distinct; no self relation or direct neighbour is emitted.

**Planned evidence**

- `evidence/P07/scenarios/P07-T010/manifest.json`
- `evidence/P07/scenarios/P07-T010/geo-containment-report.json`

<a id="p07-t011"></a>
### P07-T011 — Hole-filling polygon shares the true inner boundary

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T011/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a polygon with a hole and a second polygon exactly filling that hole.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compute canonical relation and common length.

**Observable pass assertions**

- Pair is EDGE_NEIGHBOUR with inner-ring geodesic perimeter; outer perimeter is not counted.

**Planned evidence**

- `evidence/P07/scenarios/P07-T011/manifest.json`
- `evidence/P07/scenarios/P07-T011/geo-hole-report.json`

<a id="p07-t012"></a>
### P07-T012 — Multipart contact is deduplicated at entity level

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T012/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use multipart A whose two components contact different parts of B.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build with subdivision/candidate helpers and query relation.

**Observable pass assertions**

- One logical pair exists; common line components are combined once without duplicated length from candidate joins.

**Planned evidence**

- `evidence/P07/scenarios/P07-T012/manifest.json`
- `evidence/P07/scenarios/P07-T012/geo-multipart-report.json`

<a id="p07-t013"></a>
### P07-T013 — Any positive common line survives display rounding

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T013/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a tiny positive line whose displayed rounded length could be 0.00 m.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Classify with full precision then format result.

**Observable pass assertions**

- It remains EDGE_NEIGHBOUR; rounded display does not impose a hidden minimum length or change relation.

**Planned evidence**

- `evidence/P07/scenarios/P07-T013/manifest.json`
- `evidence/P07/scenarios/P07-T013/geo-tiny-edge-report.json`

<a id="p07-t014"></a>
### P07-T014 — Complex shared line length follows independent oracle

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T014/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a zigzag common border with known vertices and independent geodesic length.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compute lineal intersection and length at full precision.

**Observable pass assertions**

- Only actual common line contributes; no buffered-area intersection/perimeter approximation passes tolerance.

**Planned evidence**

- `evidence/P07/scenarios/P07-T014/manifest.json`
- `evidence/P07/scenarios/P07-T014/geo-complex-length-report.json`

<a id="p07-t015"></a>
### P07-T015 — Invalid source geometry cannot enter published graph

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T015/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R03, R08, R13, U19, U25.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use bow-tie and collapsed ring fixtures with retained original hashes.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt relationship build and inspect quarantine findings.

**Observable pass assertions**

- Invalid inputs block affected accepted graph; repair remains a reviewed derivative and no plausible neighbour guess is returned.

**Planned evidence**

- `evidence/P07/scenarios/P07-T015/manifest.json`
- `evidence/P07/scenarios/P07-T015/geo-invalid-input-report.json`

<a id="p07-t016"></a>
### P07-T016 — Recomputation is deterministic and duplicate-free

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T016/manifest.json). **Category:** concurrency. **Stable milestone:** P07. **Work:** P07-W02. **Coverage:** R08, R09, U16, U20.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use fixed canonical source/algorithm version and two concurrent graph builders.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Rebuild/retry and compare relation set/hash/counts.

**Observable pass assertions**

- One accepted deterministic relation set results; no reversed duplicate, self pair or negative length appears.

**Planned evidence**

- `evidence/P07/scenarios/P07-T016/manifest.json`
- `evidence/P07/scenarios/P07-T016/adjacency-idempotency-report.json`

<a id="p07-t017"></a>
### P07-T017 — Warm cold and cache-down answers are semantically equal

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T017/manifest.json). **Category:** recovery. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R08, R09, U20, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use one accepted postal/adjacency release and a known expected response.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Query warm cache, empty cache and unavailable cache.

**Observable pass assertions**

- Content/relation/units/release agree; DB fallback is bounded; unavailable capacity yields 503 rather than empty success.

**Planned evidence**

- `evidence/P07/scenarios/P07-T017/manifest.json`
- `evidence/P07/scenarios/P07-T017/postal-cache-equivalence.json`

<a id="p07-t018"></a>
### P07-T018 — Postal and adjacency release mismatch cannot be cached as current

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T018/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R32, U20, U48.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Pair boundary B with adjacency A and prime a prior A response.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request current lookup with mismatched release/cursor context.

**Observable pass assertions**

- 409 RELEASE_MISMATCH names safe mismatch context; no old graph is silently paired with B or cached as a new answer.

**Planned evidence**

- `evidence/P07/scenarios/P07-T018/manifest.json`
- `evidence/P07/scenarios/P07-T018/postal-release-mismatch.json`

<a id="p07-t019"></a>
### P07-T019 — Concurrent release switch pins each response to one pair

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T019/manifest.json). **Category:** concurrency. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R32, U20, U48.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Serve accepted A while activating compatible B with a changed neighbour relation.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Query during controlled activation and follow pinned geometry links/pages.

**Observable pass assertions**

- Each response uses wholly A or B; no mixed geometry/length/adjacency pair appears and in-flight context remains usable.

**Planned evidence**

- `evidence/P07/scenarios/P07-T019/manifest.json`
- `evidence/P07/scenarios/P07-T019/postal-activation-race.json`

<a id="p07-t020"></a>
### P07-T020 — Default neighbour summary excludes bulk geometry

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T020/manifest.json). **Category:** performance. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R10, U20, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a code with several large neighbouring polygons and declared summary budget.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request neighbours without include_geometry and inspect response fields/bytes.

**Observable pass assertions**

- Summary contains correct IDs/relations/lengths/release with bounded size; no national/unrequested full geometry payload is returned.

**Planned evidence**

- `evidence/P07/scenarios/P07-T020/manifest.json`
- `evidence/P07/scenarios/P07-T020/postal-summary-budget.json`

<a id="p07-t021"></a>
### P07-T021 — Explicit include_geometry returns real inline GeoJSON

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T021/manifest.json). **Category:** happy_path. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R08, R09, R10, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use bounded neighbours small enough for explicit inline contract.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request include_geometry=true and format=geojson for one page.

**Observable pass assertions**

- Actual GeoJSON FeatureCollection contains exactly that page’s neighbour geometries/properties; links-only or summary fallback cannot pass.

**Planned evidence**

- `evidence/P07/scenarios/P07-T021/manifest.json`
- `evidence/P07/scenarios/P07-T021/postal-inline-geojson.json`

<a id="p07-t022"></a>
### P07-T022 — Inline geometry page counts and cursor preserve exact set

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T022/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R10, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a neighbour set larger than one accepted page with known IDs and cursor release.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Read all include_geometry pages and union their feature IDs.

**Observable pass assertions**

- Each page contains its declared count; stable pagination has no missing/duplicate IDs and geometry/release remain pinned.

**Planned evidence**

- `evidence/P07/scenarios/P07-T022/manifest.json`
- `evidence/P07/scenarios/P07-T022/postal-inline-pagination.json`

<a id="p07-t023"></a>
### P07-T023 — Too-complex explicit geometry never silently degrades

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T023/manifest.json). **Category:** negative. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R22, U21, U44.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use valid neighbours exceeding configured inline-response/geometry budget.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request explicit full inline geometry without reducing the page.

**Observable pass assertions**

- 422 TOO_COMPLEX provides page/detail remedy; no silent simplification, omitted required feature or links-only substitution occurs.

**Planned evidence**

- `evidence/P07/scenarios/P07-T023/manifest.json`
- `evidence/P07/scenarios/P07-T023/postal-inline-limit.json`

<a id="p07-t024"></a>
### P07-T024 — Cursor tampering or another release cannot read inconsistent page

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T024/manifest.json). **Category:** security. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R32, U21, U48.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use malformed cursor plus a legitimate cursor from superseded/different release.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Read the next neighbour page with each cursor.

**Observable pass assertions**

- Malformed cursor is safely rejected; incompatible context returns 409 RELEASE_MISMATCH and cannot mix releases.

**Planned evidence**

- `evidence/P07/scenarios/P07-T024/manifest.json`
- `evidence/P07/scenarios/P07-T024/postal-cursor-report.json`

<a id="p07-t025"></a>
### P07-T025 — Canonical geometry cache preserves holes and precision

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T025/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R13, U04, U15, U21.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use high-precision multipart boundary with an important hole.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Fetch direct geometry twice with conditional requests and compare canonical hash/coordinates.

**Observable pass assertions**

- Returned explicit canonical geometry preserves all parts/holes and agreed precision; MVT simplification cannot replace it.

**Planned evidence**

- `evidence/P07/scenarios/P07-T025/manifest.json`
- `evidence/P07/scenarios/P07-T025/postal-geometry-cache.json`

<a id="p07-t026"></a>
### P07-T026 — Postal point lookup exposes shared-boundary ambiguity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T026/manifest.json). **Category:** boundary. **Stable milestone:** P07. **Work:** P07-W01. **Coverage:** R07, R13, U22.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use point strictly inside A, on A/B common edge, in hole and outside coverage.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Call at-point lookup for each.

**Observable pass assertions**

- Interior returns A; boundary returns declared multiple candidates; hole/outside do not claim a fabricated PIN and states differ as specified.

**Planned evidence**

- `evidence/P07/scenarios/P07-T026/manifest.json`
- `evidence/P07/scenarios/P07-T026/postal-point-lookup.json`

<a id="p07-t027"></a>
### P07-T027 — Explorer list IDs and lengths match highlighted polygons

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T027/manifest.json). **Category:** happy_path. **Stable milestone:** P07. **Work:** P07-W04. **Coverage:** R07, R08, R09, R10, U15, U16, U17, U18.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use a deterministic postal selection with known edge/corner result IDs.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Search/select/click PIN; toggle corner option; inspect sidebar and map IDs.

**Observable pass assertions**

- Selected feature and neighbour highlights/list/lengths agree with API; edge and corner states are visibly distinct.

**Planned evidence**

- `evidence/P07/scenarios/P07-T027/manifest.json`
- `evidence/P07/scenarios/P07-T027/postal-explorer-report.json`

<a id="p07-t028"></a>
### P07-T028 — Rapid PIN selection ignores older responses

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T028/manifest.json). **Category:** concurrency. **Stable milestone:** P07. **Work:** P07-W04. **Coverage:** R07, R10, U15.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Delay response for A then select B and complete B first.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Deliver A response last and switch style during selection.

**Observable pass assertions**

- B remains selected with its own sidebar/release; old response cannot overwrite B or resurrect stale neighbours.

**Planned evidence**

- `evidence/P07/scenarios/P07-T028/manifest.json`
- `evidence/P07/scenarios/P07-T028/postal-ui-race.json`

<a id="p07-t029"></a>
### P07-T029 — Postal explorer supports keyboard and clear missing states

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T029/manifest.json). **Category:** compatibility. **Stable milestone:** P07. **Work:** P07-W04. **Coverage:** R07, R10, R30, U15, U17.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use keyboard-only and mobile viewport fixtures for known/no-geometry/incomplete PINs.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Navigate search/results/corner controls and open unavailable states.

**Observable pass assertions**

- Focus/status feedback is accessible; map-only interactions have equivalent list actions and unavailable geometry is not an empty successful map.

**Planned evidence**

- `evidence/P07/scenarios/P07-T029/manifest.json`
- `evidence/P07/scenarios/P07-T029/postal-accessibility-report.json`

<a id="p07-t030"></a>
### P07-T030 — India sample acceptance requires reviewed actual boundaries

**Status:** passed within the declared accepted-source sample procedure; [canonical evidence](../../../evidence/P07/scenarios/P07-T030/manifest.json). **Category:** data_quality. **Stable milestone:** P07. **Work:** P07-W05. **Coverage:** R02, R03, R07, R08, U02, U14, U16, U19.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Obtain admitted actual official source and stratified sample pair oracles; if unavailable keep this case blocked.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review metro/rural/mountain/coast/island pairs against source and computed relations.

**Observable pass assertions**

- Actual source supports each claimed expectation; the named Bengaluru set or synthetic fixture alone cannot establish India acceptance.

**Planned evidence**

- `evidence/P07/scenarios/P07-T030/manifest.json`
- `evidence/P07/scenarios/P07-T030/india-postal-review.json`

<a id="p07-t031"></a>
### P07-T031 — Postal database failure is unavailable rather than no neighbours

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P07/scenarios/P07-T031/manifest.json). **Category:** recovery. **Stable milestone:** P07. **Work:** P07-W03. **Coverage:** R07, R09, R24, U20.

**Preconditions**

- Use canonical unsimplified synthetic postal polygons with independently recorded relation/length oracles, directory-only codes and a pinned postal/adjacency release pair.
- Use cache-miss fixture and stop database/query beyond timeout.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request neighbours and restore dependency.

**Observable pass assertions**

- 503 dependency state is explicit; empty success is not cached; recovery returns the correct complete response.

**Planned evidence**

- `evidence/P07/scenarios/P07-T031/manifest.json`
- `evidence/P07/scenarios/P07-T031/postal-db-recovery.json`

## Participating procedures owned elsewhere

- [XC-T007 — Failed import under live request load](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t007); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T012 — Cache stampede while database capacity is reduced](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t012); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T027 — Three-metre diagnostic cannot rewrite exact graph](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t027); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## W01 supporting execution — 20 October 2026

`make postal-api-test` passed nine native inventories and 36 HTTPS schema-checked
observations against real PostGIS, plus four postal race-test methods. The
[canonical proof](../../../evidence/P07/P07-W01/manifest.json) retains all inputs
and actual artifacts. These are API/domain checks; original procedures requiring
admitted canonical source/graph pairs or rendered UI are not marked passed.

| Original case | Current supporting evidence and remaining assertion |
|---|---|
| T001 | Multiple offices, explicit geometry and separate source/date/release fields pass on authored fixtures; actual admitted-source context remains open. |
| T002 | Malformed length/ASCII/type characters, unsupported country, repeated/unknown query keys and valid unknown code are distinct; leading-zero text is preserved consistently with P04. |
| T003 | Directory-only geometry unavailability differs from a complete-empty isolated-code read fixture; W02 graph construction remains unexecuted. |
| T004 | Incomplete code/release and point/no-match states cannot become complete-empty; the full sidebar procedure belongs to W04 and remains unexecuted. |
| T026 | Independent interior, common edge, hole interior/ring, island, covered no-match and political-only/outside points pass with all candidates and explicit ambiguity; actual-source acceptance remains open. |

Current affected native database/import/telemetry/lifecycle/hygiene and local CI
pass. Four current browser asset rebuilds exactly match earlier rendered runs;
there is no new W01 browser E2E. First failures, superseded passes, selective
resume and unchanged-evidence reuse are described in implementation.md.

## W02 supporting execution — 20 October 2026

`python3 scripts/postalgraph/probe.py` passed eight native inventories and
28 independent pair fixtures / 56 directed classifications on tiny synthetic
sources. The [canonical W02 proof](../../../evidence/P07/P07-W02/manifest.json)
records full inputs/artifacts/versions; [implementation.md](implementation.md)
retains first failures, the query-plan correction and actual acceptance limits.
This advances local W02 engineering only. Existing original full scenario
statuses are preserved; W03/W04/UI, complete fixture preconditions and real-source
admission/acceptance remain separate.

| Original procedure | Current supporting execution |
|---|---|
| T005 | Real builder emits one unordered full-edge pair; real postal store returns equal positive lengths in both directions, checked against independent GeographicLib vertices. |
| T006 | Corner pair has zero shared length; the store default excludes it and explicit inclusion returns POINT_CONTACT in both directions. |
| T007 | Positive microscopic gap is diagnostic-only; canonical EWKB is unchanged and graph has no edge. |
| T008 | Independently constructed 2.999/3/3.001 m polygon gaps at 10° and 30° follow the frozen inclusive reported-distance threshold and remain non-adjacent. |
| T009 | Overlapping interiors with partly shared boundary classify as a defect; quality rejection commits no public graph. |
| T010 | Identical/contains/within remain distinct quality findings; unordered pair construction excludes self-pairs. |
| T011 | Full hole-filling boundary has the independent inner perimeter; only the true inner ring contributes. |
| T012 | Two remote multipart components contribute two exact line components once to one logical relation. No subdivision implementation is required by the current bounded builder. |
| T013 | A positive border below 0.005 m remains an edge, whose two-decimal display would be 0.00; graph classification never rounds it. |
| T014 | Manually declared zigzag vertices define an independent geodesic oracle for actual common-line length. |
| T015 | Bow-tie, collapsed/empty and out-of-range canonical inputs are rejected by real database constraints; direct classifier also rejects wrong CRS/type. Original source/repair review remains in P04; no invalid geometry is silently repaired. |
| T016 | Actual operator CLI/retries and two workers blocked at a controlled advisory barrier converge on one identical hash/adjacency and one stored unordered pair. Injected write failure and cancellation leave no partial graph. |

Current fresh postal API, database, import, telemetry, lifecycle, packaging and
local CI pass. Eight supporting inventories also check actual code/vertex
L-1/L/L+1 boundaries, candidate overflow, immutable-input and corrupted-row
retry denial, real runtime-login denial and shared-fixture preservation. No
new rendered postal E2E or India sample acceptance is claimed. This unit is
still in progress and has no whole-unit lessons file.


## W03 supporting execution — 20 October 2026

`make postal-cache-test` passes seven native inventories and 76 actual HTTPS
observations across six schema families. [Canonical W03 proof](../../../evidence/P07/P07-W03/manifest.json)
and [implementation.md](implementation.md) retain versions, hashes, first failures,
actual dependency controls, current regressions and unchanged-browser reuse.
This is API/native engineering; all original scenario statuses/preconditions
remain intact. Production activation, real-source admission and rendered postal
exploration are not claimed.

| Original procedure | Supporting execution and limits |
|---|---|
| T017 | Actual authenticated Valkey warm hits, cold reads, unsigned corruption and owned cache stop/restart preserve one response; signed/expired cache guards also pass. |
| T018 | Warm prior cache cannot hide changed graph/boundary context; source/release/algorithm/flags/page size bind every key and cursor. |
| T019 | Twenty concurrent selections of immutable A/B serving configurations return one complete pair and matching relation; cross-release cursor rejects. Production publication/activation remains P13/operator work. |
| T020 | Default summary has exact edge-only IDs/lengths and no neighbour geometry, under the 100 KiB response budget. Office point coordinates remain valid target metadata. |
| T021/T022 | Explicit inline pages contain exactly expected IDs and match direct canonical geometry; corner page, counts and signed continuation have no duplicates/missing features. |
| T023 | Four dense valid polygons exceed the page vertex budget with 422 and a remedy; one-geometry page succeeds. Actual 19,999/20,000/20,001 vertex and 127/128/129 candidate boundaries pass. Existing encoded output L−1/L/L+1 atomic unit checks remain current. |
| T024 | Tampered, empty, oversized and expired cursor guards pass; valid flag/page/release mismatch cannot mix snapshots. |
| T025 | Direct/inline canonical geometry keeps parts, hole and high-precision coordinate; weak/list If-None-Match returns empty 304 with matching ETag. |
| T031 | Actual database stop yields explicit 503 even after a warm complete-empty; restart recovers the complete answer, and cancellation is not cached as empty. |

Current eight native graph inventories, nine W01 API inventories, native
telemetry/lifecycle/packaging and full local CI pass (67 ordinary Go methods).
Exact-current database/import reports are reused after hashes are checked.
Four current root/subpath map/foundation builds exactly match prior rendered
artifacts. No fresh postal browser journey or whole-unit lessons is due.

## W04 supporting execution — 20 October 2026

`make postal-explorer-test` is the reusable complete explorer inventory; add
`--base /maps-service/` to its underlying runner for subpath acceptance.
[Canonical W04 proof](../../../evidence/P07/P07-W04/manifest.json) retains exact
commands, hashes, browser/build identifiers, failures and passing runs.

| Original procedure | Supporting execution and remaining scope |
|---|---|
| T027 | Fresh five-project root/subpath rendering agrees with actual HTTP/PostGIS for 17 edges over two pages, an optional corner, exact displayed lengths and canonical multipart/hole/precision. Pixel colours and independent coordinate clicks verify rendered highlights. Full original source/scenario preconditions remain open. |
| T028 | Delayed selection cannot replace a newer PIN across style change; page graph/release mismatch clears neighbours. Generation guards also have independent unit evidence. |
| T029 | Keyboard search/corner/candidate controls, mobile emulation, distinct unknown/missing/incomplete/complete-empty/dependency states, real point coverage and coordinate-mode priority pass. Physical-device touch remains open. |

The 80 explorer cells have zero skips, retries or unexpected failures. Current
120 map and 70 foundation cells and full CI pass (67 ordinary Go methods).
Seven model checks pass. Native W03 cache/API (7 inventories / 76 HTTPS
observations), W01 API (9 / 36), W02 graph (8 / 28 fixtures), telemetry/hygiene
and exact-current database/import proof remain scoped separately. Native
lifecycle passed before the final picker-only UI change; unchanged native
inputs are reused with explicit changed-UI context and fresh rendered/CI proof.
No native rerun is invented. Prior resource-overlap and changed-input collection
failures are preserved; final browser acceptance runs serially.

W05 is blocked by P04-W06/source admission. Existing source follow-up remains
parked in OG02; no new human source action is requested. Whole OG11 and its
original full scenarios stay open, so no lessons file is created.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J13–J24/J61: honest postal states, exact coordinate/page/cursor/aggregate limits, multipart bounds, complete-empty/corner results and continuation drift. Corrected Node module resolution and ordered unrounded vertex fixtures retain all original postal assertions.

Current 43-method Node inventory and eight synthetic-workspace cells plus shared
CI/lifecycle/packaging pass; exact commands, input/artifact hashes and retained
first failure are in `evidence/planning/small-agent-64-integration/20261026T025439.802214Z`.
Complete original scenarios below/above remain at their prior outcomes. Final
source/canonical integrity is recorded separately; this adds no native/actual
source/India/device/operator/production or whole-unit acceptance.

## Verified functional regional continuation — 26 October 2026

Nine-item local application batch verified in scope; the existing original
acceptance checkboxes and dependencies remain unchanged. Reuse/selection, exact
commands, source/artifact hashes and first failures are in OG07 implementation.md
and `evidence/P13/regional-functional/20261026T081129.396771Z/report.json`.
Source/private/India/device/operator/production and whole-unit acceptance remain open.


## Selected office-directory lookup, 29 October 2026

`evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json` retains exact independent original rows for110001/560001, unknown000000, typed current release/source hashes, missing geometry422and unchanged existing560001canonical geometry; unknown office status and incomplete adjacency remain explicit. This bounded local read model does not advance P07-T030 or source/national/whole-unit acceptance.


## Selected original geometry locally active — 29 October 2026

Exact source/decision/results: `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`. The approved5,594,865-byte range index matches all19,312prior geometry hashes and all3,340,177coordinates; runtime direct reads pass9independent geographic source PINs. Source-original bytes are not copied, repaired, simplified or admitted. Current8rendered Chromium/Firefox root/subpath postal/common-pin journeys pass exact110001geometry hash, visible boundary pixels/style reconstruction, office/source roles and ordinary regional search/route/recovery. Native source/CLI/range/release/read-failure tests and14sharedCIpass, with focused standalone cancellation/native-test updates recorded separately. The active binary and every referenced web asset match the verified isolated candidate exactly; liveHTTP20cityqueries plus110001/560001original geometry/office oracles and stable pin pass. Point lookup is still regional; adjacency is incomplete; >20,000vertices/1MiB refusal stays. No full original scenario is promoted by this component; current351/507scoped counts/92Maps remain after the separately owned malformed-filter procedure closure.


## P07-T030 actual source sample completion — 3 November2026

Ten targets cover metro/rural/mountain/coast/island, with59original context
features and full-index envelope closure. Source-math/API/geometry/release-state
assertions pass; exact scope/failures/reuse are in `evidence/P07/scenarios/P07-T030/manifest.json`.
No national completeness or active release publication follows from this sample.
