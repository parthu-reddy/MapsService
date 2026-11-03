# OG16 — Detailed validation

**Execution status:** P12-T008 passes within its declared procedure. Only unavailable-satellite capability acceptance has started. Unmounted DEM raster/encoding/hillshade engineering is verified; admitted application terrain and P12-W02 acceptance remain source/dependency-gated.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W02 | Terrain shows real DEM-derived content; satellite unavailable state has no broken network loop | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T006](#p12-t006) — Terrain hillshade requires admitted DEM | data_quality | P12-W02, P12-W06 |
| [P12-T007](#p12-t007) — DEM encoding seams voids and zoom behaviour | boundary | P12-W02 |
| [P12-T008](#p12-t008) — Satellite unavailable state is stable and informative | negative | P12-W02 |

## Reproducible procedures

<a id="p12-t006"></a>
### P12-T006 — Terrain hillshade requires admitted DEM

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T006/manifest.json). **Category:** data_quality. **Stable milestone:** P12. **Work:** P12-W02, P12-W06. **Coverage:** R03, R05, R27, U10, U13.

**Preconditions**

- DEM source, vertical datum, resolution, bounds, no-data and redistribution gates can be passed or withheld.

**Procedure**

1. Try terrain with missing/unadmitted DEM; then activate accepted fixture product and inspect content.

**Observable pass assertions**

- Missing source remains an explicit blocked terrain gate, not a flat recoloured streets theme.
- Admitted terrain uses actual elevation-derived content with source/date/attribution and declared precision.

**Planned evidence**

- `Planned: evidence/P12/P12-T006/manifest.json`
- `Planned: evidence/P12/P12-T006/terrain-admission-report.json`

<a id="p12-t007"></a>
### P12-T007 — DEM encoding seams voids and zoom behaviour

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T007/manifest.json). **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W02. **Coverage:** R05, R27, U10, U13.

**Preconditions**

- Known sample elevations, no-data holes, adjoining tiles and native zoom limits exist.

**Procedure**

1. Decode/render terrain at tile seams, void boundaries and overzoom levels.

**Observable pass assertions**

- Elevations/encoding match independent samples within frozen source tolerance; no vertical spikes or wrapped no-data values.
- Missing coverage/overzoom is explicit and does not imply new source precision.

**Planned evidence**

- `Planned: evidence/P12/P12-T007/manifest.json`
- `Planned: evidence/P12/P12-T007/dem-decoder-fixtures.json`

<a id="p12-t008"></a>
### P12-T008 — Satellite unavailable state is stable and informative

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T008/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W02. **Coverage:** R05, R27, U12.

**Preconditions**

- No licensed imagery product has been activated.

**Procedure**

1. Open style picker; attempt satellite/hybrid; inspect network and repeated navigation.

**Observable pass assertions**

- Unavailable capability explains missing activation/source state and streets/terrain remain usable.
- No broken-image tiles, retry loop or implicit third-party imagery call appears.

**Planned evidence**

- `Planned: evidence/P12/P12-T008/manifest.json`
- `Planned: evidence/P12/P12-T008/imagery-unavailable-e2e.json`

## Participating procedures owned elsewhere

- [XC-T017 — Elevation void mistaken for zero or bridge road grade](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t017); primary owner `OG31`. Coordinate inputs and evidence; execute once.
- [XC-T028 — Unadmitted extension stays unavailable in core client](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t028); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## 30 October 2026 — supporting current terrain integration

Go renderer/HTTP current admission, footprint/void/overzoom, concurrency, response
fences and safe transport checks support the optional main-workspace controls.
Two fresh exact browser cases pass: Firefox root `evidence/P06/map-runs/20261030T115105.305453Z/report.json`
and Chromiumsubpath `evidence/P06/map-runs/20261030T115150.641456Z/report.json`.
Actual analytic source-generated pixels, metadata,3Dterrain/hillshade, style
restoration,z22native14cap, automaticwithdrawal and Streets recovery are observed.
The source is explicitly synthetic and fixture-only admitted; the real DEM is
not mounted. Original procedure and package states above remain unchanged.
Scope/first failures/source QA and Java handoff: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z`.


### Final current-source cycle — 30 October 2026

Source review corrected the unconfigured-elevation status reset; old successes
remain historical. Final Firefoxroot1case17.325s: `evidence/P06/map-runs/20261030T120050.942778Z/report.json`. Final Chromium
subpath1case48.917s: `evidence/P06/map-runs/20261030T120142.024480Z/report.json`. SameactualHTTP/pixels/style/nativezoom/
withdrawal/recovery assertions pass; no skips/retries/flakes. Shared14gateCI
passes at `evidence/P03/ci-runs/20261030T120248.359747Z/report.json`. No actual DEM admission or Java activation.
Historical canonical evidence is preserved at `evidence/P13/regional-history/20261030T115728.968725Z/report.json`.
