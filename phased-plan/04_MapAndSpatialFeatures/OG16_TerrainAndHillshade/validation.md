# OG16 — Detailed validation

**Execution status:** P12-T008 passes within its declared procedure. Only unavailable-satellite capability acceptance has started. DEM-derived terrain/hillshade implementation and P12-W02 acceptance remain unstarted/source-gated.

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

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P12. **Work:** P12-W02, P12-W06. **Coverage:** R03, R05, R27, U10, U13.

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

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P12. **Work:** P12-W02. **Coverage:** R05, R27, U10, U13.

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
