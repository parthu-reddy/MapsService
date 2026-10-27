# OG03 — Detailed validation

## Native local PostGIS default — 24 October 2026 (runtime verified)

The user's two follow-up screenshots showed the diagnostic ARM64 image was unused
while ordinary fixtures still launched the original AMD64 pin. The diagnostic had
not changed a default. The current local default now uses the exact preserved
native ARM64 digest `0795fed364c3e293ece17ed8d4ff05884407f43a14a29068fd5afb98b7f0abdf`.
Compose and direct permission/control/delivery/recovery launches select ARM64.
No existing database volume was converted or recreated; unrelated jobs/resources
and the original AMD64 technology/production compatibility candidates are retained.
The old image keeps its badge in Docker's image inventory even when unused.

Read COMMON-PITFALLS CP-006/007/009/018/023, this owner's plan/checklist/validation,
P00-W05 and OG01's completed observations. The [coverage/reuse/runtime preflight](../../../evidence/P02/postgis-native-rollout/20261024T025122.730487Z/preflight.md)
selects existing infrastructure/domain and rendered journeys without duplicating
application value tests. No new application test was needed: no Go/TypeScript
behavior changed. Exact native image/archive identity is a separate infrastructure
check. Both old architectures' diagnostic results remain historical and do not
prove the earlier timeout cause. A minor read-only null evidence-pointer lookup
was corrected before writes; its note is retained with the rollout evidence.

[The current serial verification](../../../evidence/P02/postgis-native-verification/20261024T025926.694823Z/report.json)
passes immutable image/archive restoration; actual SQL/Martin tile interoperability;
six database cases / 25 migrations; ten permission, ten control, thirteen delivery
and five recovery cases; metadata and saved-route restart; native road and area
fixtures; **four selected existing Chromium editor journeys**; eight lifecycle
cases with its required current CI; and five packaging cases. Original limits,
assertions and fixture ownership remain. The earlier 174 browser results retain
their AMD64 configuration and are not fresh ARM64 executions. Native/Chromium
smoke proof does not repeat the full browser/path/device matrix.

`python3 scripts/dev/native_postgis.py --restore` verifies the complete archive
SHA-256 before loading it and checks the resulting immutable ARM64 image.
[The native guide](../../../docs/development/NATIVE-POSTGIS.md) records archive
restoration, explicit AMD64 compatibility probes and remaining production limits.
The archive reproduces the tested image bits; a package rebuild is not claimed
byte-identical. No published Docker Hub image is assumed for this local artifact.

[Canonical recording](../../../evidence/P02/postgis-native-acceptance/20261024T033535.437922Z/receipt.json)
passes with 95 exact predecessor source continuations. The final integrity report
is linked by `native_postgis_final_evidence` in execution state; check its status.
This supporting correction admits only the local fixture default. W07, whole-P02,
original device/source/India/operator/production acceptance remain open. Main maps
work stays P10-W03/OG19; no whole-unit lessons or new human resource is due.

**Execution status:** P02-W01 compatibility, W04 routing, W05 metadata, W06 topology/geodesy and W08 typed native controls locally verified; full phase and remaining scenario acceptance remain open. See [implementation.md](implementation.md) and the actual evidence index at `evidence/P02/PROGRESS.json`. The scenario procedures below remain the required acceptance contract, with actual accepted scenario evidence recorded in execution/STATE.json; supporting startup/typecheck/browser probes alone do not establish other scenarios.

## Actual editor browser run

On 2026-10-19 the ChatGPT in-app browser opened `http://127.0.0.1:8765/`.
All interactions used `cua_repl`: rendered controls, actual native drag/right
click and native keyboard input. Geometry was read from the page's canonical
JSON; no application state was injected. Candidate versions remain MapLibre
6.15.0, Terra Draw 1.38.0 and adapter 1.5.0.

- Raw observations, failed attempts, screenshots and console logs:
  `evidence/P02/editor-browser/20261019T070037508Z/`.
- Final build: `evidence/P02/editor-preview-builds/20261019T065720.434010Z/report.json`.
- Independent saved-observation verification: **44/44 passed** in
  `evidence/P02/editor-browser-verification/20261019T070156.163504Z/report.json`.
- Six composition, one overlay-preservation and six vertex-operation tests:
  **13/13 passed**. Actual browser interactions are separate from those tests.
- Final run console warnings/errors: **zero**. The older style-source exception
  is retained in the complete log and is not erased by the filtered final log.

| Contract | Actual scope and remaining acceptance |
|---|---|
| P02-T004 | Existing polygon/hole coordinates and arbitrary metadata survive reload. The known hole point stays excluded; independent rectangle arithmetic yields 0.000168 square degrees within 1e-14 tolerance. This is a planar fixture oracle, not a geodesic area measurement. Creating a new exterior/hole through drawing controls remains open. |
| P02-T005 | Actual midpoint insertion, vertex drag, right-click deletion, undo, serialization/reload and post-style dragging passed. Untouched component coordinates, hole, metadata and feature ID remain exact; a known gap point stays outside all components. Durable per-component identity across a new revision is still absent and remains open. |
| P02-T006 | Unsaved vertex edit → delete → undo → style change → redo → undo → further drag → undo → reload follows exact observed geometry. Repeated styles retain sources/history; no new console exception. Complete drawing lifecycle and prerequisite acceptance remain open. |
| P02-T007 | Actual keyboard-only path: Space opens native selector, Down/Return chooses hole, Tab reaches selection/form, type coordinates, Return applies, Tab/Return inserts/removes vertices and undoes each change. Exact hole-only changes and undo passed. Both labelled vertex buttons are at least 44 pixels high. A 390 × 844 layout has a 390 × 371 map with no horizontal overflow. Physical touch remains unexecuted. |
| Additional adverse checks | Empty and out-of-range longitude are rejected by actual input validity and leave geometry unchanged. Save/reload clears history; Undo reports no history and leaves geometry intact. |

Observed fixes: history classes are now explicitly configured; style transforms
retain this preview's canonical and editor-owned sources/layers; the narrow
layout places the map above scrollable controls and fits the fixture. Numeric
fields accept the adapter's nine-decimal coordinates. A collapsed native select
did not react to locator End/ArrowDown; the final keyboard test used the actual
native open-menu sequence and verified the chosen label before editing.

The user clarified support for Android, iPhone/iPad and desktop web browsers.
This is a product requirement, not physical-device evidence. The shared editor
now offers labelled insert/remove buttons alongside coordinate inputs. The
actual narrow-viewport run inserts the independently expected [77.615, 12.97]
midpoint and removes/undoes it without altering another component. Removing a
triangle vertex is rejected without adding undo history. The existing P12-W05
Chromium/Firefox/WebKit/real-mobile matrix remains required.

The new button run initially failed because an arithmetic midpoint acquired
extra binary floating-point digits. Generated points now use the adapter's
nine-decimal precision; an actual registered candidate-validator regression
checks this boundary. Unrepresentable tiny splits reject explicitly. Failure:
`evidence/P02/editor-browser/20261019T065509470Z/`.

A subsequent collector run saved an empty aggregate after a REPL array binding
was reassigned. Its verifier failure is retained at
`evidence/P02/editor-browser/20261019T065742582Z/`; it is not counted as a pass.
The final run records each of its 37 observations to disk immediately and
checks aggregate/individual equality. The earlier 30-check run remains
historical evidence under `20261019T063414752Z`; the current checks use the new
build and newly observed UI sequence.

These results support the technology decision. They do **not** accept whole
P02 scenarios/work packages, real cartographic rendering, asset-network audit,
server topology rules, persistence, publication or India-source coverage.
The following original scenario procedures remain the required acceptance
contract. Physical device steps are in [human-responsibility.md](HumanResponsibility/human-responsibility.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P02-W01 | Images start; extension/client/format compatibility passes | Locally verified: recorded native arm64/emulated amd64 matrix, decoded SQL/archive interoperability, browser declaration pair and three Go cells; final W07 remains open |
| P02-W02 | Tiles decode; roads/labels render; asset network stays operator-controlled | Locally verified: native tiles, matching style/fonts, five browser projects and local runtime network; combined evidence below, not a fresh full-suite result |
| P02-W03 | Polygon, holes, parts, vertex edits, undo, touch and style switching preserve geometry | Historical desktop pointer/keyboard run: 44/44 assertions. New document/native-mode tests: 30 total; stable identities and explicit ring/part lifecycle implemented in separate preview on 8785. Current browser lifecycle is verified from combined evidence; physical touch acceptance remains open |
| P02-W04 | Endpoint names, coordinate precision, profiles and ordered graph bindings verified | Locally verified: actual native routes/matrix/protobuf walks, repeated/partial directed edges and ambiguity guards; 23 native assertions |
| P02-W05 | Diverse arbitrary records attach only to intended subjects/sections and matched route intervals | Locally verified: immutable generic prototype store, exact directed interval enrichment and saved-path scope; 23 native assertions |
| P02-W06 | GEO fixture outcomes exact; no tolerance-created adjacency | Locally verified: 19 cases / 38 directions, six independent metric checks, 21 bounded plans; no national capacity |
| P02-W07 | No dependency/engine/editor choice depends solely on the input report's assertions | Not run |
| P02-W08 | Vehicle/profile rules, polygon exclusions and advertised segment-cost controls act before pathfinding; unsupported required controls stay open, not silently removed | Locally verified: 50 actual native checks plus race-tested approval/time/graph/revision/withdrawal and legality gates. Weak initial route oracle invalidated; corrected proof explicitly excludes forbidden corridor |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P02-T001](#p02-t001) — Pinned dependency pair starts on each target architecture | compatibility | P02-W01 |
| [P02-T002](#p02-t002) — Tiny archive contains real agreed cartographic layers | happy_path | P02-W02 |
| [P02-T003](#p02-t003) — Experiment assets load without public third-party runtime calls | security | P02-W02 |
| [P02-T004](#p02-t004) — Editor hole round-trip preserves excluded interior | data_quality | P02-W03 |
| [P02-T005](#p02-t005) — Multipart editing preserves disconnected parts | boundary | P02-W03 |
| [P02-T006](#p02-t006) — Undo and style-switch preserve an unfinished edit | recovery | P02-W03 |
| [P02-T007](#p02-t007) — Touch and keyboard alternatives support essential geometry edits | compatibility | P02-W03 |
| [P02-T008](#p02-t008) — Routing adapter verifies actual endpoint names and units | compatibility | P02-W04 |
| [P02-T009](#p02-t009) — Ordered directed fractions retain graph identity | data_quality | P02-W04 |
| [P02-T010](#p02-t010) — Noisy matching flags parallel-road ambiguity | negative | P02-W04 |
| [P02-T011](#p02-t011) — Partial road metadata enriches only traversed interval | data_quality | P02-W05 |
| [P02-T012](#p02-t012) — Arbitrary fields survive template-free round trip | happy_path | P02-W05 |
| [P02-T013](#p02-t013) — Same-endpoint alternate paths do not share route-only records | data_quality | P02-W05 |
| [P02-T014](#p02-t014) — Postal micro-gap is not created adjacency | boundary | P02-W06 |
| [P02-T015](#p02-t015) — Metre diagnostics remain latitude-correct | data_quality | P02-W06 |
| [P02-T016](#p02-t016) — Spatial sample records cold and warm costs separately | performance | P02-W06 |
| [P02-T017](#p02-t017) — Vehicle/profile constraints act before pathfinding | happy_path | P02-W08 |
| [P02-T018](#p02-t018) — Polygon exclusion changes a known corridor choice | happy_path | P02-W08 |
| [P02-T019](#p02-t019) — Unsupported advertised road-cost rule blocks the decision | negative | P02-W08 |
| [P02-T020](#p02-t020) — Control withdrawal and graph mismatch prevent stale execution | recovery | P02-W08 |
| [P02-T021](#p02-t021) — Descriptive route key never becomes native engine option | security | P02-W05, P02-W08 |
| [P02-T022](#p02-t022) — ADR lock waits for essential failed experiments | negative | P02-W07 |

## Reproducible procedures

<a id="p02-t001"></a>
### P02-T001 — Pinned dependency pair starts on each target architecture

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P02. **Work:** P02-W01. **Coverage:** R01, R23, U05, U46.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use proposed arm64 development and amd64 production candidates with exact digests.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Start each supported matrix cell; inspect extension/client/archive versions.

**Observable pass assertions**

- Supported cells start and interoperate; failed/untested cells remain unsupported/open rather than inheriting another architecture’s result.

**Planned evidence**

- `evidence/P02/scenarios/P02-T001/manifest.json`
- `evidence/P02/scenarios/P02-T001/dependency-matrix.json`

<a id="p02-t002"></a>
### P02-T002 — Tiny archive contains real agreed cartographic layers

**Status:** planned / not run. **Category:** happy_path. **Stable milestone:** P02. **Work:** P02-W02. **Coverage:** R04, R06, U05, U06.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a tiny profile fixture with hand-listed roads, water, buildings and labels.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build archive; serve through Martin; decode selected tiles.

**Observable pass assertions**

- Expected source layers, IDs, geometry and property types exist; nonzero file size alone is insufficient.

**Planned evidence**

- `evidence/P02/scenarios/P02-T002/manifest.json`
- `evidence/P02/scenarios/P02-T002/decoded-archive-report.json`

<a id="p02-t003"></a>
### P02-T003 — Experiment assets load without public third-party runtime calls

**Status:** planned / not run. **Category:** security. **Stable milestone:** P02. **Work:** P02-W02. **Coverage:** R01, R04, U01, U05.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a test browser with outbound map/font vendor requests denied.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Render the tiny archive/style and capture all asset requests.

**Observable pass assertions**

- Roads/labels remain usable using operator assets; any undocumented remote dependency fails the experiment.

**Planned evidence**

- `evidence/P02/scenarios/P02-T003/manifest.json`
- `evidence/P02/scenarios/P02-T003/network-audit.har`

<a id="p02-t004"></a>
### P02-T004 — Editor hole round-trip preserves excluded interior

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P02. **Work:** P02-W03. **Coverage:** R11, R13, U23, U25.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a simple polygon and an inner hole with a known inside-hole point.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Draw/save/reload the shape through the candidate editor adapter.

**Observable pass assertions**

- Hole remains a separate interior ring and the known point remains excluded; area matches the independent oracle.

**Planned evidence**

- `evidence/P02/scenarios/P02-T004/manifest.json`
- `evidence/P02/scenarios/P02-T004/editor-hole-report.json`

<a id="p02-t005"></a>
### P02-T005 — Multipart editing preserves disconnected parts

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P02. **Work:** P02-W03. **Coverage:** R11, R13, U23, U25.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use two disconnected polygon components.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Add/edit/remove vertices on one component; serialise and reload.

**Observable pass assertions**

- The untouched component and component identity/geometry remain intact; no accidental connecting segment appears.

**Planned evidence**

- `evidence/P02/scenarios/P02-T005/manifest.json`
- `evidence/P02/scenarios/P02-T005/editor-multipart-report.json`

<a id="p02-t006"></a>
### P02-T006 — Undo and style-switch preserve an unfinished edit

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P02. **Work:** P02-W03. **Coverage:** R11, U23, U24.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Start an unsaved vertex edit and record the intended geometry sequence.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Undo/redo; switch map style; finish the edit.

**Observable pass assertions**

- Undo history and draft geometry follow the recorded sequence; style reconstruction does not drop or duplicate rings.

**Planned evidence**

- `evidence/P02/scenarios/P02-T006/manifest.json`
- `evidence/P02/scenarios/P02-T006/editor-recovery-report.json`

<a id="p02-t007"></a>
### P02-T007 — Touch and keyboard alternatives support essential geometry edits

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P02/scenarios/P02-T007/manifest.json). **Category:** compatibility. **Stable milestone:** P02. **Work:** P02-W03. **Coverage:** R11, R30, U23, U24.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a touch device and keyboard-only input path supported by the proposed adapter.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Select a shape, adjust a vertex and undo without pointer-only gestures.

**Observable pass assertions**

- Required operations have operable controls or a documented tested alternative; a missing essential capability keeps the adapter decision open.

**Planned evidence**

- `evidence/P02/scenarios/P02-T007/manifest.json`
- `evidence/P02/scenarios/P02-T007/editor-input-matrix.json`

<a id="p02-t008"></a>
### P02-T008 — Routing adapter verifies actual endpoint names and units

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P02. **Work:** P02-W04. **Coverage:** R16, R21, U32, U33, U35, U40.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a tiny directed graph with independently measured distances and expected action mappings.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Call calculate/match/matrix via candidate adapter and inspect raw engine responses.

**Observable pass assertions**

- Adapter maps pinned native endpoints, coordinate order and units correctly; undocumented endpoint aliases do not count as proof.

**Planned evidence**

- `evidence/P02/scenarios/P02-T008/manifest.json`
- `evidence/P02/scenarios/P02-T008/engine-contract-report.json`

<a id="p02-t009"></a>
### P02-T009 — Ordered directed fractions retain graph identity

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P02. **Work:** P02-W04. **Coverage:** R18, U35, U37.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a route traversing partial first/last edges and repeating one edge.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Extract edge walk and serialise graph IDs as JSON strings.

**Observable pass assertions**

- Order, direction, entry/exit fractions and graph release are retained; identifiers above JavaScript safe integer range are not rounded.

**Planned evidence**

- `evidence/P02/scenarios/P02-T009/manifest.json`
- `evidence/P02/scenarios/P02-T009/edge-walk-report.json`

<a id="p02-t010"></a>
### P02-T010 — Noisy matching flags parallel-road ambiguity

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P02. **Work:** P02-W04. **Coverage:** R18, R21, U35, U37.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use two parallel carriageways/flyover and an equidistant noisy trace.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Match the trace and inspect continuity/confidence against known route identity.

**Observable pass assertions**

- Ambiguity is visible and cannot establish an exact binding; no automatic metadata transfer to the nearby road occurs.

**Planned evidence**

- `evidence/P02/scenarios/P02-T010/manifest.json`
- `evidence/P02/scenarios/P02-T010/matching-ambiguity-report.json`

<a id="p02-t011"></a>
### P02-T011 — Partial road metadata enriches only traversed interval

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P02. **Work:** P02-W05. **Coverage:** R18, R19, R20, U37, U38, U50.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a directed road with a metadata record covering its middle half only.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Calculate paths crossing, reversing and missing the interval.

**Observable pass assertions**

- Only eligible intersecting directed intervals are returned; endpoints/nearby geometry alone do not expand scope.

**Planned evidence**

- `evidence/P02/scenarios/P02-T011/manifest.json`
- `evidence/P02/scenarios/P02-T011/section-interval-report.json`

<a id="p02-t012"></a>
### P02-T012 — Arbitrary fields survive template-free round trip

**Status:** planned / not run. **Category:** happy_path. **Stable milestone:** P02. **Work:** P02-W05. **Coverage:** R20, U28, U50.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use unrelated text, boolean, number, nested JSON and Unicode fields with no template.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Persist/retrieve through the experimental metadata contract.

**Observable pass assertions**

- Types/values and subject are preserved without a migration; contractor fields are optional.

**Planned evidence**

- `evidence/P02/scenarios/P02-T012/manifest.json`
- `evidence/P02/scenarios/P02-T012/arbitrary-metadata-report.json`

<a id="p02-t013"></a>
### P02-T013 — Same-endpoint alternate paths do not share route-only records

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P02. **Work:** P02-W05. **Coverage:** R17, R20, U36, U38.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use two path alternatives with identical origin/destination.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attach a route-only note to one selected path revision and enrich the other.

**Observable pass assertions**

- The second path does not inherit the first path’s route-only record; shared-road records follow their separate section scope.

**Planned evidence**

- `evidence/P02/scenarios/P02-T013/manifest.json`
- `evidence/P02/scenarios/P02-T013/path-scope-report.json`

<a id="p02-t014"></a>
### P02-T014 — Postal micro-gap is not created adjacency

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P02. **Work:** P02-W06. **Coverage:** R08, R09, U16, U19.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use exact shared-edge, corner and microscopic positive-gap fixtures.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compute canonical relations without display simplification or tolerance substitution.

**Observable pass assertions**

- Gap remains a non-neighbour; edge and point-only contact match independently authored topology answers.

**Planned evidence**

- `evidence/P02/scenarios/P02-T014/manifest.json`
- `evidence/P02/scenarios/P02-T014/postal-experiment-report.json`

<a id="p02-t015"></a>
### P02-T015 — Metre diagnostics remain latitude-correct

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P02. **Work:** P02-W06. **Coverage:** R08, R09, R13, U04, U18, U19.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use equivalent metric gap/length fixtures at two Indian latitudes with independent geodesic oracles.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare distance/length outputs and 3 m classification.

**Observable pass assertions**

- Outputs meet a documented numerical tolerance in metres; degree constants do not masquerade as fixed metric values.

**Planned evidence**

- `evidence/P02/scenarios/P02-T015/manifest.json`
- `evidence/P02/scenarios/P02-T015/metric-experiment-report.json`

<a id="p02-t016"></a>
### P02-T016 — Spatial sample records cold and warm costs separately

**Status:** planned / not run. **Category:** performance. **Stable milestone:** P02. **Work:** P02-W06. **Coverage:** R09, R22, U20, U44.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use representative small geometries and record row/vertex counts and machine limits.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Measure cold/warm query work and bounded candidate counts without claiming national capacity.

**Observable pass assertions**

- Measurements retain distributions/configuration; fixture speed is not extrapolated to universal sub-millisecond or India-scale guarantees.

**Planned evidence**

- `evidence/P02/scenarios/P02-T016/manifest.json`
- `evidence/P02/scenarios/P02-T016/experiment-benchmark.json`

<a id="p02-t017"></a>
### P02-T017 — Vehicle/profile constraints act before pathfinding

**Status:** planned / not run. **Category:** happy_path. **Stable milestone:** P02. **Work:** P02-W08. **Coverage:** R16, R37, U32, U39.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use two corridors where the shorter corridor violates a known truck-height/access restriction.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare eligible native profile/control requests with the unconstrained fixture route.

**Observable pass assertions**

- The constrained route selects the legal corridor before selection; no post-route metadata label is accepted as restriction enforcement.

**Planned evidence**

- `evidence/P02/scenarios/P02-T017/manifest.json`
- `evidence/P02/scenarios/P02-T017/profile-control-report.json`

<a id="p02-t018"></a>
### P02-T018 — Polygon exclusion changes a known corridor choice

**Status:** planned / not run. **Category:** happy_path. **Stable milestone:** P02. **Work:** P02-W08. **Coverage:** R37, U39.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a known alternate-corridor graph and a valid exclusion polygon intersecting one corridor.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Submit the pinned engine’s supported exclusion representation.

**Observable pass assertions**

- Selected path avoids the excluded corridor or returns explicit no-route; clipping a displayed route is not a pass.

**Planned evidence**

- `evidence/P02/scenarios/P02-T018/manifest.json`
- `evidence/P02/scenarios/P02-T018/polygon-control-report.json`

<a id="p02-t019"></a>
### P02-T019 — Unsupported advertised road-cost rule blocks the decision

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P02. **Work:** P02-W08. **Coverage:** R37, U39.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Prepare an advertised directed segment preference/cost rule and a graph where it should change the optimum.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt the actual pinned control API and compare the known optimal paths.

**Observable pass assertions**

- A missing, ignored or unsupported rule remains a named essential feasibility failure; it cannot be silently removed from the feature list.

**Planned evidence**

- `evidence/P02/scenarios/P02-T019/manifest.json`
- `evidence/P02/scenarios/P02-T019/segment-control-capability.json`

<a id="p02-t020"></a>
### P02-T020 — Control withdrawal and graph mismatch prevent stale execution

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P02. **Work:** P02-W08. **Coverage:** R18, R37, U37, U39.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use a valid approved rule compiled for graph A and a second graph B.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Withdraw the rule; repeat route selection; attempt its old compiled payload on B.

**Observable pass assertions**

- Withdrawn/mismatched controls are rejected or safely recompiled/reviewed; cached previous decisions are not reused as current.

**Planned evidence**

- `evidence/P02/scenarios/P02-T020/manifest.json`
- `evidence/P02/scenarios/P02-T020/control-lifecycle-report.json`

<a id="p02-t021"></a>
### P02-T021 — Descriptive route key never becomes native engine option

**Status:** planned / not run. **Category:** security. **Stable milestone:** P02. **Work:** P02-W05, P02-W08. **Coverage:** R20, R37, U28, U39, U50.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Use custom fields named costing, exclude_polygons and role.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Store records and calculate routes without an explicit approved control.

**Observable pass assertions**

- No arbitrary field is forwarded as a native option; baseline route and access authority remain unchanged.

**Planned evidence**

- `evidence/P02/scenarios/P02-T021/manifest.json`
- `evidence/P02/scenarios/P02-T021/metadata-control-isolation.json`

<a id="p02-t022"></a>
### P02-T022 — ADR lock waits for essential failed experiments

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P02/scenarios/P02-T022/manifest.json). **Category:** negative. **Stable milestone:** P02. **Work:** P02-W07. **Coverage:** R01, R25, R37, U05, U23, U35, U39, U47.

**Preconditions**

- Use an isolated experiment environment, pinned candidate versions and deterministic tiny fixtures with independently authored expected answers.
- Keep one mandatory editor/control experiment failed and an incomplete command record.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt final stack/version ADR acceptance after W08.

**Observable pass assertions**

- The lock gate remains open with evidence and fallback decision; startup-only success cannot close missing capabilities.

**Planned evidence**

- `evidence/P02/scenarios/P02-T022/manifest.json`
- `evidence/P02/scenarios/P02-T022/experiment-decision-record.json`

## Participating procedures owned elsewhere

- [XC-T019 — Clock shift and timezone at control validity boundary](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t019); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

P02-T001 initial matrix acceptance: [canonical evidence](../../../evidence/P02/scenarios/P02-T001/manifest.json). Native production amd64 and complete capability/production gates remain open; unsupported cells are explicitly labelled.

## W06 actual acceptance

[Current manifest](../../../evidence/P02/P02-W06/manifest.json) binds the exact SQL/fixtures/runner/oracle lock to [raw results](../../../evidence/P02/postal-topology/20261019T105817.972658Z/report.json). P02-T014/T015/T016 pass in this stated experiment scope. The original procedure bodies above remain the stable catalogue. First benchmark attempt lost its tmpfs database during container restart; it failed and remains retained. The passing run used a uniquely owned data volume, verified the intended rows and removed only that fixture. Acceptance recording initially added an unsupported manifest property; integrity validation rejected it, the recorder was corrected, prior bytes preserved in history, and the current evidence validation passed.

## Current browser acceptance

[Canonical W02 proof](../../../evidence/P02/P02-W02/manifest.json) and [combined cell evidence](../../../evidence/P02/e2e/20261019T134836.064497Z-combined/report.json) verify P02-T002–T006 in local engineering scope: 58 passing cells and two explicitly inapplicable emulated mouse-drag cells. Source hashes prove only the hole fixture/test changed after the 49-pass partial attempt; all application/runtime inputs and the other test bodies are unchanged. Five fresh hole regressions, the nine failed/unrun iPhone cells and an explicit iPhone skip/map check complete the matrix. Original failures remain failed; this is not a new full-suite run. P02-T007 physical input and W03/W07 acceptance remain open.
