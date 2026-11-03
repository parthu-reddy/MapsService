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

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P04/scenarios/P04-T024/manifest.json). **Category:** negative. **Stable milestone:** P04. **Work:** P04-W06. **Coverage:** R03, R32, U48.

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

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P04/scenarios/P04-T025/manifest.json). **Category:** negative. **Stable milestone:** P04. **Work:** P04-W06. **Coverage:** R02, R03, R07, U02, U14.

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

## Regional owned feature projection — 25 October 2026

- [x] Shared existing config/feature mapper; original small adapter/store limits.
- [x] Disk coordinate index and bounded second-pass NDJSON projection.
- [x] Exact prepared/config/policy and committed-prefix verification before resume.
- [x] Actual killed feature pass after 8,000 committed features; exact fresh/resume.
- [x] Completed retries preserve bytes/timestamps; combined disk quota and ENOSPC.
- [x] 120,002 independently checked geometries/IDs and actual Bengaluru coordinates.
- [x] Measured 88,104,960-byte maximum worker peak under 256 MiB/one CPU.
- [x] Existing nine-group/20-command small native XML/PBF SQL regression.
- [x] Current 204-method Go race CI, eight lifecycle and five packaging cases.
- [ ] Large database staging, engine jobs/builds and full source/India acceptance.

`make osm-stream-test` extends the existing native fixture with seven projection
inventories plus its seven original preparation inventories. Four distinct
projection race methods reuse existing fixture helpers and the extracted mapper;
the existing command privacy test adds projection refusal. Original scenarios,
production admission and whole-unit acceptance retain their existing statuses.
See implementation.md and execution `osm_owned_projection` /
`osm_owned_projection_final_evidence` for current scoped/shared/canonical status.

## Regional inactive PostGIS staging — 25 October 2026

- [x] Separate Go worker and additive migration 0027; original small limits.
- [x] Full read-only source/projection/config/policy hash verification.
- [x] Atomic SQL chunks and durable row/offset/prefix checkpoints.
- [x] Actual process-kill resume, fresh equivalence and completed retry.
- [x] 120,002 exact features, independent SQL geometry/Unicode/grade oracles.
- [x] Actual Bengaluru geometry and exact database-restart payload/geometry.
- [x] Quotas/invalid geometry/lock timeout/cancellation/incomplete isolation.
- [x] Ingest-only privilege refusals and correlated safe failure diagnostics.
- [x] Measured 121,151,488-byte peak under 256 MiB/one CPU.
- [x] Six database, nine small OSM, 207 race/eight lifecycle/five packaging gates.
- [ ] Resumable native engine jobs, measured regional engine builds.
- [ ] National/source/operator admission and original/whole-unit acceptance.

`make osm-staging-test` reuses immutable prepared/projection fixtures after exact
hash verification; `make osm-input-test` preserves the original small SQL suite.
Current scoped evidence and retained first failures are in implementation.md and
execution `osm_regional_staging`. No original scenario status is promoted. Storage
is an engineering accounting bound, not a filesystem reservation; no new actual
PostGIS disk-exhaustion or browser/production acceptance is claimed.

## Bounded native engine job continuation — 25 October 2026

`make engine-jobs-test` verifies the separate Go native Valhalla job consumer of
regional PBF preparation. Nine tiny native inventories include real native-child/
cgroup kill, retained attempt and rebuild, completed output reuse, exact fresh/
resumed graphs, independent 1,735 m route, corruption/identity/no-clobber refusal
and actual filesystem exhaustion. Current shared CI/lifecycle/packaging passes.
See implementation.md and execution `native_engine_jobs` for exact evidence,
coverage/reuse, first failures and canonical/final status. Regional-size builds,
native tile/search adapters, source/national/operator/cartography/publication/
India/device/production/full original/whole-unit acceptance remain open. Recovery
is at native job boundaries; partial internal Valhalla stages are rebuilt.


## Four-item regional engine batch — 25 October 2026

- [x] Connected 224-by-224 synthetic grid: 150,080 elements / 99,904 road segments.
- [x] Measured native build: fresh/recovered 10.999/11.558 s; 267,878,400-byte peak.
- [x] Actual native-child/cgroup kill; failed-attempt retention and exact graph recovery.
- [x] Native deadline/quota refusal, inactive history and strict immutable-policy retries.
- [x] Independent east/north/diagonal routes: 24,306/24,753/49,059 m.
- [x] Eleven native inventories together in 53.452 s; one preparation/compiler closure.
- [x] Exact-current reuse of 214-method CI, eight lifecycle/five packaging cases.
- [x] All 18 uploads/acquired files match prior hashes; original work/scenario scope retained.
- [ ] Native tile/search jobs and actual regional/national/operator/whole-unit acceptance.

Run `make engine-regional-jobs-test`; inspect implementation.md and execution
`native_engine_regional_batch` / `native_engine_regional_batch_final_evidence`
for canonical/final status. This is four related engineering items verified as
one batch, not four newly accepted original work packages. The native accounting
guard has measured overshoot and is not a filesystem reservation. No source,
India/device/production acceptance or post-restart rendered journey is inferred.

## Four-item native tile job batch — 25 October 2026

`make tile-jobs-test` reuses the existing native job harness with a typed pinned
Planetiler selection. Eleven inventories verify actual Java/cgroup interruption,
retained attempts/rebuild, exact completed retry, identity/corruption/deadline/
quota/real ENOSPC refusals and full decoded basemap identity/geometry oracles.
Both fresh/recovered archives have 29 tiles / 36,864 bytes and identical semantics.
Nine current original Valhalla inventories and fresh 215-method CI/eight lifecycle/
five packaging gates pass. First native/shared/focused failures remain separate.
Independent cleanup tests and preservation receipts support the user's storage
request without changing original scenario/admission or whole-unit acceptance.
See implementation.md and execution `native_tile_jobs` / its final-evidence key.
Search jobs and larger builds remain the next separate engineering work.

## Combined search jobs and larger builds — 25 October 2026

Current native composition:
`evidence/P04/search-scale-runs/20261025T175745.401442Z/report.json`.
All 60 inventories pass: tiny tile/routing/search and larger tile/routing/search.
The resumed composition takes 320.359 seconds, reusing exact-current tiny tile
and routing proofs after hashing; this is not a fresh execution of those reused
commands. The current native selections preserve their separate first failures
and have no automatic acceptance retries.

| Selection | Measured workload/output | Peak native worker bytes | Executed native inventory |
| --- | --- | --- | --- |
| Larger routing | 269,400 elements / 358,800 references / 8,279,350 PBF bytes; east/north/diagonal independent routes | 344,375,296 | 11 groups / 76.305 s |
| Larger tiles | 672 source elements / 16 independent copies / 257 decoded tiles / 163,840 archive bytes | 182,788,096 | 11 groups / 24.172 s |
| Larger search | 12,100 POIs plus town; 18,661,388 / 18,661,453-byte recovered/fresh dumps | 459,137,024 | 9 groups / 172.999 s |

Search dumps receive separate actual hashes; native canaries and new-cluster
restore establish exact source/marker identity, without raw dump equality claims.
Routing retains exact fresh/recovered graph bytes. Tiles retain exact decoded
semantic equality and every original per-copy identity/Unicode/zoom/point/hole/
seam assertion. The 36-copy archive remains rejected at 180 > 128 features.
The new metadata oracle uses the observed native five-decimal bounds format;
source geometries, per-tile density and all original smaller budgets remain.

Current shared and final evidence is recorded separately by execution
`native_search_scale_batch` / `native_search_scale_batch_final_evidence` after
those gates finish. No rendered browser, actual source/India/national/operator/
production or original scenario/whole-unit acceptance is inferred. No early
whole-unit lessons file is created.


## Actual Bengaluru development pilot — 26 October 2026

The retained actual 12 MB / 1,676,914-element region passes native tile/routing/search builds, independent source route/POI checks, complete 60-tile decoding and fresh native search-dump restore under measured bounded resources. First failed wrapper and separately verified completed-stage reuse stay distinct. See implementation.md and evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json / evidence/P04/actual-region-verification/20261025T185650.189613Z/report.json. Original durable-worker synthetic-only gates, source manifests, uploads and whole-unit/original scenario states remain intact. No national/coastline/cartographic/India/source/production acceptance follows.


## Supporting selected-source/catalogue verification — 26 October 2026

Eleven native postal cases, eighteen graph/review cases, exact catalogue
candidate/job/review/event/outbox recovery after actual database/process restart,
222 Go race methods, eight lifecycle and five packaging cases pass. Source
mapping uses the selected nine-boundary sample plus 81 actual office rows;
coverage is synthetic and all outputs remain inactive. No new rendered or
authenticated journey, national source admission, whole-unit or production
acceptance is added. Original scenario procedures/statuses remain unchanged.
See implementation.md for preflight, exact commands/hashes and retained failures.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J60: index exact existing Valhalla/Planetiler/Nominatim and larger synthetic commands with inactive scope. No native data import/build, corpus, capacity or source acceptance is rerun or inferred.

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


## Compact named settlement/PIN engineering — 29 October 2026

Approved local candidate: `evidence/acceptance/maps93/20261029T102726.387626Z`. The original India file yields311,001named-node points/38,113,875bytes; independent original city examples verify20exact source IDs/names/coordinates. Loaded point/directory check takes1.392s with127,004,920-byte heap. The office lookup retains165,627distinct source rows/19,586PINs, including230unavailable invalid coordinate pairs. It grants no polygon, neighbour, service-status, country completeness, address or production claim.22national models and all14CIgates pass; full12isolated browser cases pass before a visual PIN-label correction. The following four affected cells/current web build and final activation are tracked in the same continuation. Original procedures and package gates stay open.

Final local result: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. Full12case matrix `evidence/P13/regional-functional/20261029T105038.662053Z/report.json` passed at its retained source closure; after the JSX-only PIN source-label correction, four affected current cells pass at `evidence/P13/regional-functional/20261029T105849.164310Z/report.json`. The current actual binary matches the verified candidate exactly; index.html and every referenced candidate asset match, while19older unreferenced web assets remain retained separately. Active HTTP verifies20original city ID/name/points plus independent110001/560001source-office rows, unknown status/missing geometry, negative queries, regional Canara search and stable pin. Actual local switch: `evidence/P13/regional-lifecycle/20261029T110020.952427Z/report.json`. No source/whole-unit/original procedure is promoted;350/507scoped passes and all93Maps obligations remain.


## Selected original geometry locally active — 29 October 2026

Exact source/decision/results: `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`. The approved5,594,865-byte range index matches all19,312prior geometry hashes and all3,340,177coordinates; runtime direct reads pass9independent geographic source PINs. Source-original bytes are not copied, repaired, simplified or admitted. Current8rendered Chromium/Firefox root/subpath postal/common-pin journeys pass exact110001geometry hash, visible boundary pixels/style reconstruction, office/source roles and ordinary regional search/route/recovery. Native source/CLI/range/release/read-failure tests and14sharedCIpass, with focused standalone cancellation/native-test updates recorded separately. The active binary and every referenced web asset match the verified isolated candidate exactly; liveHTTP20cityqueries plus110001/560001original geometry/office oracles and stable pin pass. Point lookup is still regional; adjacency is incomplete; >20,000vertices/1MiB refusal stays. No full original scenario is promoted by this component; current351/507scoped counts/92Maps remain after the separately owned malformed-filter procedure closure.


## 2 November 2026 — verified independent map-profile regression

Profile5passes14tiny-nativevariants and9completearchiveQAchecks, including exact original ordered boundary geometry, invalid building exclusion, broken relation refusal, strict/quarantine/legacy and split-stage lineage. Two mutated-ledger actualMVTchecks refuse whole-feature exclusions and undeclared-layer leakage. Exact scope/evidence: `evidence/P04/india-display-repair/20261102T082046.173078Z`. First boundary-only native failure, shared race timeout and inventory-recorder failure are retained separately. Current code is verified locally; existing India archive still has1816recordedomissions until a measured country rebuild/QA is authorised and executed. No original case/status/count changes or source/production admission. Java identity/gateway services remain deferred; unrelated Java map-building code is authorised by user amendment18.
