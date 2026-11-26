# OG26 — Detailed validation

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W06 | No mock-only capability counted; public and editor workflows pass after restarts | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T030](#p12-t030) — Restart preserves full public and editor journeys | recovery | P12-W06 |

## Reproducible procedures

<a id="p12-t030"></a>
### P12-T030 — Restart preserves full public and editor journeys

**Status:** original acceptance passed on the owned two-edge Java/Go composition. [Evidence](../../../evidence/P12/scenarios/P12-T030/nine-resilience/manifest.json). **Category:** recovery. **Stable milestone:** P12. **Work:** P12-W06. **Coverage:** R15, R17, R20, R23, R24, U26, U31, U36, U45, U46, U50.

**Preconditions**

- Actual services with persistent state and public/editor data exist.

**Procedure**

1. Complete save/publish/calculate journeys; restart API/DB/cache/engine in permitted test environment; repeat reads.

**Observable pass assertions**

- Acknowledged areas/metadata/saved paths/grants survive and overlays reconcile to committed revision.
- Dependency startup readiness is honest and no fixture/mock substitute is counted as real service acceptance.

**Planned evidence**

- `Planned: evidence/P12/P12-T030/manifest.json`
- `Planned: evidence/P12/P12-T030/restart-e2e-evidence.json`

## Participating procedures owned elsewhere

- [P12-T001 — Public self-hosted map survives blocked external vendor network](../OG24_IntegratedUserJourneys/validation.md#p12-t001); primary owner `OG24`. Coordinate inputs and evidence; execute once.
- [P12-T002 — Selection persists across style changes and reload](../OG24_IntegratedUserJourneys/validation.md#p12-t002); primary owner `OG24`. Coordinate inputs and evidence; execute once.
- [P12-T003 — Layer state and public filters survive complete workflows](../OG24_IntegratedUserJourneys/validation.md#p12-t003); primary owner `OG24`. Coordinate inputs and evidence; execute once.
- [P12-T006 — Terrain hillshade requires admitted DEM](../../04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006); primary owner `OG16`. Coordinate inputs and evidence; execute once.
- [P12-T024 — Keyboard user completes map and editing workflows](../OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t024); primary owner `OG25`. Coordinate inputs and evidence; execute once.
- [P12-T025 — Real mobile touch high-DPR resize and orientation](../OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t025); primary owner `OG25`. Coordinate inputs and evidence; execute once.
- [P12-T028 — WebGL context loss and unsupported GPU recovery](../OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t028); primary owner `OG25`. Coordinate inputs and evidence; execute once.
- [P12-T029 — Chromium Firefox WebKit workflow compatibility](../OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t029); primary owner `OG25`. Coordinate inputs and evidence; execute once.
- [P12-T031 — Traffic and transit remain data-specific future gates](../../04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t031); primary owner `OG17`. Coordinate inputs and evidence; execute once.
- [XC-T016 — Inside matrix endpoints with outside connecting path](../OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t016); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
