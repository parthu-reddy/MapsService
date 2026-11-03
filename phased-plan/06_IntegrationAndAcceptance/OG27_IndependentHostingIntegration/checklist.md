# OG27 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Protected overlays and actual authenticated second-origin product integration, admitted-source/operator hosting and physical-device/full original acceptance remain open. Independent public consumer/asset/graphics engineering is verified.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** public maps implementation slice verified; full package/scenario acceptance remains open.

- [x] Read the current folder, contracts, tracker, maps-first policy, W01–W04 evidence and OG01's actual lessons. OG08/OG09 are unfinished and have no whole-unit lessons.
- [x] Isolate public engineering fixtures under the maps-first P06-W04 override. Original private/device/source/full-acceptance gates remain open.

## Public implementation slice

- [x] Add a standalone client with only pinned renderer/local CSS imports and public HTTPS URLs, with no application APIs or sessions.
- [x] Add reusable root/subpath browser automation, bounded native fixtures, exact standard/dense feature oracles, WebGL recovery and viewport telemetry.
- [x] Verify fresh complete public inventories: 40/40 root and 40/40 subpath, six Go regression methods and 48 HTTPS observations per run, with exact dense membership/credential omission and three reviewed final images. See [actual evidence](implementation.md).
- [x] Execute final evidence/plan/contract/repository integrity checks; consult the linked final report for the actual outcome. Product inventories were not repeated.

## Work packages

- [ ] **P06-W06 — Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback**
  Remaining for P06-W06: Protected overlays, physical devices and admitted-source/operator acceptance.
  - [ ] Acceptance: HOST/TILE/STYLE/FILTER/MAPCTRL suites pass; authorised second-origin integration uses no app-internal assumptions.
  - [x] Retain actual commands, versions, hashes, failures and results for the recorded P06-W06 engineering scope; full package acceptance remains unchecked. [Recorded proof](../../../evidence/P06/P06-W06/manifest.json).

## Primary scenario execution

- [x] `P06-T031` — WebGL unsupported or lost context has useful recovery state; execute all variants.
- [x] `P06-T033` — Viewport stress respects bounded resource and browser budgets; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P06/P06-W06/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P06/P06-W06/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Original18 checkpoint — 30 October 2026

- [x] Review original criteria and existing coverage for P06-T033; retain scoped source/testing fixes and evidence in `evidence/acceptance/next18/20261030T040914.109098Z`.
- [ ] Complete each original procedure and current required gates; no original checkbox is promoted by this checkpoint.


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
