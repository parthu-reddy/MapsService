# OG35 — Detailed validation

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P17-W01 | Exact selected product rights established; no guessed provider permissions | Not run |
| P17-W02 | CRS/resampling/no-data/zoom/bounds correct; storage/egress measured | Not run |
| P17-W03 | No missing attribution; source dates/resolution and unavailable coverage visible | Not run |
| P17-W04 | Explicit activation gate passes; arbitrary mounted file cannot enable production imagery | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P17-T001](#p17-t001) — Selected imagery product rights gate is explicit | data_quality | P17-W01 |
| [P17-T002](#p17-t002) — No arbitrary mounted file auto-activates imagery | security | P17-W01, P17-W04 |
| [P17-T003](#p17-t003) — Raster CRS axis order and alignment | data_quality | P17-W02 |
| [P17-T004](#p17-t004) — Raster resampling native resolution and overzoom | boundary | P17-W02 |
| [P17-T005](#p17-t005) — No-data masks coastline and missing coverage | negative | P17-W02, P17-W03 |
| [P17-T006](#p17-t006) — Tile seams colour channels alpha and format | compatibility | P17-W02 |
| [P17-T007](#p17-t007) — COG range serving validates offsets and caching | compatibility | P17-W02 |
| [P17-T008](#p17-t008) — Hybrid road and label overlays use compatible releases | data_quality | P17-W03 |
| [P17-T009](#p17-t009) — Attribution acquisition date and resolution remain visible | data_quality | P17-W01, P17-W03 |
| [P17-T010](#p17-t010) — Candidate imagery preview and publish ACL | security | P17-W03, P17-W04 |
| [P17-T011](#p17-t011) — Imagery switch retains map state and resource bounds | compatibility | P17-W03, P17-W04 |
| [P17-T012](#p17-t012) — Missing imagery service degrades independently | recovery | P17-W04 |
| [P17-T013](#p17-t013) — Corrupt raster candidate blocks activation | negative | P17-W02, P17-W04 |
| [P17-T014](#p17-t014) — Imagery data update pins old sessions and rollback | concurrency | P17-W04 |
| [P17-T015](#p17-t015) — Storage egress and request amplification measured | performance | P17-W02, P17-W04 |
| [P17-T016](#p17-t016) — Residency retention and derived-product permissions | data_quality | P17-W01, P17-W04 |
| [P17-T017](#p17-t017) — 3D terrain activation is independent of satellite | compatibility | P17-W03, P17-W04 |
| [P17-T018](#p17-t018) — Final imagery activation requires real visual and operator acceptance | data_quality | P17-W04 |

## Reproducible procedures

<a id="p17-t001"></a>
### P17-T001 — Selected imagery product rights gate is explicit

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W01. **Coverage:** R03, R27, U12.

**Preconditions**

- Exact product contract/licence, coverage, acquisition dates and intended runtime/cache/export uses are available or missing.

**Procedure**

1. Review each permitted use and attempt admission with incomplete terms.

**Observable pass assertions**

- Missing redistribution/cache/attribution/product rights prevents activation with visible gate.
- Provider name or public URL alone cannot count as permission.

**Planned evidence**

- `Planned: evidence/P17/P17-T001/manifest.json`
- `Planned: evidence/P17/P17-T001/imagery-rights-admission.json`

<a id="p17-t002"></a>
### P17-T002 — No arbitrary mounted file auto-activates imagery

**Status:** planned / not run. **Category:** security. **Stable milestone:** P17. **Work:** P17-W01, P17-W04. **Coverage:** R23, R27, R36, U12.

**Preconditions**

- Imagery directories contain accepted candidate and untrusted extra file.

**Procedure**

1. Mount/add/change files; inspect public catalogue and active sources.

**Observable pass assertions**

- Only explicitly admitted and published manifest objects serve imagery.
- Filesystem presence cannot bypass checksum/rights/schema/visibility gates.

**Planned evidence**

- `Planned: evidence/P17/P17-T002/manifest.json`
- `Planned: evidence/P17/P17-T002/imagery-file-admission-test.json`

<a id="p17-t003"></a>
### P17-T003 — Raster CRS axis order and alignment

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W02. **Coverage:** R04, R27, U04, U12.

**Preconditions**

- Raster with surveyed control points and declared CRS exists.

**Procedure**

1. Reproject/build serving artefact; compare control points against canonical road/area overlay.

**Observable pass assertions**

- Axis/order/projection and pixel georeferencing match independent points within adopted source tolerance.
- Display alignment failure blocks product rather than being masked by large resampling.

**Planned evidence**

- `Planned: evidence/P17/P17-T003/manifest.json`
- `Planned: evidence/P17/P17-T003/imagery-control-points.json`

<a id="p17-t004"></a>
### P17-T004 — Raster resampling native resolution and overzoom

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P17. **Work:** P17-W02. **Coverage:** R05, R27, U11, U12.

**Preconditions**

- Product native resolution/minmaxzoom and declared resampling method exist.

**Procedure**

1. Render below/at/above native zoom and measure representative pixel/edge behaviour.

**Observable pass assertions**

- Bounds/zooms follow admitted product and overzoom does not claim improved source accuracy.
- Chosen resampling/colour interpretation is documented and avoids corrupt categorical/no-data handling.

**Planned evidence**

- `Planned: evidence/P17/P17-T004/manifest.json`
- `Planned: evidence/P17/P17-T004/imagery-resolution-overzoom.json`

<a id="p17-t005"></a>
### P17-T005 — No-data masks coastline and missing coverage

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P17. **Work:** P17-W02, P17-W03. **Coverage:** R05, R27, U12.

**Preconditions**

- Raster contains no-data tiles, partial coverage and coastal edges.

**Procedure**

1. Pan across voids/bounds and compare streets fallback.

**Observable pass assertions**

- No-data is transparent/explicit under contract rather than black/zero-value false imagery.
- Missing area is labelled/unavailable and does not trigger infinite retries or unlicensed fallback source.

**Planned evidence**

- `Planned: evidence/P17/P17-T005/manifest.json`
- `Planned: evidence/P17/P17-T005/imagery-no-data-coverage.json`

<a id="p17-t006"></a>
### P17-T006 — Tile seams colour channels alpha and format

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P17. **Work:** P17-W02. **Coverage:** R04, R05, R27, U12.

**Preconditions**

- Adjacent tiles include alpha/colour profile and supported image formats.

**Procedure**

1. Decode/render seams at multiple DPRs and all supported browsers.

**Observable pass assertions**

- No flipped tile orientation, broken alpha, colour/channel corruption or visible seam beyond source tolerance.
- MIME/encoding matches actual bytes and unsupported formats are rejected before activation.

**Planned evidence**

- `Planned: evidence/P17/P17-T006/manifest.json`
- `Planned: evidence/P17/P17-T006/imagery-format-seams.json`

<a id="p17-t007"></a>
### P17-T007 — COG range serving validates offsets and caching

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P17. **Work:** P17-W02. **Coverage:** R22, R27, R33, U05, U12, U44.

**Preconditions**

- If COG path chosen, range-capable server and immutable checked object exist.

**Procedure**

1. Request valid/invalid/suffix ranges, conditional ETag and allowed-origin preflight through proxy.

**Observable pass assertions**

- 206/Content-Range/416/304 and byte offsets follow published contract.
- Transparent recompression or URL changes cannot invalidate ranges; unsupported COG path remains blocked.

**Planned evidence**

- `Planned: evidence/P17/P17-T007/manifest.json`
- `Planned: evidence/P17/P17-T007/cog-range-contract.json`

<a id="p17-t008"></a>
### P17-T008 — Hybrid road and label overlays use compatible releases

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W03. **Coverage:** R04, R05, R27, R32, U06, U10, U12, U48.

**Preconditions**

- Imagery and road/label overlays have declared compatible source dates/style schema.

**Procedure**

1. Activate hybrid; inspect roads/labels/POIs/custom boundaries on representative urban/rural scenes.

**Observable pass assertions**

- Readable overlay order/contrast/identity matches source schema and dates are visible where material.
- Satellite toggle does not drop current selection/private ACL or hide required attribution.

**Planned evidence**

- `Planned: evidence/P17/P17-T008/manifest.json`
- `Planned: evidence/P17/P17-T008/hybrid-visual-review.json`

<a id="p17-t009"></a>
### P17-T009 — Attribution acquisition date and resolution remain visible

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W01, P17-W03. **Coverage:** R03, R05, R27, U06, U12.

**Preconditions**

- Product attribution terms and spatially varying acquisition dates/resolutions exist.

**Procedure**

1. Inspect style picker/map/info/export surfaces and mixed-date mosaic.

**Observable pass assertions**

- Required attribution is present for actual visible product; date/resolution limitations are truthful.
- Uniform date/precision is not invented for a mosaic with varied source properties.

**Planned evidence**

- `Planned: evidence/P17/P17-T009/manifest.json`
- `Planned: evidence/P17/P17-T009/imagery-attribution-report.json`

<a id="p17-t010"></a>
### P17-T010 — Candidate imagery preview and publish ACL

**Status:** planned / not run. **Category:** security. **Stable milestone:** P17. **Work:** P17-W03, P17-W04. **Coverage:** R14, R27, R36, U12, U29, U30, U49.

**Preconditions**

- Preview-only candidate and separate editor/publisher permissions exist.

**Procedure**

1. Request preview tiles directly as public/editor; publish with forged role and then authorised publisher.

**Observable pass assertions**

- Private/unadmitted imagery remains inaccessible; only authorised admitted publication activates public source.
- Audit captures actor/product/checksum and no credentials/internal URLs leak in source JSON.

**Planned evidence**

- `Planned: evidence/P17/P17-T010/manifest.json`
- `Planned: evidence/P17/P17-T010/imagery-publication-authz.json`

<a id="p17-t011"></a>
### P17-T011 — Imagery switch retains map state and resource bounds

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P17. **Work:** P17-W03, P17-W04. **Coverage:** R05, R22, R27, R34, U11, U12, U34.

**Preconditions**

- Streets/terrain/satellite/hybrid styles and selected road/PIN/route are available.

**Procedure**

1. Repeatedly toggle styles on desktop/mobile while panning/resizing.

**Observable pass assertions**

- View and permitted selection survive supported switches without duplicate requests/layers.
- Texture/GPU/memory footprint remains within adopted device budget; unsupported device gets useful fallback.

**Planned evidence**

- `Planned: evidence/P17/P17-T011/manifest.json`
- `Planned: evidence/P17/P17-T011/imagery-style-switch.json`

<a id="p17-t012"></a>
### P17-T012 — Missing imagery service degrades independently

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P17. **Work:** P17-W04. **Coverage:** R23, R24, R27, U01, U12, U46.

**Preconditions**

- Imagery storage/network can fail while streets/routing remain healthy.

**Procedure**

1. Deny raster requests, restore them and select streets during outage.

**Observable pass assertions**

- UI reports imagery unavailable/retry with bounded backoff; streets/routing/editor data remain usable.
- No endless failed-tile loop or unrelated service shutdown occurs.

**Planned evidence**

- `Planned: evidence/P17/P17-T012/manifest.json`
- `Planned: evidence/P17/P17-T012/imagery-outage-recovery.json`

<a id="p17-t013"></a>
### P17-T013 — Corrupt raster candidate blocks activation

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P17. **Work:** P17-W02, P17-W04. **Coverage:** R03, R24, R27, U12.

**Preconditions**

- Candidate has bad checksum/truncated raster or invalid tile metadata.

**Procedure**

1. Run validation/warm preview and attempt activation.

**Observable pass assertions**

- Corruption/metadata inconsistency is detected and candidate cannot become active.
- Last valid imagery/streets set stays available; failed artefact evidence is retained.

**Planned evidence**

- `Planned: evidence/P17/P17-T013/manifest.json`
- `Planned: evidence/P17/P17-T013/imagery-corruption-gate.json`

<a id="p17-t014"></a>
### P17-T014 — Imagery data update pins old sessions and rollback

**Status:** planned / not run. **Category:** concurrency. **Stable milestone:** P17. **Work:** P17-W04. **Coverage:** R24, R27, R32, U12, U48.

**Preconditions**

- Products I1/I2 have immutable objects and allowed retention window.

**Procedure**

1. Activate I2 during I1 browser session; interrupt publication then rollback.

**Observable pass assertions**

- Each session/request resolves a complete compatible imagery/style context with correct ETag/source date.
- Rollback uses verified prior product without reverting user metadata or breaking streets/terrain/routing.

**Planned evidence**

- `Planned: evidence/P17/P17-T014/manifest.json`
- `Planned: evidence/P17/P17-T014/imagery-release-rollback.json`

<a id="p17-t015"></a>
### P17-T015 — Storage egress and request amplification measured

**Status:** planned / not run. **Category:** performance. **Stable milestone:** P17. **Work:** P17-W02, P17-W04. **Coverage:** R22, R27, U12, U44.

**Preconditions**

- Actual product extent/resolution, tile/COG access pattern and budget exist.

**Procedure**

1. Measure build scratch/storage and cold/warm viewport/range traffic under representative load.

**Observable pass assertions**

- Cost report includes source/derived copies, retained versions, replication, egress and request amplification.
- No satellite capacity/cost claim is made from one small preview or a prewired toggle.

**Planned evidence**

- `Planned: evidence/P17/P17-T015/manifest.json`
- `Planned: evidence/P17/P17-T015/imagery-capacity-cost.json`

<a id="p17-t016"></a>
### P17-T016 — Residency retention and derived-product permissions

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W01, P17-W04. **Coverage:** R03, R24, R27, U12.

**Preconditions**

- Selected product/operator residency, cache-retention and derived-product terms have named reviewer.

**Procedure**

1. Compare deployment/backup/cache/export design to exact admitted restrictions.

**Observable pass assertions**

- Required locations/retention/export limitations are enforceable and documented before activation.
- Engineering does not infer legal/product permission from successful technical serving.

**Planned evidence**

- `Planned: evidence/P17/P17-T016/manifest.json`
- `Planned: evidence/P17/P17-T016/imagery-residency-retention-review.json`

<a id="p17-t017"></a>
### P17-T017 — 3D terrain activation is independent of satellite

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P17. **Work:** P17-W03, P17-W04. **Coverage:** R05, R27, U12, U13.

**Preconditions**

- DEM 3D capability may be unavailable independently of licensed imagery.

**Procedure**

1. Activate satellite without DEM and terrain with independently admitted DEM; inspect height/no-data and overlay interaction.

**Observable pass assertions**

- Satellite does not imply validated elevation/3D terrain and terrain does not imply imagery rights.
- 3D stays unavailable until encoding/vertical datum/void/device/visual tests pass; distinct capability state is truthful.

**Planned evidence**

- `Planned: evidence/P17/P17-T017/manifest.json`
- `Planned: evidence/P17/P17-T017/imagery-terrain-capability-matrix.json`

<a id="p17-t018"></a>
### P17-T018 — Final imagery activation requires real visual and operator acceptance

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P17. **Work:** P17-W04. **Coverage:** R05, R22, R27, U12.

**Preconditions**

- Real product/source rights, representative visual samples, performance/cost evidence and operator decision exist.

**Procedure**

1. Review metro/rural/coast/mountain/partial-coverage scenes and all activation gates.

**Observable pass assertions**

- Actual imagery product passes defined alignment/readability/rights/resource/recovery criteria before being advertised available.
- Missing real data/rights/budget remains future blocked activation; synthetic sample and toggle never count as delivered imagery.

**Planned evidence**

- `Planned: evidence/P17/P17-T018/manifest.json`
- `Planned: evidence/P17/P17-T018/imagery-activation-dossier.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
