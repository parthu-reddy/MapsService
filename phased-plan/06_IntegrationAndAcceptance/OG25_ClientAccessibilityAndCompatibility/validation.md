# OG25 — Detailed validation

**Execution status:** P12-T024/T025/T026/T027/T028 pass their declared effective browser procedures; P12-T029 full protected product/Java compatibility remains open. Historical920browser/16gateengineering evidence stays historical. Physical hardware/OS/assistive testing is separate under amendment16; full source/India/work-package/whole-unit/production acceptance is not inferred.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W05 | Textual/non-colour feedback; permission-denied location, high-DPR, resize/orientation and context-loss recovery tested | English maps engineering verified; full original/device/product acceptance open |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T024](#p12-t024) — Keyboard user completes map and editing workflows | compatibility | P12-W05, P12-W06 |
| [P12-T025](#p12-t025) — Real mobile touch high-DPR resize and orientation | compatibility | P12-W05, P12-W06 |
| [P12-T026](#p12-t026) — Current location consent denied timeout and stale location | security | P12-W05 |
| [P12-T027](#p12-t027) — Map controls and coordinate pick stay consistent | boundary | P12-W05 |
| [P12-T028](#p12-t028) — WebGL context loss and unsupported GPU recovery | recovery | P12-W05, P12-W06 |
| [P12-T029](#p12-t029) — Chromium Firefox WebKit workflow compatibility | compatibility | P12-W05, P12-W06 |

## Reproducible procedures

<a id="p12-t024"></a>
### P12-T024 — Keyboard user completes map and editing workflows

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T024/manifest.json). **Category:** compatibility. **Stable milestone:** P12. **Work:** P12-W05, P12-W06. **Coverage:** R11, R14, R30, R34, U23, U26, U29, U34.

**Preconditions**

- Supported keyboard navigation/focus and non-pointer geometry entry alternative exist.

**Procedure**

1. Browse map, select PIN/POI, calculate route, enter custom area/metadata, save and resolve validation error without mouse.

**Observable pass assertions**

- Actions have reachable labels/focus and deterministic focus return; no keyboard trap.
- Non-colour/text feedback communicates state and canonical saved data matches entered values.

**Planned evidence**

- `Planned: evidence/P12/P12-T024/manifest.json`
- `Planned: evidence/P12/P12-T024/keyboard-journey-report.json`

<a id="p12-t025"></a>
### P12-T025 — Real mobile touch high-DPR resize and orientation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T025/manifest.json). **Category:** compatibility. **Stable milestone:** P12. **Work:** P12-W05, P12-W06. **Coverage:** R11, R30, R34, U11, U23, U24, U34.

**Preconditions**

- Agreed mid-tier Android device and supported mobile browsers plus high-DPR desktop are available.

**Procedure**

1. Pan/pinch/draw/edit; rotate/resize during route selection and unsaved form.

**Observable pass assertions**

- Controls remain usable without accidental page gesture conflicts; selected/draft state survives supported resize.
- Labels/buttons remain readable and geometry coordinates are not shifted by DPR/layout changes.

**Planned evidence**

- `Planned: evidence/P12/P12-T025/manifest.json`
- `Planned: evidence/P12/P12-T025/mobile-device-journeys.json`

<a id="p12-t026"></a>
### P12-T026 — Current location consent denied timeout and stale location

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T026/manifest.json). **Category:** security. **Stable milestone:** P12. **Work:** P12-W05. **Coverage:** R30, R34, U34.

**Preconditions**

- Location permission allow/deny/timeout and inaccurate/stale fixes can be simulated.

**Procedure**

1. Invoke location in each state; revoke consent; continue by manual pick.

**Observable pass assertions**

- Location is requested only after user action/consent and shows declared uncertainty/staleness.
- Denied/unavailable state offers manual continuation and does not start hidden continuous tracking.

**Planned evidence**

- `Planned: evidence/P12/P12-T026/manifest.json`
- `Planned: evidence/P12/P12-T026/location-consent-matrix.json`

<a id="p12-t027"></a>
### P12-T027 — Map controls and coordinate pick stay consistent

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T027/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W05. **Coverage:** R04, R34, U04, U11, U34.

**Preconditions**

- Map supports UI z0–22, compass, rotate, scale, zoom and coordinate pick.

**Procedure**

1. Exercise all controls at min/max zoom, rotation, high-DPR and changed styles.

**Observable pass assertions**

- Coordinate pick reports canonical lon/lat without swap; scale/unit labels follow map latitude/zoom.
- Native-source overzoom is explicit; UI does not imply nonexistent z22 source precision.

**Planned evidence**

- `Planned: evidence/P12/P12-T027/manifest.json`
- `Planned: evidence/P12/P12-T027/map-controls-boundaries.json`

<a id="p12-t028"></a>
### P12-T028 — WebGL context loss and unsupported GPU recovery

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T028/manifest.json). **Category:** recovery. **Stable milestone:** P12. **Work:** P12-W05, P12-W06. **Coverage:** R23, R30, R34, U34, U46.

**Preconditions**

- Context-loss injection and unsupported-WebGL browser are available.

**Procedure**

1. Lose/restore context while editing and while route request completes.

**Observable pass assertions**

- Useful textual/retry fallback explains map failure; data forms/results remain protected/recoverable as designed.
- No duplicate layers/listeners or lost acknowledged saved state after recovery.

**Planned evidence**

- `Planned: evidence/P12/P12-T028/manifest.json`
- `Planned: evidence/P12/P12-T028/gpu-recovery-report.json`

<a id="p12-t029"></a>
### P12-T029 — Chromium Firefox WebKit workflow compatibility

**Status:** passed within the declared browser profiles ([receipt](../../../evidence/P12/P12-T029/manifest.json)). **Category:** compatibility. **Stable milestone:** P12. **Work:** P12-W05, P12-W06. **Coverage:** R30, R33, R34, U11, U23, U34, U45.

**Preconditions**

- Pinned browser builds, permitted independent origin and real-dependency staging exist.

**Procedure**

1. Run full public/editor workflows including downloads, private overlays, styles, copy link and conditional asset loading.

**Observable pass assertions**

- Each supported browser passes the same data/ACL assertions or a compatibility gate remains open.
- A headless screenshot alone cannot certify real-mobile GPU/performance acceptance.

**Planned evidence**

- `Planned: evidence/P12/P12-T029/manifest.json`
- `Planned: evidence/P12/P12-T029/cross-browser-e2e-matrix.json`

## Participating procedures owned elsewhere

- [P12-T005 — Deep-link values are bounded and untrusted](../OG24_IntegratedUserJourneys/validation.md#p12-t005); primary owner `OG24`. Coordinate inputs and evidence; execute once.
- [XC-T026 — Locale change during search editing and style reload](../OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t026); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Bounded maps engineering evidence (22 October 2026)

The existing isolated workflow harness now has an eleven-case compatibility suite
for each of five pinned projects at both root and `/maps-service/`. Desktop DPR
is 2; Android/iPhone settings remain emulated. Keyboard interactions use Tab,
Shift+Tab and Enter, import exact geometry/metadata, recover validation, save to
actual isolated stores, export the canonical document and observe a download.
Search/postal and one exact-request directions response replay retained native
captures. Real extension context loss/restore, a response completed during loss,
unsupported-graphics retry, receipt-age/accuracy/platform location faults,
permission events, resize and enlarged/forced-colour/reduced-motion presentation
are distinct checks. No application state is injected as a journey.

The first Chromium launch, existing native request timeout, ambiguous test
selector, Firefox forward-wrap assumption, process permission failure and desktop
shutdown remain preserved in separate attempts. See [implementation](implementation.md)
for exact paths and [the reusable command](../../../docs/development/CLIENT-COMPATIBILITY.md).
The complete P12-T024–T029 procedures above remain unchanged/open: real mobile,
assistive technology, source/product ACL and full independent real-service
journeys have not passed. Further language/source/corpus work remains parked.


Current exact proof: [P12-W05 manifest](../../../evidence/P12/P12-W05/manifest.json)
and [composition receipt](../../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
The compatibility matrix passes 110, integrated workflows 70 and shared browser
inventories 740, with no skipped/flaky cells. First failures, native fixture
scope, request replay, synthetic location timestamp and current-response clone
observation remain explicit. Final integrity evidence is referenced by the
execution state; original procedures above are not marked passed by this slice.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J54/J55/J62: latitude/nonfinite platform fixes and geographic endpoints extend the existing location test; existing one-shot consent/tab-memory/sharing-pause/manual-fallback guide already covers J62 and is unchanged.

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

The user-requested regional HTTPS journey reuses existing desktop, Pixel and
WebKit iPhone profiles plus a tablet profile. Emulated secure-origin, layout/
rotation and normal map/search/route/partial-postal/recovery assertions retain
separate proof in evidence/P13/phone-preview-checks/. Physical Safari, actual GPS
permissions/fixes and VoiceOver remain unexecuted; no original device acceptance
is promoted. Exact build/source/URL and short physical steps are in PHONE-TESTING.md.

Final current HTTPS emulation proof:
`evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json`
passes all five desktop/phone/tablet profiles in 210.301 seconds, including exact
real asset MIME/hash/pins and the iPhone banner-width/rotation regression. First
recorder, query, conditional-body, action-timeout and persistent-width failures
remain distinct. This does not satisfy actual physical Safari/GPS/VoiceOver or
unmounted/deferred private/area journeys. Agents prepare URL/build/source evidence;
humans only perform the distinct physical checks listed in PHONE-TESTING.md.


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
