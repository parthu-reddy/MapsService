# OG17 — Detailed validation

**Execution status:** maps/API engineering verified in the appended execution record. Full original scenario outcomes remain open; the procedures below are preserved.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W03 | Limits/units/coverage/unreachable and elevation source/datum/sample/no-data states explicit; no fleet optimisation, false precision or terrain-as-profile substitution | Maps/API engineering verified; full acceptance open |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T009](#p12-t009) — Matrix cells retain source-target order and unreachable null | happy_path | P12-W03 |
| [P12-T010](#p12-t010) — Matrix bound at twenty-five by twenty-five and quota | boundary | P12-W03 |
| [P12-T011](#p12-t011) — Matrix coverage requires path proof | negative | P12-W03 |
| [P12-T012](#p12-t012) — Isochrone metrics geometry and contour ordering | happy_path | P12-W03 |
| [P12-T013](#p12-t013) — Isochrone coverage cannot be satisfied by visual clipping | negative | P12-W03 |
| [P12-T014](#p12-t014) — Isochrone resource and invalid-budget limits | boundary | P12-W03 |
| [P12-T015](#p12-t015) — Noisy trace matching remains continuous and versioned | data_quality | P12-W03 |
| [P12-T016](#p12-t016) — Trace point limit and cancellation | boundary | P12-W03 |
| [P12-T017](#p12-t017) — Simple stop ordering preserves stops and endpoint policy | happy_path | P12-W03 |
| [P12-T018](#p12-t018) — Stop ordering limits and unsupported fleet features | negative | P12-W03 |
| [P12-T019](#p12-t019) — Advanced feature timeout and per-feature load isolation | recovery | P12-W03 |
| [P12-T031](#p12-t031) — Traffic and transit remain data-specific future gates | negative | P12-W03, P12-W06 |
| [P12-T032](#p12-t032) — Elevation samples align to requested path geometry | data_quality | P12-W03 |
| [P12-T033](#p12-t033) — Elevation units and vertical datum are explicit | compatibility | P12-W03 |
| [P12-T034](#p12-t034) — Elevation void and missing DEM samples remain unknown | negative | P12-W03 |
| [P12-T035](#p12-t035) — Elevation sample count and path limits | boundary | P12-W03 |
| [P12-T036](#p12-t036) — Elevation profile direction and release changes | concurrency | P12-W03 |

## Reproducible procedures

<a id="p12-t009"></a>
### P12-T009 — Matrix cells retain source-target order and unreachable null

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T009/manifest.json). **Category:** happy_path. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R16, R21, U40.

**Preconditions**

- Small directed graph has known asymmetric costs and disconnected pair.

**Procedure**

1. Request rectangular source/target matrix with repeated points.

**Observable pass assertions**

- Rows/columns retain requested indices, values use declared metres/seconds and asymmetry is preserved.
- Unreachable cell is null plus reason/status, never zero or a swapped pair.

**Planned evidence**

- `Planned: evidence/P12/P12-T009/manifest.json`
- `Planned: evidence/P12/P12-T009/matrix-oracle.json`

<a id="p12-t010"></a>
### P12-T010 — Matrix bound at twenty-five by twenty-five and quota

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T010/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R21, R22, U40, U44.

**Preconditions**

- Adopted synchronous maximum is 25×25 unless a measured ADR replaces it.

**Procedure**

1. Submit empty, 1×1, 25×25 and 26×25 inputs plus excessive body/concurrency.

**Observable pass assertions**

- Valid at-limit request follows budget; over-limit requests fail before expensive work with documented error.
- Limits are separately enforced from ordinary route quotas and no silent truncation occurs.

**Planned evidence**

- `Planned: evidence/P12/P12-T010/manifest.json`
- `Planned: evidence/P12/P12-T010/matrix-limits.json`

<a id="p12-t011"></a>
### P12-T011 — Matrix coverage requires path proof

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T011/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R02, R21, U02, U40.

**Preconditions**

- Covered endpoints have a matrix path that would leave supported coverage.

**Procedure**

1. Execute supported coverage-proof method and inspect the problematic pair.

**Observable pass assertions**

- Feature returns only provably supported analysis or rejects/unavailable for unprovable pairs.
- Endpoint-only checks cannot produce a passing coverage result; missing graph/path proof remains blocked.

**Planned evidence**

- `Planned: evidence/P12/P12-T011/manifest.json`
- `Planned: evidence/P12/P12-T011/matrix-coverage-proof.json`

<a id="p12-t012"></a>
### P12-T012 — Isochrone metrics geometry and contour ordering

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T012/manifest.json). **Category:** happy_path. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R13, R16, R21, U41.

**Preconditions**

- Known graph has independently reachable nodes for fixed mode/time/distance budgets.

**Procedure**

1. Request one and multiple supported contours; inspect geometry and node inclusion.

**Observable pass assertions**

- Output units/mode/cutoff and contour ordering match request, with valid polygon geometry.
- Zero/unreachable cases are explicit and a visually plausible polygon alone is insufficient evidence.

**Planned evidence**

- `Planned: evidence/P12/P12-T012/manifest.json`
- `Planned: evidence/P12/P12-T012/isochrone-reachability.json`

<a id="p12-t013"></a>
### P12-T013 — Isochrone coverage cannot be satisfied by visual clipping

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T013/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R02, R21, U02, U41.

**Preconditions**

- Reachability could pass outside coverage and re-enter.

**Procedure**

1. Run analysis with declared admitted graph/path method; compare naive clipped output.

**Observable pass assertions**

- Supported output has a defensible traversal coverage proof or capability remains restricted/unavailable.
- Clipped unsupported travel is not certified as covered-only reachability.

**Planned evidence**

- `Planned: evidence/P12/P12-T013/manifest.json`
- `Planned: evidence/P12/P12-T013/isochrone-coverage-proof.json`

<a id="p12-t014"></a>
### P12-T014 — Isochrone resource and invalid-budget limits

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T014/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R21, R22, U41, U44.

**Preconditions**

- Max contour count, time/distance range and polygon complexity budgets are frozen.

**Procedure**

1. Submit zero/negative/nonfinite/over-limit cutoffs, unsupported mode and excessive contours.

**Observable pass assertions**

- Invalid request is rejected before unbounded computation and valid request stays within declared time/size envelope.
- No silently clamped budget or malformed geometry is returned.

**Planned evidence**

- `Planned: evidence/P12/P12-T014/manifest.json`
- `Planned: evidence/P12/P12-T014/isochrone-limits.json`

<a id="p12-t015"></a>
### P12-T015 — Noisy trace matching remains continuous and versioned

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T015/manifest.json). **Category:** data_quality. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R18, R21, U35.

**Preconditions**

- Trace corpus contains outliers, tunnels, duplicated points, parallel roads and discontinuities.

**Procedure**

1. Match each trace against pinned graph and inspect confidence/edge sequence.

**Observable pass assertions**

- Result preserves declared timestamp/order semantics and labels/rejects ambiguity or discontinuity.
- No fabricated exact road binding from low-confidence HMM geometry.

**Planned evidence**

- `Planned: evidence/P12/P12-T015/manifest.json`
- `Planned: evidence/P12/P12-T015/trace-matching-corpus.json`

<a id="p12-t016"></a>
### P12-T016 — Trace point limit and cancellation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T016/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R21, R22, U35, U44.

**Preconditions**

- Initial max 5,000 points and strict deadline are adopted or replaced by measured ADR.

**Procedure**

1. Send 0, 1, 5,000 and 5,001 points; invalid timestamps; abort slow match.

**Observable pass assertions**

- Edge cases follow documented minimum/maximum; above-limit request is rejected without truncation.
- Cancellation/deadline frees bounded engine work and response has no late current-route overwrite.

**Planned evidence**

- `Planned: evidence/P12/P12-T016/manifest.json`
- `Planned: evidence/P12/P12-T016/trace-limits-cancellation.json`

<a id="p12-t017"></a>
### P12-T017 — Simple stop ordering preserves stops and endpoint policy

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T017/manifest.json). **Category:** happy_path. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R16, R21, U34, U42.

**Preconditions**

- Small graph has independently enumerated optimum for supported stop-order semantics.

**Procedure**

1. Optimise supported roundtrip/open route with repeated stops and explicit fixed-end policy.

**Observable pass assertions**

- Every requested stop occurrence appears as declared and fixed endpoints remain fixed.
- Returned order/path/metrics agree with supported bounded algorithm, without a fleet/time-window guarantee.

**Planned evidence**

- `Planned: evidence/P12/P12-T017/manifest.json`
- `Planned: evidence/P12/P12-T017/stop-order-oracle.json`

<a id="p12-t018"></a>
### P12-T018 — Stop ordering limits and unsupported fleet features

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T018/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R21, R22, U42.

**Preconditions**

- Initial maximum 10 stops and admitted optimisation options are frozen.

**Procedure**

1. Send at/above max, unreachable stop, time-window/fleet/capacity and unsupported endpoint constraints.

**Observable pass assertions**

- Limits and unsupported requirements are rejected explicitly, never silently ignored.
- Unreachable stops are identified; successful partial route is not mislabelled complete optimisation.

**Planned evidence**

- `Planned: evidence/P12/P12-T018/manifest.json`
- `Planned: evidence/P12/P12-T018/optimisation-limits.json`

<a id="p12-t019"></a>
### P12-T019 — Advanced feature timeout and per-feature load isolation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T019/manifest.json). **Category:** recovery. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R21, R22, R24, U35, U40, U41, U42, U44.

**Preconditions**

- Matrix/trace/isochrone/optimise have separate deadline/concurrency budgets.

**Procedure**

1. Saturate one advanced operation and stop its engine worker.

**Observable pass assertions**

- Feature returns typed timeout/unavailable or 429; independent map/postal and ordinary route capacity stay within declared isolation budget.
- Queued work is bounded and recovers after saturation; empty success is not fabricated.

**Planned evidence**

- `Planned: evidence/P12/P12-T019/manifest.json`
- `Planned: evidence/P12/P12-T019/advanced-isolation-drill.json`

<a id="p12-t031"></a>
### P12-T031 — Traffic and transit remain data-specific future gates

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T031/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W03, P12-W06. **Coverage:** R16, R31, U32, U43.

**Preconditions**

- Core graph is healthy but admitted traffic/GTFS feed/rights/calibration are absent.

**Procedure**

1. Inspect capability UI and request traffic/transit options.

**Observable pass assertions**

- Unavailable options remain explicit and static route mode works.
- An engine action or UI toggle alone does not count as traffic-aware ETA/transit coverage.

**Planned evidence**

- `Planned: evidence/P12/P12-T031/manifest.json`
- `Planned: evidence/P12/P12-T031/traffic-transit-gates.json`

<a id="p12-t032"></a>
### P12-T032 — Elevation samples align to requested path geometry

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T032/manifest.json). **Category:** data_quality. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R05, R21, U13, U51.

**Preconditions**

- Admitted DEM and known polyline have independently surveyed/reference sample locations/elevations.

**Procedure**

1. Request profile at declared sample spacing; inspect sample chainage, coordinates and route graph/DEM releases.

**Observable pass assertions**

- Samples follow requested geometry in traversal order with monotonic chainage and documented endpoint inclusion.
- Profile identifies DEM source/date/resolution and cannot be substituted by hillshade or terrain styling.

**Planned evidence**

- `Planned: evidence/P12/P12-T032/manifest.json`
- `Planned: evidence/P12/P12-T032/elevation-path-alignment.json`

<a id="p12-t033"></a>
### P12-T033 — Elevation units and vertical datum are explicit

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T033/manifest.json). **Category:** compatibility. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R05, R21, U13, U51.

**Preconditions**

- DEM has declared vertical datum/units; fixture has known elevations and ascent/descent calculation policy.

**Procedure**

1. Request supported output units; compare independent unit conversion and vertical reference.

**Observable pass assertions**

- Elevation/chainage units and vertical datum remain explicit and conversions match documented tolerance.
- No unapproved datum mixing or false survey-grade accuracy claim is made.

**Planned evidence**

- `Planned: evidence/P12/P12-T033/manifest.json`
- `Planned: evidence/P12/P12-T033/elevation-units-datum.json`

<a id="p12-t034"></a>
### P12-T034 — Elevation void and missing DEM samples remain unknown

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T034/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R05, R21, U13, U51.

**Preconditions**

- Path crosses no-data void and outside DEM coverage.

**Procedure**

1. Request profile with interpolation permitted and prohibited under frozen policy.

**Observable pass assertions**

- Unknown samples are marked missing/no-data; they are never silently zero elevation.
- Any interpolation is explicit with method/quality flag; absent DEM keeps feature blocked rather than inventing a flat profile.

**Planned evidence**

- `Planned: evidence/P12/P12-T034/manifest.json`
- `Planned: evidence/P12/P12-T034/elevation-no-data.json`

<a id="p12-t035"></a>
### P12-T035 — Elevation sample count and path limits

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T035/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R05, R21, R22, U13, U44, U51.

**Preconditions**

- Max vertices, path length, sample count/spacing, deadline and memory bounds are frozen.

**Procedure**

1. Test minimum/zero/negative spacing, exactly-limit and over-limit sample requests; cancel long profile.

**Observable pass assertions**

- Invalid/over-limit requests fail before unbounded allocation and valid request respects budget.
- Cancellation releases work and output never silently drops samples or creates precision beyond source resolution.

**Planned evidence**

- `Planned: evidence/P12/P12-T035/manifest.json`
- `Planned: evidence/P12/P12-T035/elevation-limits.json`

<a id="p12-t036"></a>
### P12-T036 — Elevation profile direction and release changes

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T036/manifest.json). **Category:** concurrency. **Stable milestone:** P12. **Work:** P12-W03. **Coverage:** R05, R21, R32, U13, U48, U51.

**Preconditions**

- Path forward/reverse and DEM D1/D2 with changed sample values exist.

**Procedure**

1. Start profile on D1; activate D2; reverse the path and request again.

**Observable pass assertions**

- Each profile is pinned to one DEM release; reverse profile preserves corresponding sample positions/order and declared ascent/descent semantics.
- Cache identity includes geometry/direction/sampling/DEM release so old elevation is not mislabeled current.

**Planned evidence**

- `Planned: evidence/P12/P12-T036/manifest.json`
- `Planned: evidence/P12/P12-T036/elevation-release-direction.json`

## Participating procedures owned elsewhere

- [XC-T016 — Inside matrix endpoints with outside connecting path](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t016); primary owner `OG31`. Coordinate inputs and evidence; execute once.
- [XC-T017 — Elevation void mistaken for zero or bridge road grade](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t017); primary owner `OG31`. Coordinate inputs and evidence; execute once.
- [XC-T025 — Cancelled large work recovers worker capacity](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t025); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Recorded maps/API execution — 22 October 2026

[Canonical P12-W03 proof](../../../evidence/P12/P12-W03/manifest.json) records
18 fresh native inventories, 120 TLS observations, the 90-case profile prerequisite,
independent occurrence-permutation/reachability/unit/sample oracles, 156 Go race
methods, fresh native directions, 70 foundation browser cells, eight lifecycle
and five packaging cases. The 740 unchanged feature browser cells retain their
historical scope. No rendered analysis UI or real-device test is added.

The API contract in `docs/development/ROUTING-ANALYSES.md` freezes units and
bounds. The distinct 25×25 case took 16.4 s, below its 20 s engineering deadline
but above the separate 3 s pilot target. Identity cells explicitly request zero
travel and do not assert road connectivity. Native raster polygons remain
approximate envelopes; selected authored reachability points pass independently.

Actual-source/India/DEM, product/private/session integration, full original
scenario variants and physical-device/production gates remain open. Native
cancellation proof covers connection cancellation/recovered request capacity,
plus a distinct actual worker stop/restart; arbitrary native CPU preemption and
independent map/postal load acceptance are not claimed. Admitted DEM survey/datum
acceptance remains blocked; the tested elevation source is explicitly synthetic.
The full-scenario procedure statuses and source bodies above remain preserved.


## Combined worker/control/analysis batch — 26 October 2026

- [x] Review existing coverage and exact prerequisite scope; retain first failures.
- [x] Distributed job claim, cancellation/generation and deterministic plan/receipt fences.
- [x] Actual tiny native build, completed retry and database/process restart replay.
- [x] Actual native graph queues feed the catalogue review bridge; explicit review stays separate.
- [x] Native approved exclusion/preference/vehicle controls precede directions and matrix pathfinding; current withdrawal and accepted in-flight policy remain distinct.
- [x] Distinct 25-by-25 matrix measures 1.69 seconds on a shared read-only Linux graph volume, with every original native/path/hash check retained. Host-bind timeout/failures remain historical.
- [x] Shared root/subpath Chromium/Firefox, current CI, eight lifecycle and five packaging cases pass.
- [x] Reconcile 150 canonical proofs with exact earlier manifest/source bytes retained. The final integrity receipt linked in execution state controls the final metadata gate.
- [ ] Full distributed release retention/reconstruction, complete mixed-version migration matrix, general legal/catalogue import and authenticated administration.
- [ ] Approved controls in matching/isochrone computation: currently explicitly unavailable when essential rules cannot be enforced.
- [ ] Full source quality/admission, approved country coverage, DEM/coastline, national resources/builds and original/whole-unit/production acceptance.

Native aggregate: `evidence/P13/combined-integration-runs/20261026T042849.422181Z/report.json`. This is engineering evidence; original scenario/package statuses are unchanged.


## Current analysis-control engineering proof — 27 October 2026

The existing 19-group native inventory passes with 90 prerequisite profile cases
and 141 first-party TLS observations in `evidence/P12/analysis-runs/20261027T004203.058267Z/report.json`. Extended controlled-serving
assertions cover identical expansion/contour protobuf policy, actual polygon and
preference effects, compatible truck height and initial restricted-edge refusal,
current withdrawal, empty-policy approximate matching, active-policy API/direct
refusal and safe correlated diagnostics. The actual SIGTERM/teardown receipt is
`evidence/P12/analysis-cancellation/20261027T004033.382258Z/report.json`. Current shared/final gate receipt: `evidence/P12/analysis-controls-final/20261027T004903.410789Z/report.json`. Original complete
scenario procedures/statuses above remain unchanged; real source/DEM, production
capacity, authenticated product, device and whole-unit acceptance remain open.
