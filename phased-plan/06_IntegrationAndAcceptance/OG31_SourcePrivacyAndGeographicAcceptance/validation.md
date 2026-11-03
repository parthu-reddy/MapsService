# OG31 — Detailed validation

**27 October2026 scoped continuation:** XC-T016 and XC-T027 isolated native coverage/diagnostic assertions pass. Source/legal/privacy/operator P15-W04 remains planned with its exact dependencies; no whole-package acceptance.

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P15-W04 | Operator-specific review complete; unsupported source/geography visibly excluded | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P15-T022](#p15-t022) — Source rights geographic and attribution acceptance | data_quality | P15-W04 |
| [P15-T023](#p15-t023) — User metadata publication moderation correction and retention | data_quality | P15-W04 |
| [P15-T025](#p15-t025) — Cross-browser language accessibility final gate | compatibility | P15-W04, P15-W05 |
| [XC-T006](#xc-t006) — Reused edge number points to a different road | data_quality | P10-W06, P13-W04, P15-W04 |
| [XC-T015](#xc-t015) — Geocoder country hint versus official product coverage | data_quality | P11-W03, P11-W04, P15-W04 |
| [XC-T016](#xc-t016) — Inside matrix endpoints with outside connecting path | boundary | P12-W03, P12-W06, P15-W04 |
| [XC-T017](#xc-t017) — Elevation void mistaken for zero or bridge road grade | data_quality | P12-W02, P12-W03, P15-W04 |
| [XC-T026](#xc-t026) — Locale change during search editing and style reload | compatibility | P08-W03, P10-W03, P11-W05, P12-W05, P15-W04 |
| [XC-T027](#xc-t027) — Three-metre diagnostic cannot rewrite exact graph | data_quality | P07-W02, P07-W06, P14-W04, P15-W04 |
| [XC-T028](#xc-t028) — Unadmitted extension stays unavailable in core client | negative | P06-W04, P12-W02, P15-W04 |

## Reproducible procedures

<a id="p15-t022"></a>
### P15-T022 — Source rights geographic and attribution acceptance

**Status:** passed within the declared source/operator review; [reviewed evidence](../../../evidence/P15/scenarios/P15-T022/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P15-W04. **Coverage:** R02, R03, R05, R27, U01, U02, U06, U10, U12, U14.

**Preconditions**

- Actual India/source/DEM/political display products and operator-specific review evidence exist.

**Procedure**

1. Review exact licences/terms, allowed geography, attribution/export/publication and displayed source dates.

**Observable pass assertions**

- Required original source/permission and geographic quality gates pass or visibly block launch.
- Public availability of a URL is not counted as redistribution/accuracy/legal approval.

**Planned evidence**

- `Planned: evidence/P15/P15-T022/manifest.json`
- `Planned: evidence/P15/P15-T022/source-geography-acceptance.json`

<a id="p15-t023"></a>
### P15-T023 — User metadata publication moderation correction and retention

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P15. **Work:** P15-W04. **Coverage:** R14, R20, R29, U28, U29, U30, U49, U50.

**Preconditions**

- Operator has adopted publication/retention/moderation policy with separate editor/publisher roles.

**Procedure**

1. Publish/correct/report/withdraw authorised records; test retention/deletion and disputes.

**Observable pass assertions**

- Policy is implemented consistently across current projections/history/audit/backups under adopted rules.
- Unsourced/editor-entered record is not falsely labelled official or verified; unresolved policy blocks publication gate.

**Planned evidence**

- `Planned: evidence/P15/P15-T023/manifest.json`
- `Planned: evidence/P15/P15-T023/metadata-policy-acceptance.json`

<a id="p15-t025"></a>
### P15-T025 — Cross-browser language accessibility final gate

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P15. **Work:** P15-W04, P15-W05. **Coverage:** R22, R30, R34, U06, U11, U23, U34, U45.

**Preconditions**

- Pinned Chromium/Firefox/WebKit and real mobile supported-language/device matrix exists.

**Procedure**

1. Repeat public/editor/search/routing/metadata workflows with keyboard, screen-reader checks and weak network.

**Observable pass assertions**

- Supported matrix passes functional/ACL/readability criteria with actual evidence and recorded limitations.
- No launch acceptance from desktop-only screenshots, colour-only feedback or untested native-script glyph coverage.

**Planned evidence**

- `Planned: evidence/P15/P15-T025/manifest.json`
- `Planned: evidence/P15/P15-T025/browser-accessibility-final.json`

<a id="xc-t006"></a>
### XC-T006 — Reused edge number points to a different road

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T006/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P10-W06, P13-W04, P15-W04. **Coverage:** R18, R19, R32, U37, U38.

**Preconditions**

- Use G1 and G2 fixtures where a numeric edge identifier refers to different physical roads.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Activate G2 after attempting road-record rebinding.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Stable subject/anchors and graph version determine association; the old number alone cannot transfer metadata.
- Ambiguous/deleted road associations become review-required and public enrichment remains honest.

**Planned evidence**

- `evidence/P15/scenarios/XC-T006/manifest.json`
- `evidence/P15/scenarios/XC-T006/cross-service-trace.json`

<a id="xc-t015"></a>
### XC-T015 — Geocoder country hint versus official product coverage

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T015/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P11-W03, P11-W04, P15-W04. **Coverage:** R02, R28, R35, U02.

**Preconditions**

- Use search/reverse fixtures whose OSM country assignment and product-admitted polygon disagree.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Search by name/country hint and select results as route endpoints.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Official product coverage policy is enforced after engine filtering; hints or a bounding box cannot admit unsupported geography.
- Source/confidence/missing-address information remains explicit.

**Planned evidence**

- `evidence/P15/scenarios/XC-T015/manifest.json`
- `evidence/P15/scenarios/XC-T015/cross-service-trace.json`

<a id="xc-t016"></a>
### XC-T016 — Inside matrix endpoints with outside connecting path

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T016/manifest.json). **Category:** boundary. **Stable milestone:** P15. **Work:** P12-W03, P12-W06, P15-W04. **Coverage:** R02, R21, U40, U41.

**Preconditions**

- Use endpoints inside coverage whose only connecting graph path leaves it.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request matrix and reachability analysis under the advertised covered-only policy.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The implementation proves path/graph admission or keeps the affected capability/cell unavailable; endpoint checks and clipped pictures cannot certify the invariant.
- Unreachable/unknown cells are not fabricated zero costs.

**Planned evidence**

- `evidence/P15/scenarios/XC-T016/manifest.json`
- `evidence/P15/scenarios/XC-T016/cross-service-trace.json`

<a id="xc-t017"></a>
### XC-T017 — Elevation void mistaken for zero or bridge road grade

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T017/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P12-W02, P12-W03, P15-W04. **Coverage:** R05, R21, U13, U51.

**Preconditions**

- Use flat/ramp/void DEM fixtures with declared datum and a route over a bridge crossing terrain at another level.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request a sampled profile and terrain display with mixed valid/void coverage.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Sample order/units/source/no-data are explicit; void is not zero metres and terrain does not prove bridge deck elevation.
- No precise slope/safety claim is inferred beyond source resolution and semantics.

**Planned evidence**

- `evidence/P15/scenarios/XC-T017/manifest.json`
- `evidence/P15/scenarios/XC-T017/cross-service-trace.json`

<a id="xc-t026"></a>
### XC-T026 — Locale change during search editing and style reload

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P15. **Work:** P08-W03, P10-W03, P11-W05, P12-W05, P15-W04. **Coverage:** R12, R20, R28, R30, U10, U27, U28, U50.

**Preconditions**

- Keep an unsaved Unicode metadata/area draft and active multilingual search with fallback glyphs.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Change locale/style/orientation while an older query response arrives.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Draft values and stable field keys are preserved; stale responses do not replace current selection and accepted glyphs remain legible.
- Language labels never rename stored arbitrary keys or leak private search data.

**Planned evidence**

- `evidence/P15/scenarios/XC-T026/manifest.json`
- `evidence/P15/scenarios/XC-T026/cross-service-trace.json`

<a id="xc-t027"></a>
### XC-T027 — Three-metre diagnostic cannot rewrite exact graph

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T027/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P07-W02, P07-W06, P14-W04, P15-W04. **Coverage:** R08, R09, R13, U16, U18, U19, U52.

**Preconditions**

- Use exact edge, sub-three-metre gap and slight interior-overlap fixtures with known canonical answer hashes.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run proximity diagnostics and an optimisation/rebuild, then compare canonical cached/uncached neighbours.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Gaps/overlaps remain distinct from exact shared edges and true lengths; diagnostics cannot contaminate canonical cache.
- A faster but semantically altered algorithm fails acceptance regardless of latency.

**Planned evidence**

- `evidence/P15/scenarios/XC-T027/manifest.json`
- `evidence/P15/scenarios/XC-T027/cross-service-trace.json`

<a id="xc-t028"></a>
### XC-T028 — Unadmitted extension stays unavailable in core client

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T028/manifest.json). **Category:** negative. **Stable milestone:** P15. **Work:** P06-W04, P12-W02, P15-W04. **Coverage:** R05, R27, R31, U12, U13, U43.

**Preconditions**

- Serve accepted core map with no admitted satellite/traffic/transit feed and an arbitrary unvalidated mounted file.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Open styles/capabilities/route modes and try direct extension URLs.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Capability states remain explicitly unavailable and no unadmitted source auto-publishes or fabricates live results.
- Core public and editor workflows remain independently usable.

**Planned evidence**

- `evidence/P15/scenarios/XC-T028/manifest.json`
- `evidence/P15/scenarios/XC-T028/cross-service-trace.json`

## Participating procedures owned elsewhere

- [P15-T005 — Private resource path matrix includes every derivative](../OG29_SecurityAcceptance/validation.md#p15-t005); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [P15-T008 — Telemetry secrets and location retention audit](../OG29_SecurityAcceptance/validation.md#p15-t008); primary owner `OG29`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
