# OG14 — Detailed validation

**Execution status:** P09-W04 inactive four-profile maps slice verified: 90 authored native legality cases, 121 HTTPS observations, CI (98 ordinary Go race methods), eight lifecycle and five packaging cases pass; [canonical proof](../../../evidence/P09/P09-W04/manifest.json). Full original/source/India corpus/product/matching acceptance stays open. P09-W03 inactive synthetic coverage slice verified: nine native/API inventories, 30 HTTPS observations, CI (86 ordinary Go race methods), eight lifecycle and five packaging cases pass; [canonical W03 proof](../../../evidence/P09/P09-W03/manifest.json). Full actual-source/product/ferry/profile/original scenario acceptance stays open. P09-W02 inactive maps candidate slice verified (seven native/API inventories, 55 HTTPS observations and current CI/lifecycle/packaging); [W02 proof](../../../evidence/P09/P09-W02/manifest.json). Full W02 coverage/profile/exact-edge/matching/original scenario acceptance remains open. P09-W01 locally verified in bounded synthetic native engineering scope. Eight native inventories, five ordinary graph race methods, current CI/lifecycle/packaging pass; [canonical proof](../../../evidence/P09/P09-W01/manifest.json) and [record](implementation.md). Original full scenario states below remain unchanged; admitted-source/profile/route-chain and whole-unit acceptance remain open.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P09-W01 | Source/config/engine hashes recorded; status tied to actual graph availability | Locally verified: eight native inventories on tiny owned inactive candidates; source/production gates remain open |
| P09-W02 | Only validated modes/options accepted; coordinate conversion and units exact | Seven inactive native/API inventories and 55 HTTPS observations, CI (84 ordinary Go race methods), eight lifecycle and five packaging cases pass in inactive maps candidate scope. Full product/profile/exact-edge/matching/original scenario acceptance remains open |
| P09-W03 | A route leaving admitted coverage cannot be returned as supported | Nine inactive synthetic native/API inventories and 30 HTTPS observations; current CI/lifecycle/packaging pass. Actual admitted coverage, mounted product, ferry/profile and full original scenarios remain open |
| P09-W04 | One-way, restrictions, flyovers, carriageways, access and truck dimensions pass corpus | 90 authored native four-mode cases and 121 covered HTTPS observations; current CI/lifecycle/packaging pass in inactive synthetic scope. Full source/India/product/matching/original acceptance stays open |
| P09-W05 | Selected path/instructions correspond; stale requests cannot replace a newer result | Maps slice verified: 80 fresh route cells plus current native/map/postal/foundation/CI regressions; full original/source/save-reload acceptance stays open |
| P09-W06 | Mandatory legality failures zero; engine errors distinguished from genuine no-route | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P09-T001](#p09-t001) — Graph readiness requires usable versioned graph | negative | P09-W01 |
| [P09-T002](#p09-t002) — Source, engine and build configuration identify graph release | data_quality | P09-W01 |
| [P09-T003](#p09-t003) — Coordinate order and units are exact | boundary | P09-W02 |
| [P09-T004](#p09-t004) — Malformed, nonfinite and oversized routing inputs | negative | P09-W02 |
| [P09-T005](#p09-t005) — Every advertised profile uses its actual tested mode | compatibility | P09-W02, P09-W04 |
| [P09-T006](#p09-t006) — Directed one-way legality | data_quality | P09-W04, P09-W06 |
| [P09-T007](#p09-t007) — Prohibited turn and restriction relation legality | data_quality | P09-W04, P09-W06 |
| [P09-T008](#p09-t008) — Grade-separated crossing does not create connectivity | negative | P09-W04, P09-W06 |
| [P09-T009](#p09-t009) — Divided carriageways and legal U-turns | data_quality | P09-W04, P09-W06 |
| [P09-T010](#p09-t010) — Private and access-restricted road handling | security | P09-W04, P09-W06 |
| [P09-T011](#p09-t011) — Truck dimension boundary and units | boundary | P09-W02, P09-W04 |
| [P09-T012](#p09-t012) — Pedestrian and bicycle mode-specific access | data_quality | P09-W04, P09-W06 |
| [P09-T013](#p09-t013) — Disconnected rural and island destinations | negative | P09-W03, P09-W06 |
| [P09-T014](#p09-t014) — Coverage boundary includes declared boundary points | boundary | P09-W03 |
| [P09-T015](#p09-t015) — Snapped point outside coverage cannot be accepted | negative | P09-W03 |
| [P09-T016](#p09-t016) — Inside endpoints do not authorise outside path | negative | P09-W03 |
| [P09-T017](#p09-t017) — Ferry and coastal coverage policy | data_quality | P09-W03, P09-W04, P09-W06 |
| [P09-T018](#p09-t018) — Ordered waypoints preserve visit sequence | happy_path | P09-W02, P09-W05 |
| [P09-T019](#p09-t019) — Alternatives retain selected path and instructions | happy_path | P09-W05 |
| [P09-T020](#p09-t020) — Identical and nearby endpoints have explicit semantics | boundary | P09-W02, P09-W05 |
| [P09-T021](#p09-t021) — Stale calculation cannot replace newest route | concurrency | P09-W05 |
| [P09-T022](#p09-t022) — Cancellation propagates bounded resource release | performance | P09-W02, P09-W05 |
| [P09-T023](#p09-t023) — Timeout and engine failure differ from no route | recovery | P09-W02, P09-W06 |
| [P09-T024](#p09-t024) — Graph switch pins each route and match chain | concurrency | P09-W01, P09-W02 |
| [P09-T025](#p09-t025) — Exact directed path identity survives engine adapter | compatibility | P09-W02, P09-W06 |
| [P09-T026](#p09-t026) — Basic map matching detects ambiguity and discontinuity | data_quality | P09-W02, P09-W06 |
| [P09-T027](#p09-t027) — Departure time is explicit and versioned | boundary | P09-W02, P09-W04 |
| [P09-T028](#p09-t028) — No traffic feed means static ETA disclosure | compatibility | P09-W02, P09-W05 |
| [P09-T029](#p09-t029) — Routing quotas and sensitive location telemetry | security | P09-W02 |
| [P09-T030](#p09-t030) — Reviewed India corpus and long-route resource envelope | performance | P09-W06 |

## Reproducible procedures

<a id="p09-t001"></a>
### P09-T001 — Graph readiness requires usable versioned graph

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T001/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W01. **Coverage:** R03, R16, R23, R32, U32, U46.

**Preconditions**

- Candidate engine starts without a graph; last good pool is available.

**Procedure**

1. Probe process liveness and routing readiness; send a calculation request.
2. Mount the admitted graph and repeat the probes.

**Observable pass assertions**

- Process liveness alone never declares routing ready; missing graph produces a typed unavailable response.
- Ready response includes the graph/profile release actually loaded and matches a known fixture route.

**Planned evidence**

- `Planned: evidence/P09/P09-T001/manifest.json`
- `Planned: evidence/P09/P09-T001/readiness-and-route.json`

<a id="p09-t002"></a>
### P09-T002 — Source, engine and build configuration identify graph release

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T002/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W01. **Coverage:** R03, R16, R32, U01, U32, U46.

**Preconditions**

- Dated source extract, engine digest and build inputs have independently recorded checksums.

**Procedure**

1. Build twice from frozen inputs; inspect candidate manifest and route response provenance.
2. Change one profile input and rebuild.

**Observable pass assertions**

- Manifest names source, engine, graph format, configuration and profile hashes.
- Changed input creates a distinct release; a response cannot claim a different loaded graph.

**Planned evidence**

- `Planned: evidence/P09/P09-T002/manifest.json`
- `Planned: evidence/P09/P09-T002/graph-manifests.json`

<a id="p09-t003"></a>
### P09-T003 — Coordinate order and units are exact

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T003/manifest.json). **Category:** boundary. **Stable milestone:** P09. **Work:** P09-W02. **Coverage:** R02, R16, U04, U33, U34.

**Preconditions**

- Fixture has asymmetric longitude/latitude and independently measured distance/duration.

**Procedure**

1. Send named points and GeoJSON adapter input; inspect engine request and output.

**Observable pass assertions**

- Longitude/latitude are not silently swapped; distances use metres and durations use seconds.
- Route geometry, bounds and snapped points refer to the requested fixture.

**Planned evidence**

- `Planned: evidence/P09/P09-T003/manifest.json`
- `Planned: evidence/P09/P09-T003/adapter-capture.json`

<a id="p09-t004"></a>
### P09-T004 — Malformed, nonfinite and oversized routing inputs

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T004/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W02. **Coverage:** R16, R21, R23, U32, U34.

**Preconditions**

- Published coordinate, waypoint, body-size and engine-option limits are frozen.

**Procedure**

1. Submit missing coordinates, NaN/infinity encodings, out-of-range values, excessive waypoints and over-limit bodies.

**Observable pass assertions**

- Each invalid request receives its documented field-specific 400/413/422 response before expensive engine work.
- No raw engine stack trace or internal URL is exposed; valid traffic continues.

**Planned evidence**

- `Planned: evidence/P09/P09-T004/manifest.json`
- `Planned: evidence/P09/P09-T004/invalid-input-matrix.json`

<a id="p09-t005"></a>
### P09-T005 — Every advertised profile uses its actual tested mode

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T005/manifest.json). **Category:** compatibility. **Stable milestone:** P09. **Work:** P09-W02, P09-W04. **Coverage:** R16, U32.

**Preconditions**

- Auto/truck/bicycle/pedestrian fixture expected paths differ; capability list is recorded.

**Procedure**

1. Calculate the same endpoints for each advertised profile; request an unknown or unvalidated profile.

**Observable pass assertions**

- Each supported mode produces its reviewed profile-specific path/options.
- Unknown/unvalidated modes are rejected or unavailable; none silently falls back to car.

**Planned evidence**

- `Planned: evidence/P09/P09-T005/manifest.json`
- `Planned: evidence/P09/P09-T005/profile-results.json`

<a id="p09-t006"></a>
### P09-T006 — Directed one-way legality

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T006/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, U32, U33.

**Preconditions**

- Reviewed one-way corridor has independently known legal forward and reverse paths for each mode.

**Procedure**

1. Calculate both directions with each affected mode.

**Observable pass assertions**

- Forward route uses the permitted directed path; reverse route takes the legal detour or reports no route.
- Mode-specific one-way exceptions apply only where represented and tested.

**Planned evidence**

- `Planned: evidence/P09/P09-T006/manifest.json`
- `Planned: evidence/P09/P09-T006/directed-edge-walks.json`

<a id="p09-t007"></a>
### P09-T007 — Prohibited turn and restriction relation legality

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T007/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, U32, U33.

**Preconditions**

- Fixture contains a no-turn/only-turn relation and a legal alternate corridor.

**Procedure**

1. Calculate routes that would be shorter through the prohibited turn.

**Observable pass assertions**

- Ordered directed edge sequence avoids the prohibited turn.
- Turn instructions and displayed polyline describe that same legal sequence.

**Planned evidence**

- `Planned: evidence/P09/P09-T007/manifest.json`
- `Planned: evidence/P09/P09-T007/turn-restriction-results.json`

<a id="p09-t008"></a>
### P09-T008 — Grade-separated crossing does not create connectivity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T008/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, R18, U32, U35, U37.

**Preconditions**

- Flyover and ground road cross geometrically without a connecting graph node.

**Procedure**

1. Route between points near the crossing; inspect edge transitions.

**Observable pass assertions**

- Route uses an actual ramp/detour or reports no route; geometric intersection does not create a turn.
- Map matching does not bridge levels at the crossing.

**Planned evidence**

- `Planned: evidence/P09/P09-T008/manifest.json`
- `Planned: evidence/P09/P09-T008/crossing-connectivity.json`

<a id="p09-t009"></a>
### P09-T009 — Divided carriageways and legal U-turns

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T009/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, R18, U32, U33, U35.

**Preconditions**

- Fixture has parallel carriageways with reviewed crossover locations.

**Procedure**

1. Route to an opposite-carriageway destination; reverse origin/destination.

**Observable pass assertions**

- Snapping/direction uses the intended carriageway and crosses only through a permitted connection.
- No nearest-road shortcut jumps the median.

**Planned evidence**

- `Planned: evidence/P09/P09-T009/manifest.json`
- `Planned: evidence/P09/P09-T009/carriageway-paths.json`

<a id="p09-t010"></a>
### P09-T010 — Private and access-restricted road handling

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T010/manifest.json). **Category:** security. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, U32.

**Preconditions**

- Access=no/private/destination and mode-specific access fixtures have reviewed policy.

**Procedure**

1. Route through restricted roads and to permitted destination-only endpoints.

**Observable pass assertions**

- Advertised profiles respect tested access tags and declared destination semantics.
- Inability to honour a mandatory restriction blocks that advertised mode/control.

**Planned evidence**

- `Planned: evidence/P09/P09-T010/manifest.json`
- `Planned: evidence/P09/P09-T010/access-results.json`

<a id="p09-t011"></a>
### P09-T011 — Truck dimension boundary and units

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T011/manifest.json). **Category:** boundary. **Stable milestone:** P09. **Work:** P09-W02, P09-W04. **Coverage:** R16, R37, U32, U39.

**Preconditions**

- Known height/width/weight limits and a legal bypass exist; supported vehicle controls are documented.

**Procedure**

1. Request just-below, equal and just-above each supported restriction using explicit units.

**Observable pass assertions**

- Acceptance follows the frozen comparison/units contract at equality and either side.
- Over-limit vehicle avoids the restricted edge; unsupported dimension cannot be silently ignored.

**Planned evidence**

- `Planned: evidence/P09/P09-T011/manifest.json`
- `Planned: evidence/P09/P09-T011/truck-boundaries.json`

<a id="p09-t012"></a>
### P09-T012 — Pedestrian and bicycle mode-specific access

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T012/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W04, P09-W06. **Coverage:** R16, U32.

**Preconditions**

- Reviewed pedestrian-only, cycle-only, motorway and dismount fixtures exist.

**Procedure**

1. Calculate each mode through and around those links.

**Observable pass assertions**

- No prohibited motorway/access path appears in the corresponding edge walk.
- Instructions and estimated metrics match the actual mode; unavailable nuance is disclosed and gated.

**Planned evidence**

- `Planned: evidence/P09/P09-T012/manifest.json`
- `Planned: evidence/P09/P09-T012/active-travel-corpus.json`

<a id="p09-t013"></a>
### P09-T013 — Disconnected rural and island destinations

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T013/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W03, P09-W06. **Coverage:** R02, R16, U02, U32, U33.

**Preconditions**

- Admitted points lie on disconnected network components.

**Procedure**

1. Route within each component and between components.

**Observable pass assertions**

- Reachable pairs succeed; disconnected pairs yield genuine NO_ROUTE.
- A successful zero-distance/empty path is never fabricated for unreachable pairs.

**Planned evidence**

- `Planned: evidence/P09/P09-T013/manifest.json`
- `Planned: evidence/P09/P09-T013/component-results.json`

<a id="p09-t014"></a>
### P09-T014 — Coverage boundary includes declared boundary points

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T014/manifest.json). **Category:** boundary. **Stable milestone:** P09. **Work:** P09-W03. **Coverage:** R02, R16, U02, U34.

**Preconditions**

- Canonical supported polygon has a known edge, hole and disconnected component.

**Procedure**

1. Route from points inside, exactly on and just outside the canonical boundary.

**Observable pass assertions**

- Input admission follows declared covers semantics and documented numerical tolerance.
- Outside and hole points are rejected as OUT_OF_COVERAGE, distinct from no route.

**Planned evidence**

- `Planned: evidence/P09/P09-T014/manifest.json`
- `Planned: evidence/P09/P09-T014/coverage-inputs.geojson`

<a id="p09-t015"></a>
### P09-T015 — Snapped point outside coverage cannot be accepted

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T015/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W03. **Coverage:** R02, R16, U02, U34.

**Preconditions**

- Requested point is covered but nearest graph snap lies outside the admitted region.

**Procedure**

1. Calculate the route with the frozen snap-radius policy.

**Observable pass assertions**

- Response rejects unsupported snapping or uses a reviewed in-coverage snap within limits.
- Reported requested and snapped locations make the decision inspectable.

**Planned evidence**

- `Planned: evidence/P09/P09-T015/manifest.json`
- `Planned: evidence/P09/P09-T015/snap-coverage.json`

<a id="p09-t016"></a>
### P09-T016 — Inside endpoints do not authorise outside path

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T016/manifest.json). **Category:** negative. **Stable milestone:** P09. **Work:** P09-W03. **Coverage:** R02, R16, U02, U34.

**Preconditions**

- Two covered endpoints have a shortest route leaving coverage and a possible covered detour.

**Procedure**

1. Calculate and inspect the full unsimplified returned path.

**Observable pass assertions**

- Response uses a provably covered permitted path or explicitly rejects unsupported traversal.
- Endpoint-only validation or display clipping cannot satisfy this case.

**Planned evidence**

- `Planned: evidence/P09/P09-T016/manifest.json`
- `Planned: evidence/P09/P09-T016/full-path-coverage.geojson`

<a id="p09-t017"></a>
### P09-T017 — Ferry and coastal coverage policy

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T017/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W03, P09-W04, P09-W06. **Coverage:** R02, R16, U02, U32.

**Preconditions**

- Known ferry link, water-service admission and ferry exclusions are defined.

**Procedure**

1. Calculate with ferry permitted and excluded; test an admitted island crossing.

**Observable pass assertions**

- Water segments are handled by explicit service policy rather than an accidental land-only mask.
- Excluded ferry is avoided or no-route returned; route metrics identify the actual ferry result.

**Planned evidence**

- `Planned: evidence/P09/P09-T017/manifest.json`
- `Planned: evidence/P09/P09-T017/ferry-policy-results.json`

<a id="p09-t018"></a>
### P09-T018 — Ordered waypoints preserve visit sequence

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T018/manifest.json). **Category:** happy_path. **Stable milestone:** P09. **Work:** P09-W02, P09-W05. **Coverage:** R16, R17, U33, U34.

**Preconditions**

- Three intermediate stops have a distinct requested order.

**Procedure**

1. Calculate with all waypoints; reorder one waypoint and recalculate.

**Observable pass assertions**

- Leg sequence and snapped stop indices match requested order exactly.
- Reordered input creates a new result identity; no implicit stop optimisation occurs.

**Planned evidence**

- `Planned: evidence/P09/P09-T018/manifest.json`
- `Planned: evidence/P09/P09-T018/waypoint-legs.json`

<a id="p09-t019"></a>
### P09-T019 — Alternatives retain selected path and instructions

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T019/manifest.json). **Category:** happy_path. **Stable milestone:** P09. **Work:** P09-W05. **Coverage:** R16, R17, U33, U34, U36.

**Preconditions**

- Fixture supports at least two distinct legal alternatives.

**Procedure**

1. Select each alternative; inspect metrics/maneuvers and save the second path.

**Observable pass assertions**

- Polyline, edge walk, metrics and turn narrative all belong to the selected alternative.
- Persisted selection remains the second path after reload, without recomputing the default.

**Planned evidence**

- `Planned: evidence/P09/P09-T019/manifest.json`
- `Planned: evidence/P09/P09-T019/alternative-selection.json`

<a id="p09-t020"></a>
### P09-T020 — Identical and nearby endpoints have explicit semantics

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T020/manifest.json). **Category:** boundary. **Stable milestone:** P09. **Work:** P09-W02, P09-W05. **Coverage:** R16, U33, U34.

**Preconditions**

- Identical coordinates and sub-snap-distance pairs are available.

**Procedure**

1. Calculate identical, near-identical and same-road reverse-direction pairs.

**Observable pass assertions**

- Documented zero-length or minimal-route semantics are consistent and finite.
- No divide-by-zero, arbitrary large detour or false unreachable state is concealed.

**Planned evidence**

- `Planned: evidence/P09/P09-T020/manifest.json`
- `Planned: evidence/P09/P09-T020/short-route-results.json`

<a id="p09-t021"></a>
### P09-T021 — Stale calculation cannot replace newest route

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T021/manifest.json). **Category:** concurrency. **Stable milestone:** P09. **Work:** P09-W05. **Coverage:** R16, R34, U33, U34.

**Preconditions**

- Client can delay response A while response B finishes.

**Procedure**

1. Send A; change endpoint/mode and send B; release A last.

**Observable pass assertions**

- Visible result, maneuvers and route actions remain attached to B.
- Late A is ignored and cannot be saved accidentally as B.

**Planned evidence**

- `Planned: evidence/P09/P09-T021/manifest.json`
- `Planned: evidence/P09/P09-T021/browser-request-race.json`

<a id="p09-t022"></a>
### P09-T022 — Cancellation propagates bounded resource release

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T022/manifest.json). **Category:** performance. **Stable milestone:** P09. **Work:** P09-W02, P09-W05. **Coverage:** R16, R21, R22, U34, U44.

**Preconditions**

- Long-running route request and documented cancellation/deadline budget exist.

**Procedure**

1. Cancel from browser and abort HTTP; observe engine queue and worker lifetime.

**Observable pass assertions**

- Client reports cancellation and no late result replaces current state.
- Backend work terminates within its documented bound; engine/connection occupancy returns to baseline.

**Planned evidence**

- `Planned: evidence/P09/P09-T022/manifest.json`
- `Planned: evidence/P09/P09-T022/cancellation-trace.json`

<a id="p09-t023"></a>
### P09-T023 — Timeout and engine failure differ from no route

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T023/manifest.json). **Category:** recovery. **Stable milestone:** P09. **Work:** P09-W02, P09-W06. **Coverage:** R16, R23, R24, U32, U46.

**Preconditions**

- A valid route, genuine disconnected route and injectable engine timeout exist.

**Procedure**

1. Run all three; stop/restart the engine during requests.

**Observable pass assertions**

- Valid, NO_ROUTE and dependency-unavailable responses are distinct typed states.
- Recovery restores readiness after graph checks; unrelated map/postal browsing continues.

**Planned evidence**

- `Planned: evidence/P09/P09-T023/manifest.json`
- `Planned: evidence/P09/P09-T023/engine-failure-timeline.json`

<a id="p09-t024"></a>
### P09-T024 — Graph switch pins each route and match chain

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T024/manifest.json). **Category:** concurrency. **Stable milestone:** P09. **Work:** P09-W01, P09-W02. **Coverage:** R16, R18, R32, U35, U37, U48.

**Preconditions**

- Pools G1/G2 use different graph edge identifiers.

**Procedure**

1. Start a route and subsequent exact binding on G1; activate G2 during the chain.

**Observable pass assertions**

- All chain operations use G1 or fail with explicit stale-context state.
- No response joins G1 geometry to G2 bare edge IDs; new requests identify G2.
- Graph/control pinning does not waive current resource grants for any private projection returned by the request.

**Planned evidence**

- `Planned: evidence/P09/P09-T024/manifest.json`
- `Planned: evidence/P09/P09-T024/graph-pin-traces.json`

<a id="p09-t025"></a>
### P09-T025 — Exact directed path identity survives engine adapter

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T025/manifest.json). **Category:** compatibility. **Stable milestone:** P09. **Work:** P09-W02, P09-W06. **Coverage:** R16, R18, U33, U35, U37.

**Preconditions**

- Same-graph exact-edge capability feasibility gate has a recorded decision.

**Procedure**

1. Calculate a looping partial-edge route; inspect ordered edges, directions and entry/exit fractions.

**Observable pass assertions**

- Representation preserves repeated edges, order, direction and partial traversal.
- If exact extraction cannot be demonstrated, required binding acceptance remains blocked rather than using an unreviewed HMM substitute.

**Planned evidence**

- `Planned: evidence/P09/P09-T025/manifest.json`
- `Planned: evidence/P09/P09-T025/edge-identity-proof.json`

<a id="p09-t026"></a>
### P09-T026 — Basic map matching detects ambiguity and discontinuity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T026/manifest.json). **Category:** data_quality. **Stable milestone:** P09. **Work:** P09-W02, P09-W06. **Coverage:** R18, R21, U35.

**Preconditions**

- Traces include clean exact path, noisy parallel-road trace and impossible jump.

**Procedure**

1. Run bounded matching and locate against the declared graph release.

**Observable pass assertions**

- Clean match is continuous with confidence/context; ambiguous traces are labelled or rejected.
- Impossible jump is not asserted as a continuous exact path.

**Planned evidence**

- `Planned: evidence/P09/P09-T026/manifest.json`
- `Planned: evidence/P09/P09-T026/matching-results.json`

<a id="p09-t027"></a>
### P09-T027 — Departure time is explicit and versioned

**Status:** passed within its complete declared local procedure; [reviewed evidence](../../../evidence/P09/P09-T027/manifest.json). **Category:** boundary. **Stable milestone:** P09. **Work:** P09-W02, P09-W04. **Coverage:** R16, R37, U32, U39.

**Preconditions**

- Selected engine supports a documented time-dependent restriction fixture.

**Procedure**

1. Request before/at/after restriction times with explicit offset; omit or send ambiguous timezone.

**Observable pass assertions**

- Time interpretation follows the frozen contract without host-local timezone leakage.
- Unsupported time semantics remain unavailable; response exposes computation/profile context.

**Planned evidence**

- `Planned: evidence/P09/P09-T027/manifest.json`
- `Planned: evidence/P09/P09-T027/departure-time-results.json`

<a id="p09-t028"></a>
### P09-T028 — No traffic feed means static ETA disclosure

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P09/scenarios/P09-T028/manifest.json). **Category:** compatibility. **Stable milestone:** P09. **Work:** P09-W02, P09-W05. **Coverage:** R16, R31, U33, U43.

**Preconditions**

- Core deployment has no admitted traffic or transit feed.

**Procedure**

1. Inspect capabilities, route ETA label and requests for traffic/transit modes.

**Observable pass assertions**

- ETA is labelled as static-model estimate; capabilities do not claim live traffic or transit.
- Unsupported data-dependent options produce explicit unavailable response.

**Planned evidence**

- `Planned: evidence/P09/P09-T028/manifest.json`
- `Planned: evidence/P09/P09-T028/capabilities-eta.json`

<a id="p09-t029"></a>
### P09-T029 — Routing quotas and sensitive location telemetry

**Status:** passed within the declared procedure; [reviewed evidence](../../../evidence/P09/P09-T029/manifest.json). **Category:** security. **Stable milestone:** P09. **Work:** P09-W02. **Coverage:** R14, R16, R22, R24, U29, U34, U44.

**Preconditions**

- Anonymous/editor quotas and log-redaction policy are frozen.

**Procedure**

1. Exceed route/concurrency quotas; inspect logs, traces, metrics and errors.

**Observable pass assertions**

- 429/backpressure occurs at documented boundary without bypass via arbitrary options.
- Raw coordinates/traces, tokens and private route metadata do not enter ordinary logs/metric labels.

**Planned evidence**

- Reviewed: [evidence/P09/P09-T029/manifest.json](../../../evidence/P09/P09-T029/manifest.json)
- Reviewed: [evidence/P09/P09-T029/quota-and-redaction-report.json](../../../evidence/P09/P09-T029/quota-and-redaction-report.json)

<a id="p09-t030"></a>
### P09-T030 — Reviewed India corpus and long-route resource envelope

**Status:** passed within the bounded actual dated-source corpus/resource procedure; [canonical evidence](../../../evidence/P09/P09-T030/manifest.json). **Category:** performance. **Stable milestone:** P09. **Work:** P09-W06. **Coverage:** R02, R16, R22, U02, U32, U44.

**Preconditions**

- At least 200 independently reviewed India route cases cover metro/rural/mountain/coast/islands/borders; actual admitted data required.

**Procedure**

1. Execute profile/legality corpus and short/long/dense/unreachable workloads on recorded hardware.

**Observable pass assertions**

- Mandatory reviewed legality/coverage failures are zero; incomplete source strata remain explicit blocked gates.
- Latency distributions, memory, queue depth and error classes are reported against adopted budgets; fixtures do not establish national capacity.

**Planned evidence**

- `Planned: evidence/P09/P09-T030/manifest.json`
- `Planned: evidence/P09/P09-T030/india-corpus-and-histograms.json`

## Participating procedures owned elsewhere

- [XC-T005 — Graph switch between calculation and edge binding](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t005); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Current W03 supporting execution

`python3 scripts/routingcoverage/probe.py` passes nine native/API inventories and
30 HTTPS schema observations in
`evidence/P09/coverage-runs/20261020T140541.401852Z/report.json`. Real P04 intake,
native PostGIS/Valhalla, all requested points and per-leg snaps/full segments,
exact covers boundaries, holes/gaps/shared edges, disconnected reachable/no-route
pairs, pinned coverage/source/graph identity, inclusive resource budgets,
read-only denials and actual database outage/cancellation/recovery pass.
Current CI has 86 ordinary Go race methods; eight lifecycle and five packaging
cases pass. Prior rendered/native scope is reused after exact hash checks.

This supports the native synthetic portions of T013–T016, and geometry-layer
water policy in T017. It does not execute full actual admitted-source scenarios
or ferry/profile legality. Original scenario statuses stay unchanged. Default
product routing remains unavailable, no new browser journey is claimed, and no
source, India coverage or production acceptance follows. See the [record and
retained first failures](implementation.md) and [W03 proof](../../../evidence/P09/P09-W03/manifest.json).

## Current W04 supporting execution

`python3 scripts/routingprofiles/probe.py` passes 90 authored native legality
cases and 121 HTTPS schema observations in
`evidence/P09/profile-runs/20261020T145246.047056Z/report.json`. Directed ID/way
walks prove the synthetic paths for car/truck/bicycle/pedestrian; four genuine
no-route outcomes and four conservative source-access refusals stay distinct.
Mode, dismount, ferry, SI controls/precision, graph/profile/gate/coverage identity,
strict unavailable cases and bounded cancellation/recovery pass. Current full CI
has 98 ordinary Go race methods; eight lifecycle and five packaging cases pass.
The current runner owns its locked schema dependencies. Native attempts and
failed integrity/schema/timing checks remain separate in the implementation record.

This supports the native synthetic portions of T005–T012 and T017, with explicit
unsupported departure/traffic modes for T027/T028. Full matching/actual admitted
source/India corpus and other original scenario preconditions remain open;
original scenario statuses are unchanged. No source, public product, new browser
journey, physical device or production pass is implied. [W04 proof](../../../evidence/P09/P09-W04/manifest.json)
and [scope/first failures](implementation.md) own the actual assertions.

## Current W05 supporting execution

The [canonical maps-slice proof](../../../evidence/P09/P09-W05/manifest.json)
records actual native alternative/directed-path, ordered-stop, instruction/metrics,
strict input/profile, cancellation/stale response and reconstruction checks. All
five pinned browser/emulated-device projects ran at root and subpath with retries
off. P09-T018/T019/T020/T021/T022/T023/T028 have this scoped supporting evidence;
original full scenario statuses above remain planned, including saved selection
reload and full P06/source/profile/actual-India obligations. This does not close
an original scenario or whole OG14. Physical devices and full accessibility remain
separate. The original tall mobile DPR capture artifact is retained; clean
viewport/CSS-scale capture and a single unchanged app/header/workspace DOM support
visual review. See implementation.md for exact first failures and limits.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J37–J48/J59: literal independent SI endpoint expectations, lexical truck controls, unavailable/duplicate modes, finite summaries, edge/maneuver guards, exact 1,000 vertices, bicycle dismount, opaque selection tokens and distinct alternative-count limits.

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


## Original18 checkpoint — 30 October 2026

P09-T027, P09-T029 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.
