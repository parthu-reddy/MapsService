# OG09 — Detailed validation

**Execution status:** All nine primary procedures have scoped passes. Participating scenarios and whole-unit acceptance remain open. See [implementation.md](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P06-W04 | Independent ACL/filter checks; stable feature references; consent/deny/timeout and ordinary controls work | Public maps slice verified; full acceptance pending |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P06-T018](#p06-t018) — Filter changes agree with decoded allowed feature sets | data_quality | P06-W04 |
| [P06-T019](#p06-t019) — Malformed filter and injection values never become SQL | security | P06-W04 |
| [P06-T021](#p06-t021) — Feature inspector distinguishes types releases and missing attributes | data_quality | P06-W04 |
| [P06-T022](#p06-t022) — Map controls preserve intended view across supported range | compatibility | P06-W04, P06-W06 |
| [P06-T023](#p06-t023) — Coordinate picker uses longitude latitude and finite range | boundary | P06-W04 |
| [P06-T024](#p06-t024) — Current location requires explicit consent | security | P06-W04 |
| [P06-T025](#p06-t025) — Denied timed-out and insecure-context location remain usable | recovery | P06-W04 |
| [P06-T026](#p06-t026) — Safe view link restores public view without private payload | security | P06-W04 |
| [P06-T030](#p06-t030) — Stale viewport responses cannot overwrite latest view | concurrency | P06-W04, P06-W06 |

## Reproducible procedures

<a id="p06-t018"></a>
### P06-T018 — Filter changes agree with decoded allowed feature sets

**Status:** passed with the pinned local synthetic archive, native postal data, pinned Chromium and two real local identity sessions. **Category:** data_quality. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R06, U08, U09.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use known PIN/custom/POI/highway/state fixture IDs and stable administrative IDs.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Toggle each filter and compare API/MVT/visible selected IDs with oracle.

**Observable pass assertions**

- Only declared presentation subset changes; state IDs are exact and ACL filtering cannot be disabled.

**Planned evidence**

- `evidence/P06/scenarios/P06-T018/manifest.json`
- `evidence/P06/scenarios/P06-T018/filter-content-report.json`

<a id="p06-t019"></a>
### P06-T019 — Malformed filter and injection values never become SQL

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T019/manifest.json). **Category:** security. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R06, R14, U08, U09, U30.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use unknown highway/state IDs, SQL-like strings and forged role=admin values.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Send them through tile/API/UI filter entry points.

**Observable pass assertions**

- Invalid values receive safe validation errors; queries stay whitelisted and no private content or stack trace appears.

**Planned evidence**

- `evidence/P06/scenarios/P06-T019/manifest.json`
- `evidence/P06/scenarios/P06-T019/filter-injection-report.json`

<a id="p06-t021"></a>
### P06-T021 — Feature inspector distinguishes types releases and missing attributes

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T021/manifest.json). **Category:** data_quality. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R35.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use same-number node/way IDs, a deleted feature and a POI with no name/address.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Click road/POI and load detail across the pinned release.

**Observable pass assertions**

- Correct source/type/release appears; absent attributes are unknown rather than invented and deleted/stale IDs have explicit state.

**Planned evidence**

- `evidence/P06/scenarios/P06-T021/manifest.json`
- `evidence/P06/scenarios/P06-T021/feature-inspector-report.json`

<a id="p06-t022"></a>
### P06-T022 — Map controls preserve intended view across supported range

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T022/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W04, P06-W06. **Coverage:** R04, R34, U11.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use agreed viewport/browser matrix and native max zoom versus UI z0–22 declaration.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Pan/zoom/rotate; reset compass; inspect scale at low/high zoom and latitude.

**Observable pass assertions**

- Controls are operable; z22 overzoom stays usable without claiming additional native precision; scale/coordinates remain consistent.

**Planned evidence**

- `evidence/P06/scenarios/P06-T022/manifest.json`
- `evidence/P06/scenarios/P06-T022/map-controls-report.json`

<a id="p06-t023"></a>
### P06-T023 — Coordinate picker uses longitude latitude and finite range

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T023/manifest.json). **Category:** boundary. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R02, R34.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a known point, out-of-range input and high precision valid coordinates.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Pick/type coordinates and inspect displayed/API location.

**Observable pass assertions**

- Known point round-trips in lon/lat order; invalid/nonfinite values are rejected; valid canonical precision is not silently truncated.

**Planned evidence**

- `evidence/P06/scenarios/P06-T023/manifest.json`
- `evidence/P06/scenarios/P06-T023/coordinate-picker-report.json`

<a id="p06-t024"></a>
### P06-T024 — Current location requires explicit consent

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T024/manifest.json). **Category:** security. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R34.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a browser with no stored location permission and a known mock coordinate in the browser test fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Load map without invoking location; then select locate and allow permission.

**Observable pass assertions**

- No geolocation request occurs before action/consent; allowed location is shown and not added to public URLs/logs by default.

**Planned evidence**

- `evidence/P06/scenarios/P06-T024/manifest.json`
- `evidence/P06/scenarios/P06-T024/geolocation-consent-report.json`

<a id="p06-t025"></a>
### P06-T025 — Denied timed-out and insecure-context location remain usable

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T025/manifest.json). **Category:** recovery. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R30, R34.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Run denied, timeout and unsupported/insecure geolocation cases separately.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Select locate, observe feedback and continue manual browsing/picking.

**Observable pass assertions**

- Each gets a useful explicit state without endless retry; normal map controls remain operable and no fake position is shown.

**Planned evidence**

- `evidence/P06/scenarios/P06-T025/manifest.json`
- `evidence/P06/scenarios/P06-T025/geolocation-failure-report.json`

<a id="p06-t026"></a>
### P06-T026 — Safe view link restores public view without private payload

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T026/manifest.json). **Category:** security. **Stable milestone:** P06. **Work:** P06-W04. **Coverage:** R14, R34.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use public view parameters plus a selected private area and malicious URL parameters.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Create/open a view link as another actor; parse unknown/malformed parameters.

**Observable pass assertions**

- Only allowed public view state is restored; private coordinates/IDs/metadata/tokens are excluded by default and invalid values are rejected.

**Planned evidence**

- `evidence/P06/scenarios/P06-T026/manifest.json`
- `evidence/P06/scenarios/P06-T026/view-link-report.json`

<a id="p06-t030"></a>
### P06-T030 — Stale viewport responses cannot overwrite latest view

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T030/manifest.json). **Category:** concurrency. **Stable milestone:** P06. **Work:** P06-W04, P06-W06. **Coverage:** R06, R34, U08, U11.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Delay tile/feature/filter responses while quickly changing view/filter/release.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Deliver responses in reversed order.

**Observable pass assertions**

- Only matching current request/release state updates UI; stale selected IDs and old filters do not reappear.

**Planned evidence**

- `evidence/P06/scenarios/P06-T030/manifest.json`
- `evidence/P06/scenarios/P06-T030/viewport-race-report.json`

## Participating procedures owned elsewhere

- [P06-T017 — Terrain and imagery capability state is truthful](../OG08_PublicMapHosting/validation.md#p06-t017); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [P06-T020 — Equivalent filter order produces equivalent cache identity](../OG08_PublicMapHosting/validation.md#p06-t020); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [XC-T028 — Unadmitted extension stays unavailable in core client](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t028); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Verified public slice — 20 October 2026

[Canonical proof](../../../evidence/P06/P06-W04/manifest.json) and
[implementation record](implementation.md) retain 60 root plus 60 subpath fresh
browser cells, six native asset/hosting race methods, five public-state methods,
47 HTTPS observations per base, current CI, 70 foundation cells and reviewed
ready-state desktop/mobile images. Failures/selective runs are not added to those
fresh inventory totals. Physical-device evidence is not supplied by emulation.

| Full scenario (still pending) | Actual public supporting evidence | Remaining full-procedure boundary |
|---|---|---|
| P06-T018 | Road/POI/class UI and rendered reference checks; filter survives style replacement | Private actors/ACLs, stable state/PIN/custom data and independent client |
| P06-T019 | Strict public view/filter model and four native immutable-tile query/role/injection denials | Complete future API/filter/private actor variants |
| P06-T021 | Actual click/list inspection, release-qualified string IDs and unknown fields; same-number/large-ID model checks | Canonical detail/deletion/stale release lookup and private integration |
| P06-T022 | Compass, zoom, scale, effective z0/overzoom z22, desktop/emulated rendering and precision | Complete gesture/range matrix and independent client; real devices |
| P06-T023 | Exact input precision, finite/range/lexical boundaries and rendered coordinate entry/pick | Complete shared full-procedure prerequisites and physical coverage |
| P06-T024 | Zero API calls before Locate; browser mock grant, marker and default sharing prevention | Complete independent/private preconditions and actual device permission UI |
| P06-T025 | Separate denied/timeout/unavailable/silent/unsupported/simulated-insecure states; manual browsing recovery | Actual platform/device matrix and full shared prerequisites |
| P06-T026 | Whitelisted link roundtrip and forged/private/malformed parameter rejection | Selected private area and cross-actor authorization |
| P06-T030 | Current-idle click guard, cleared stale selection and superseded resource success/failure model/recovery | Reversed tile/feature/filter/release/private-overlay matrix |

P06-T017/XC-T028 receive truthful absence-of-DEM/imagery/extension UI support.
P06-T020 receives canonical public presentation-model support; no filtered server
cache identity is claimed because immutable public tile URLs accept no filter query.
Original scenario statuses and procedure bodies are preserved. Full work-package
and OG09 closeout remain open, so no unit lessons file is created.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J49/J50/J53/J56: public source IDs now follow the unchanged discovery schema and Go 19-digit decimal contract; frozen input filters, generated invalid views and decoded duplicate query keys are covered. Routing edge IDs retain their separate contract.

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


## Verified regional location correction — 26 October 2026

An accepted one-shot fix is checked against the configured regional bounds before
creating a marker or moving the camera. Outside coverage, the UI gives an explicit
message and retains browsing; sharing stays paused. Inside coverage, the map is
focused/brought into view and its actual marker is visible. No user location was
collected. All original acceptance checkboxes and external gates remain unchanged.

Five current local browser profiles pass across two selective receipts:
`evidence/P13/phone-preview-checks/20261026T170248.095446Z/report.json` and
`evidence/P13/phone-preview-checks/20261026T170406.097653Z/report.json`.
Actual HTTPS iPhone emulation passes at `evidence/P13/phone-preview-checks/20261026T165923.457174Z/report.json`.
The full local Firefox regional map/search/routing journey, including exact pins,
bytes and recovery, passes at `evidence/P13/phone-preview-checks/20261026T170041.577057Z/report.json`.
Strict browser build, existing location model and contracts-check pass. Earlier
startup, recorder and pointer/idle timing failures are retained separately.
Source snapshots, runtime restoration and final receipt: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.
This is scoped browser engineering; physical Safari/GPS/VoiceOver, national/source,
private identity, operator, full original scenarios and production remain open.


## Original18 checkpoint — 30 October 2026

P06-T018 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.
