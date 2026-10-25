# OG06 — Detailed validation

**25 October continuation:** the bounded actual-PBF format adapter reuses the
existing inactive preparation/store contract and retains original/derived
lineage. Nine native inventories/20 commands and current CI/lifecycle/packaging
pass. Source/national ingestion and original/whole-unit gates remain open; see
implementation.md and execution `osm_pbf_preparation` for canonical/final status.

**Execution status:** P04-W01–W05 locally verified on tiny synthetic sources. Nine acquired-object/staging, ten postal-domain, eleven quality/review and eight OSM preparation native cases pass. Ten acquired-GeoJSON job native cases also pass. T001–T023, T026 and synthetic T027 pass within their stated engineering scope; other job adapters, actual-source review/admission and production release remain open. [Exact current commands and scope](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P04-W01 | Wrong hash/format/CRS/oversized input rejected before activation | Locally verified; [proof](../../../evidence/P04/P04-W01/manifest.json) |
| P04-W02 | Offices/PINs/parts remain distinct; invalid and missing data reported | Locally verified on tiny synthetic sources; [proof](../../../evidence/P04/P04-W02/manifest.json) |
| P04-W03 | No invalid official feature silently repaired/published | Locally verified; [proof](../../../evidence/P04/P04-W03/manifest.json) |
| P04-W04 | Source/config hashes reproducible; stable feature IDs/categories; grade-separated roads never indiscriminately snapped | Locally verified on tiny synthetic plain XML; [proof](../../../evidence/P04/P04-W04/manifest.json) |
| P04-W05 | Restart after interruption does not duplicate features or damage active data | Locally verified on tiny synthetic acquired GeoJSON jobs; [proof](../../../evidence/P04/P04-W05/manifest.json) |
| P04-W06 | Full QA/rights gates pass; missing originals keep affected production gate open | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P04-T001](#p04-t001) — Checksum mismatch stops before parser or serving mutation | negative | P04-W01 |
| [P04-T002](#p04-t002) — Declared format and malformed payload are rejected safely | negative | P04-W01 |
| [P04-T003](#p04-t003) — Compressed input cannot evade expanded byte budget | security | P04-W01 |
| [P04-T004](#p04-t004) — Archive paths and remote references cannot escape worker | security | P04-W01 |
| [P04-T005](#p04-t005) — CRS conversion preserves canonical geometry | data_quality | P04-W01, P04-W02 |
| [P04-T006](#p04-t006) — Undeclared mixed CRS is not silently assigned | negative | P04-W01, P04-W02 |
| [P04-T007](#p04-t007) — Nonfinite and out-of-range coordinate inputs fail | negative | P04-W01, P04-W03 |
| [P04-T008](#p04-t008) — Office/code/part counts retain postal identities | data_quality | P04-W02 |
| [P04-T009](#p04-t009) — Duplicate source identifiers are reported deterministically | negative | P04-W02 |
| [P04-T010](#p04-t010) — Invalid official boundary is quarantined unchanged | data_quality | P04-W03 |
| [P04-T011](#p04-t011) — Repair structure changes require explicit review | negative | P04-W03 |
| [P04-T012](#p04-t012) — Legitimate holes and disconnected islands are preserved | boundary | P04-W02, P04-W03 |
| [P04-T013](#p04-t013) — Canonical precision is independent of display simplification | data_quality | P04-W03 |
| [P04-T014](#p04-t014) — Geodesic area and length meet independent metric oracle | data_quality | P04-W03 |
| [P04-T015](#p04-t015) — Entire custom geometry coverage differs from centroid test | boundary | P04-W02, P04-W03 |
| [P04-T016](#p04-t016) — Coverage boundary points are admitted but holes are not | boundary | P04-W02 |
| [P04-T017](#p04-t017) — OSM reference completeness protects graph and basemap | data_quality | P04-W04 |
| [P04-T018](#p04-t018) — Nearby grade-separated roads never acquire invented topology | data_quality | P04-W04 |
| [P04-T019](#p04-t019) — Owned POI subset retains stable type-qualified IDs | data_quality | P04-W04 |
| [P04-T020](#p04-t020) — Repeated and concurrent staging jobs are idempotent | concurrency | P04-W05 |
| [P04-T021](#p04-t021) — Interrupted checkpoint resumes without replaying accepted steps | recovery | P04-W05 |
| [P04-T022](#p04-t022) — Disk full cannot partially activate an input release | recovery | P04-W05 |
| [P04-T023](#p04-t023) — Cancellation and parser timeout release bounded resources | performance | P04-W05 |
| [P04-T024](#p04-t024) — Candidate incompatible pointers cannot activate | negative | P04-W06 |
| [P04-T025](#p04-t025) — Missing actual source cannot satisfy production dataset admission | negative | P04-W06 |
| [P04-T026](#p04-t026) — Cleanup targets only failed inactive candidate artefacts | security | P04-W05 |
| [P04-T027](#p04-t027) — Source drift beyond expected changes requires stratified review | data_quality | P04-W03, P04-W06 |

## Reproducible procedures

<a id="p04-t001"></a>
### P04-T001 — Checksum mismatch stops before parser or serving mutation

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W01. **Coverage:** R03, R32, U14, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use input whose bytes do not match its manifest SHA-256.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Submit it for staging and inspect invoked stages.

**Observable pass assertions**

- Checksum rejection occurs before parse/build; active A and original objects remain unchanged.

**Planned evidence**

- `evidence/P04/scenarios/P04-T001/manifest.json`
- `evidence/P04/scenarios/P04-T001/checksum-rejection-report.json`

<a id="p04-t002"></a>
### P04-T002 — Declared format and malformed payload are rejected safely

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W01. **Coverage:** R03, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use HTML masquerading as GeoJSON and truncated JSON with a valid acquisition hash.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run restricted parsing.

**Observable pass assertions**

- 400 malformed format/JSON errors identify candidate input safely; neither payload creates serving records.

**Planned evidence**

- `evidence/P04/scenarios/P04-T002/manifest.json`
- `evidence/P04/scenarios/P04-T002/parser-negative-report.json`

<a id="p04-t003"></a>
### P04-T003 — Compressed input cannot evade expanded byte budget

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** security. **Stable milestone:** P04. **Work:** P04-W01. **Coverage:** R03, R22, U14, U44.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a compressed fixture below upload limit whose expanded bytes exceed the adopted limit.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Submit to the restricted worker and inspect peak allocations/stage state.

**Observable pass assertions**

- 413 PAYLOAD_TOO_LARGE stops expansion before uncontrolled allocation; candidate is rejected with size reason and no active mutation.

**Planned evidence**

- `evidence/P04/scenarios/P04-T003/manifest.json`
- `evidence/P04/scenarios/P04-T003/decompression-limit-report.json`

<a id="p04-t004"></a>
### P04-T004 — Archive paths and remote references cannot escape worker

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** security. **Stable milestone:** P04. **Work:** P04-W01. **Coverage:** R03, R23, U14, U46.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- If archive/reference import is enabled, use ../ entries, absolute paths and a URL to a fixture internal service.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run import with filesystem/network observations.

**Observable pass assertions**

- No outside-path writes or arbitrary outbound fetch occur; disabled formats are explicitly rejected.

**Planned evidence**

- `evidence/P04/scenarios/P04-T004/manifest.json`
- `evidence/P04/scenarios/P04-T004/parser-isolation-report.json`

<a id="p04-t005"></a>
### P04-T005 — CRS conversion preserves canonical geometry

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W01, P04-W02. **Coverage:** R02, R13, U04, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use correctly declared EPSG:4326 and projected representations of independently known test points/polygon.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Import through explicit transformations and inspect canonical/3857 derivatives.

**Observable pass assertions**

- Canonical SRID/order and coordinates match the independent oracle within frozen tolerance; display derivative cannot replace canonical data.

**Planned evidence**

- `evidence/P04/scenarios/P04-T005/manifest.json`
- `evidence/P04/scenarios/P04-T005/crs-conversion-report.json`

<a id="p04-t006"></a>
### P04-T006 — Undeclared mixed CRS is not silently assigned

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W01, P04-W02. **Coverage:** R02, R13, U04, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use mixed/ambiguous CRS records with apparently plausible coordinate ranges.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt candidate ingestion without a documented source interpretation.

**Observable pass assertions**

- Unresolved records are quarantined/rejected; no guess based only on numeric range is published.

**Planned evidence**

- `evidence/P04/scenarios/P04-T006/manifest.json`
- `evidence/P04/scenarios/P04-T006/ambiguous-crs-report.json`

<a id="p04-t007"></a>
### P04-T007 — Nonfinite and out-of-range coordinate inputs fail

**Status:** locally verified in synthetic acquired-object/staging and postal domain CRS integration; QA command coordinate rejection is also verified; actual-source admission remains open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W01, P04-W03. **Coverage:** R13, U04, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use NaN/Infinity, longitude beyond 180 and latitude beyond 90 fixture values.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run geometry admission and inspect errors/work limits.

**Observable pass assertions**

- Invalid coordinates are rejected with record/field diagnostics; no silently swapped/clamped canonical coordinates appear.

**Planned evidence**

- `evidence/P04/scenarios/P04-T007/manifest.json`
- `evidence/P04/scenarios/P04-T007/coordinate-invalidity-report.json`

<a id="p04-t008"></a>
### P04-T008 — Office/code/part counts retain postal identities

**Status:** locally verified in native synthetic postal candidate import; actual-source review/admission gates stay open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W02. **Coverage:** R07, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use one PIN with two offices and two boundary parts, a retired code and a directory-only code.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Ingest and inspect normalized entities/counts/provenance.

**Observable pass assertions**

- Entity/part counts match fixture ledger; missing geometry and retired status remain explicit; no synthetic polygon is invented.

**Planned evidence**

- `evidence/P04/scenarios/P04-T008/manifest.json`
- `evidence/P04/scenarios/P04-T008/postal-entity-report.json`

<a id="p04-t009"></a>
### P04-T009 — Duplicate source identifiers are reported deterministically

**Status:** locally verified in native synthetic postal candidate import; actual-source review/admission gates stay open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W02. **Coverage:** R03, R07, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use conflicting records sharing a source feature ID and two legitimate parts sharing one postal code.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Ingest candidate and inspect duplicate findings.

**Observable pass assertions**

- Conflicting source IDs are rejected/quarantined; legitimate same-code parts remain distinguishable; no last-write-wins loss occurs.

**Planned evidence**

- `evidence/P04/scenarios/P04-T009/manifest.json`
- `evidence/P04/scenarios/P04-T009/duplicate-identity-report.json`

<a id="p04-t010"></a>
### P04-T010 — Invalid official boundary is quarantined unchanged

**Status:** locally verified in bounded native synthetic quality/review; actual-source review/admission stays open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W03. **Coverage:** R03, R13, U19, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a bow-tie official-labelled fixture with known original hash.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run QA and candidate repair generation.

**Observable pass assertions**

- Original bytes persist; invalidity is recorded; repaired derivative stays unpublished pending explicit review.

**Planned evidence**

- `evidence/P04/scenarios/P04-T010/manifest.json`
- `evidence/P04/scenarios/P04-T010/official-repair-review-report.json`

<a id="p04-t011"></a>
### P04-T011 — Repair structure changes require explicit review

**Status:** locally verified in bounded native synthetic quality/review; actual-source review/admission stays open. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W03. **Coverage:** R13, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a self-crossing polygon whose repair creates multiple parts.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare original, preview and proposed derivative; decline review.

**Observable pass assertions**

- No automatic publication occurs; changed topology/area/part count are visible and decline preserves prior release.

**Planned evidence**

- `evidence/P04/scenarios/P04-T011/manifest.json`
- `evidence/P04/scenarios/P04-T011/repair-structure-report.json`

<a id="p04-t012"></a>
### P04-T012 — Legitimate holes and disconnected islands are preserved

**Status:** locally verified in native synthetic postal candidate import; actual-source review/admission gates stay open. **Category:** boundary. **Stable milestone:** P04. **Work:** P04-W02, P04-W03. **Coverage:** R02, R07, R13, U04, U14, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use valid postal/coverage geometries with a hole and separated island component.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Normalize/import and query independently chosen interior/hole/island points.

**Observable pass assertions**

- Hole remains excluded and island remains included; normalization does not fill or delete valid components.

**Planned evidence**

- `evidence/P04/scenarios/P04-T012/manifest.json`
- `evidence/P04/scenarios/P04-T012/multipart-hole-report.json`

<a id="p04-t013"></a>
### P04-T013 — Canonical precision is independent of display simplification

**Status:** locally verified in bounded native synthetic quality/review; actual-source review/admission stays open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W03. **Coverage:** R08, R13, U04, U16, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a tiny positive common edge that disappears under an intentionally simplified derivative.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build display geometry and inspect adjacency input/canonical hash.

**Observable pass assertions**

- Canonical vertices/edge are retained; derivative is explicitly labelled and never used as canonical adjacency input.

**Planned evidence**

- `evidence/P04/scenarios/P04-T013/manifest.json`
- `evidence/P04/scenarios/P04-T013/precision-lineage-report.json`

<a id="p04-t014"></a>
### P04-T014 — Geodesic area and length meet independent metric oracle

**Status:** locally verified in bounded native synthetic quality/review; actual-source review/admission stays open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W03. **Coverage:** R09, R13, U04, U18, U24.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use two-latitude fixtures with expected values from an independent geodesic calculation.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Calculate area/length and compare using the frozen numerical tolerance.

**Observable pass assertions**

- Reported m²/metres match oracle; no degree-unit or Web Mercator substitute passes.

**Planned evidence**

- `evidence/P04/scenarios/P04-T014/manifest.json`
- `evidence/P04/scenarios/P04-T014/metric-accuracy-report.json`

<a id="p04-t015"></a>
### P04-T015 — Entire custom geometry coverage differs from centroid test

**Status:** locally verified in native synthetic postal candidate import; actual-source review/admission gates stay open. **Category:** boundary. **Stable milestone:** P04. **Work:** P04-W02, P04-W03. **Coverage:** R02, R13, U04, U25.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a polygon whose centroid is inside but one component crosses coverage and a hole-contained shape.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run canonical coverage admission.

**Observable pass assertions**

- Each unsupported part is detected; whole geometry must be covered and no silent clipping occurs.

**Planned evidence**

- `evidence/P04/scenarios/P04-T015/manifest.json`
- `evidence/P04/scenarios/P04-T015/coverage-shape-report.json`

<a id="p04-t016"></a>
### P04-T016 — Coverage boundary points are admitted but holes are not

**Status:** locally verified in native synthetic postal candidate import; actual-source review/admission gates stay open. **Category:** boundary. **Stable milestone:** P04. **Work:** P04-W02. **Coverage:** R02, R07, U02, U22.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use exact outer-boundary, hole-boundary, hole-interior and island-interior point fixtures.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Query the proposed coverage contract for each location.

**Observable pass assertions**

- Outer/island cases follow covers semantics; hole interior is out; boundary semantics are documented and consistent.

**Planned evidence**

- `evidence/P04/scenarios/P04-T016/manifest.json`
- `evidence/P04/scenarios/P04-T016/coverage-point-report.json`

<a id="p04-t017"></a>
### P04-T017 — OSM reference completeness protects graph and basemap

**Status:** locally verified on tiny synthetic OSM XML by eight native cases; exact input preservation and owned candidate indexes only. Actual-source/PBF admission and engine builds remain separate. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W04. **Coverage:** R03, R18, U06, U32, U35.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a fixture extract missing a way node or restriction-relation member.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Prepare graph/basemap/search inputs and inspect completeness report.

**Observable pass assertions**

- Missing references are identified before accepted build; data are not silently converted into disconnected or unlawful routes.

**Planned evidence**

- `evidence/P04/scenarios/P04-T017/manifest.json`
- `evidence/P04/scenarios/P04-T017/osm-reference-report.json`

<a id="p04-t018"></a>
### P04-T018 — Nearby grade-separated roads never acquire invented topology

**Status:** locally verified on tiny synthetic OSM XML by eight native cases; exact input preservation and owned candidate indexes only. Actual-source/PBF admission and engine builds remain separate. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W04. **Coverage:** R18, U32, U35, U37.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a flyover and service road separated vertically with nodes under 2 m apart.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Prepare graph inputs with the declared transformation rules.

**Observable pass assertions**

- No arbitrary proximity snapping joins roads; original topology/access/turn relation evidence remains intact.

**Planned evidence**

- `evidence/P04/scenarios/P04-T018/manifest.json`
- `evidence/P04/scenarios/P04-T018/grade-separation-report.json`

<a id="p04-t019"></a>
### P04-T019 — Owned POI subset retains stable type-qualified IDs

**Status:** locally verified on tiny synthetic OSM XML by eight native cases; exact input preservation and owned candidate indexes only. Actual-source/PBF admission and engine builds remain separate. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W04. **Coverage:** R03, R35, U06.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a node and way with the same numeric ID, missing category/name fields and a changed release.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build the public subset and compare IDs/source references.

**Observable pass assertions**

- Type-qualified records do not collide; unknown fields remain explicit and source/release mapping is stable.

**Planned evidence**

- `evidence/P04/scenarios/P04-T019/manifest.json`
- `evidence/P04/scenarios/P04-T019/poi-input-report.json`

<a id="p04-t020"></a>
### P04-T020 — Repeated and concurrent staging jobs are idempotent

**Status:** locally verified on bounded synthetic acquired-GeoJSON jobs. Local/cross-workspace locks and completed/lost-response retry preserve exact features and stable output hashes. Actual-source/admission, other adapters and production acceptance remain separate. **Category:** concurrency. **Stable milestone:** P04. **Work:** P04-W05. **Coverage:** R03, R32, U14, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Submit identical source checksum/config jobs concurrently.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect features, release identities, checkpoints and job histories.

**Observable pass assertions**

- One equivalent staged result or explicit lock/deduplication occurs; no duplicate records or active-pointer race occurs.

**Planned evidence**

- `evidence/P04/scenarios/P04-T020/manifest.json`
- `evidence/P04/scenarios/P04-T020/job-idempotency-report.json`

<a id="p04-t021"></a>
### P04-T021 — Interrupted checkpoint resumes without replaying accepted steps

**Status:** locally verified on bounded synthetic acquired-GeoJSON jobs. Actual SIGKILL after parsed checkpoint retains interruption; parser file hash/mtime is unchanged and output matches clean build. Lost DB commit acknowledgement is reconciled. Actual-source/admission, other adapters and production acceptance remain separate. **Category:** recovery. **Stable milestone:** P04. **Work:** P04-W05. **Coverage:** R03, R24, R32, U14, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Stop a staging job after a durable checkpoint and before the next build completes.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Resume from its recorded checkpoint and compare output hash with a clean deterministic build.

**Observable pass assertions**

- Output is equivalent without duplicates; incomplete artefacts remain inactive and job history retains interruption.

**Planned evidence**

- `evidence/P04/scenarios/P04-T021/manifest.json`
- `evidence/P04/scenarios/P04-T021/checkpoint-resume-report.json`

<a id="p04-t022"></a>
### P04-T022 — Disk full cannot partially activate an input release

**Status:** locally verified on bounded synthetic acquired-GeoJSON jobs. Actual 2 MiB tmpfs ENOSPC produces explicit failure; owned-fill reclamation and retry succeed with live synthetic serving A unchanged. Actual-source/admission, other adapters and production acceptance remain separate. **Category:** recovery. **Stable milestone:** P04. **Work:** P04-W05. **Coverage:** R03, R24, R32, U14, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Fill candidate scratch volume during staging/build while A serves requests.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Observe failure; reclaim only candidate-owned inactive scratch and retry.

**Observable pass assertions**

- A remains unchanged/available; candidate is failed with resource evidence; no unrelated or original files are deleted.

**Planned evidence**

- `evidence/P04/scenarios/P04-T022/manifest.json`
- `evidence/P04/scenarios/P04-T022/disk-full-recovery-report.json`

<a id="p04-t023"></a>
### P04-T023 — Cancellation and parser timeout release bounded resources

**Status:** locally verified on bounded synthetic acquired-GeoJSON jobs. SIGTERM, SQL deadline and separate decoded-input parser deadline terminate with explicit states; no orphaned SQL remains and locks/slots are reusable. Actual-source/admission, other adapters and production acceptance remain separate. **Category:** performance. **Stable milestone:** P04. **Work:** P04-W05. **Coverage:** R03, R22, U14, U44.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use an expensive geometry fixture and adopted worker/time/vertex limits.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Cancel one job and exceed another job’s timeout; inspect workers, locks and memory.

**Observable pass assertions**

- Both stop within adopted limits with explicit status; no orphaned expensive SQL/parser work continues.

**Planned evidence**

- `evidence/P04/scenarios/P04-T023/manifest.json`
- `evidence/P04/scenarios/P04-T023/ingestion-budget-report.json`

<a id="p04-t024"></a>
### P04-T024 — Candidate incompatible pointers cannot activate

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W06. **Coverage:** R03, R32, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Pair boundary B with adjacency A or an unsupported graph/tile schema version.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run compatibility/promotion checks.

**Observable pass assertions**

- Incompatible candidate remains inactive with exact mismatch IDs; serving A is unaffected.

**Planned evidence**

- `evidence/P04/scenarios/P04-T024/manifest.json`
- `evidence/P04/scenarios/P04-T024/release-compatibility-report.json`

<a id="p04-t025"></a>
### P04-T025 — Missing actual source cannot satisfy production dataset admission

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P04. **Work:** P04-W06. **Coverage:** R02, R03, R07, U02, U14.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Complete synthetic pipeline checks but omit official original/licence/QA approval.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt India-source admission and inspect release manifest.

**Observable pass assertions**

- Engineering fixture results remain valid as fixtures; actual India production gate stays blocked and source provenance is never invented.

**Planned evidence**

- `evidence/P04/scenarios/P04-T025/manifest.json`
- `evidence/P04/scenarios/P04-T025/production-admission-blocker.json`

<a id="p04-t026"></a>
### P04-T026 — Cleanup targets only failed inactive candidate artefacts

**Status:** locally verified on bounded synthetic acquired-GeoJSON jobs. Exact owner/status/exclusive lock and allowlisted cleanup retain histories and original/prior/active/unrelated sentinels; symlink/foreign-owner/succeeded cleanup reject. Actual-source/admission, other adapters and production acceptance remain separate. **Category:** security. **Stable milestone:** P04. **Work:** P04-W05. **Coverage:** R03, R24, R32, U14, U48.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Place active, prior, original and unrelated sentinel objects next to candidate-owned scratch.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run documented inactive cleanup with a candidate ID.

**Observable pass assertions**

- Only eligible candidate scratch is removed; shared originals, active/prior release objects and sentinel state remain checksummed.

**Planned evidence**

- `evidence/P04/scenarios/P04-T026/manifest.json`
- `evidence/P04/scenarios/P04-T026/cleanup-scope-report.json`

<a id="p04-t027"></a>
### P04-T027 — Source drift beyond expected changes requires stratified review

**Status:** locally verified in bounded native synthetic quality/review; actual-source review/admission stays open. **Category:** data_quality. **Stable milestone:** P04. **Work:** P04-W03, P04-W06. **Coverage:** R02, R03, U02, U14, U19.

**Preconditions**

- Use inactive staging release B and an already active, checksum-recorded release A; use deterministic parser/geometry fixtures and keep original objects immutable.
- Use a new release with missing island stratum, changed state IDs and a large code-count delta.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare to admitted release and reviewed actual-source sample.

**Observable pass assertions**

- Differences have record/geography-specific findings and explicit review; a successful parser does not auto-admit a degraded release.

**Planned evidence**

- `evidence/P04/scenarios/P04-T027/manifest.json`
- `evidence/P04/scenarios/P04-T027/release-delta-review.json`

## Participating procedures owned elsewhere

- [XC-T007 — Failed import under live request load](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t007); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## Regional streaming continuation — 25 October 2026

P04-W04/W05 disk-backed PBF preparation adds sorted type/ID indices, complete
forward/cyclic reference checks, exact source/manifest/budget pins, fsynced block
checkpoints, exclusive process ownership and inactive native build inputs.
`make osm-stream-test` owns process-kill/fresh/retry/actual-source/ENOSPC/resource
verification; the original XML/PBF native suite retains projection/SQL coverage.
See implementation.md and execution `osm_pbf_stream_preparation` for current
verification. Original scenarios and whole-unit acceptance remain unchanged.

- [x] Regional reference-checking stream and disk index implementation.
- [x] Durable block resume, prefix integrity and exclusive worker ownership.
- [x] Independently encoded 120,002-element / 80,004-reference regional fixture.
- [x] Actual killed process and exact fresh/resumed artifact comparison.
- [x] Actual Bengaluru derivative/parent and real tmpfs ENOSPC refusal.
- [x] Measured one-CPU / 256 MiB capped native worker.
- [ ] Large owned-feature projection/database staging and build-job integration.
- [ ] Full regional/national engine builds, coastline/cartography and publication.
- [ ] Source rights/quality/admission, national operator and production gates.
