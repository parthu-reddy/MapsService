# OG27 — Detailed validation

**Execution status:** public slice verified with 40/40 fresh root and 40/40 fresh subpath cells, plus six Go race methods and 48 HTTPS checks per run. Full scenario outcomes remain planned; no T031/T033 or participating scenario pass is claimed. See [actual runs, failures, reuse and limits](implementation.md).

## Public-slice validation command and boundary

`python3 scripts/independentmaps/probe.py` and `--base /maps-service/` execute
eight tests in each of five pinned browser projects. Selective runs and first
failures remain separate. Each run includes standalone strict type/build checks,
six native Go asset/public-hosting regression methods, exact HTTPS/hash/MIME/CORS/
conditional/denied-path checks, and an explicit HTTP empty-MVT observation.
The independent client loads the complete chain directly, without application
source or API imports. Rendered checks cover filters/style reconstruction,
z0–22/native overzoom/keyboard/resize, empty views, exactly 128 dense boundaries,
delayed/cancelled viewport work, resource outage/Retry and graphics fallback.

Viewport telemetry records frame samples/p95, requests/cancellations, execution
time and optional JS heap. Local execution ceilings bound automation; they do
not replace the adopted physical mid-tier mobile ≤33 ms p95 target. Density is
128 coincident authored boundaries, not a representative urban workload. Full
scenario preconditions below remain unchanged. Device evidence is missing under
[HumanResponsibility](HumanResponsibility/human-responsibility.md); private actors,
source and release integration remain deferred or open with their owners.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P06-W06 | HOST/TILE/STYLE/FILTER/MAPCTRL suites pass; authorised second-origin integration uses no app-internal assumptions | Public independent slice verified; full private/device/source/release acceptance remains pending |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P06-T031](#p06-t031) — WebGL unsupported or lost context has useful recovery state | compatibility | P06-W06 |
| [P06-T033](#p06-t033) — Viewport stress respects bounded resource and browser budgets | performance | P06-W06 |

## Reproducible procedures

<a id="p06-t031"></a>
### P06-T031 — WebGL unsupported or lost context has useful recovery state

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T031/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W06. **Coverage:** R30, R34, U11.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use unsupported WebGL and an induced context-loss fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Load/operate the map and trigger documented recovery.

**Observable pass assertions**

- User receives accessible fallback/text/error and retry guidance; context recovery does not silently lose authorised form/draft state.

**Planned evidence**

- `evidence/P06/scenarios/P06-T031/manifest.json`
- `evidence/P06/scenarios/P06-T031/webgl-fallback-report.json`

<a id="p06-t033"></a>
### P06-T033 — Viewport stress respects bounded resource and browser budgets

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T033/manifest.json). **Category:** performance. **Stable milestone:** P06. **Work:** P06-W06. **Coverage:** R22, R30, R34, U11, U44.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use adopted desktop and real mid-tier mobile profiles with dense layers and rapid pans.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Measure tile queue/cancellation, memory and frame distributions for recorded workload.

**Observable pass assertions**

- Declared budgets and correctness are reported; old requests are cancelled/bounded and no hidden feature removal manufactures a pass.

**Planned evidence**

- `evidence/P06/scenarios/P06-T033/manifest.json`
- `evidence/P06/scenarios/P06-T033/viewport-budget-report.json`

## Participating procedures owned elsewhere

- [P06-T005 — Dense tile preserves mandatory boundaries under declared limits](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [P06-T012 — Independent second-origin client loads complete asset chain](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t012); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [P06-T022 — Map controls preserve intended view across supported range](../../04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t022); primary owner `OG09`. Coordinate inputs and evidence; execute once.
- [P06-T030 — Stale viewport responses cannot overwrite latest view](../../04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030); primary owner `OG09`. Coordinate inputs and evidence; execute once.
- [P06-T032 — Archive outage and corrupt candidate do not mutate active bytes](../../04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t032); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [XC-T010 — Identity key rotation with independent public reads](../OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t010); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T014 — Old browser assets survive a new release](../OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t014); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## Original18 checkpoint — 30 October 2026

P06-T033 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.


## 30 October 2026 — public viewport measurement support

The existing dense stress case passes2currentChromium desktop/emulatedAndroid
cells with all128requiredIDs and unchanged30s/256request/32pendingbounds. Actual
10rendererheap samples percell and framepercentiles are retained at
`evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/viewport-observations.json` and
`evidence/P06/independent-runs/20261030T115303.185145Z/report.json`.
Desktopframep95~83.4ms andAndroidemulated~116.7ms do not meet33msreference in
this headlesssoftware workload. Native/GPUmemory and the separate adopted
network/CPUworkload remain unmeasured. P06-T033staysunchecked: twoactualactors/
protectedcomposition, adoptedfullperformance and otheroriginalgates remain.


## 2 November 2026 — P06-T033 short viewport procedure completed

P06-T033 is complete within its original measurement/correctness scope using the
existing actual native Go/PostGIS fixed-principal overlay actors and independent
MapLibre client. The latest identity-only Java boundary allows this fixture work;
actor selection is setup, not Java login evidence. Amendment16 moves physical
hardware variants outside active acceptance. Full P06-W06/OG27 completion and
its P06-W05 dependency remain open for their other original procedures.

All four root/subpath Chromium desktop/Android-emulated cells pass: eight rapid
UI pans, exact128mandatoryboundaryreferences, exact actorA/B rendered UUIDs,
sparse-road recovery, actual cancelled tile requests, queue drained to0, unchanged
30s/256request/32pending ceilings,10JSheap/DOM+renderer/GPU-processRSS samples,
and frame/memory distributions. Profiles record10Mbps/2Mbps/80ms/4xCPU from the
adopted contract. Desktop framep95=66.6/83.3ms misses33msreference; Android
emulation observes16.7ms. These are measured results, not target/capacity or
physical-GPU guarantees. No absolute memory SLO is invented.

The independent optional GeoJSON source promotes its full UUID property after
an observed numeric-ID truncation failure; public diagnostics exclude private
geometry. Four separate default-public-client regression cells pass, with zero
private requests/credentials on public map resources. Failed archive guard,
restricted browser startup and full-ID assertion attempts remain retained.
Two tiny archives were freshly built after an old tooling hash was refused;
no historical archive guard was weakened or country archive changed.

Coverage/preflight, commands, input/artifact hashes, all observations and exact
original review: `evidence/acceptance/viewport-budget/20261102T104614.849820Z/`.
Applicable pitfalls: CP-001/002/005/006/009/010/012/018/023/033/042. Reused all14
sharedCI gates only after checking all673recorded input hashes unchanged; fresh
E2E/standalone compilation and native/browser checks cover changed boundaries.
No whole-unit lessons file or production readiness claim follows.
