# OG35 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Satellite/hybrid stays inactive future scope; imagery product rights, raster serving, styles and visual/performance/cost/residency/rollback acceptance are not implemented or admitted.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Satellite/hybrid stays inactive future scope; imagery product rights, raster serving, styles and visual/performance/cost/residency/rollback acceptance are not implemented or admitted.

## Work packages

- [ ] **P17-W01 — Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms**
  - [ ] Acceptance: Exact selected product rights established; no guessed provider permissions.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P17-W02 — Generate/validate raster archive or approved COG-serving path**
  - [ ] Acceptance: CRS/resampling/no-data/zoom/bounds correct; storage/egress measured.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P17-W03 — Integrate satellite/hybrid styles and compatible road/label overlays**
  - [ ] Acceptance: No missing attribution; source dates/resolution and unavailable coverage visible.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P17-W04 — Run visual/performance/cost/residency and rollback acceptance**
  - [ ] Acceptance: Explicit activation gate passes; arbitrary mounted file cannot enable production imagery.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P17-T001` — Selected imagery product rights gate is explicit; execute all variants.
- [ ] `P17-T002` — No arbitrary mounted file auto-activates imagery; execute all variants.
- [ ] `P17-T003` — Raster CRS axis order and alignment; execute all variants.
- [ ] `P17-T004` — Raster resampling native resolution and overzoom; execute all variants.
- [ ] `P17-T005` — No-data masks coastline and missing coverage; execute all variants.
- [ ] `P17-T006` — Tile seams colour channels alpha and format; execute all variants.
- [ ] `P17-T007` — COG range serving validates offsets and caching; execute all variants.
- [ ] `P17-T008` — Hybrid road and label overlays use compatible releases; execute all variants.
- [ ] `P17-T009` — Attribution acquisition date and resolution remain visible; execute all variants.
- [ ] `P17-T010` — Candidate imagery preview and publish ACL; execute all variants.
- [ ] `P17-T011` — Imagery switch retains map state and resource bounds; execute all variants.
- [ ] `P17-T012` — Missing imagery service degrades independently; execute all variants.
- [ ] `P17-T013` — Corrupt raster candidate blocks activation; execute all variants.
- [ ] `P17-T014` — Imagery data update pins old sessions and rollback; execute all variants.
- [ ] `P17-T015` — Storage egress and request amplification measured; execute all variants.
- [ ] `P17-T016` — Residency retention and derived-product permissions; execute all variants.
- [ ] `P17-T017` — 3D terrain activation is independent of satellite; execute all variants.
- [ ] `P17-T018` — Final imagery activation requires real visual and operator acceptance; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
