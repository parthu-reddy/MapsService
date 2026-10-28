# OG16 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Terrain/hillshade implementation is not started: admitted real DEM and P04-W06/P06-W06 prerequisites remain unsatisfied. A colour theme or unavailable imagery state does not complete terrain.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress for scoped acceptance review. Only unavailable-satellite capability acceptance has started. DEM-derived terrain/hillshade implementation and P12-W02 acceptance remain unstarted/source-gated.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Terrain/hillshade implementation is not started: admitted real DEM and P04-W06/P06-W06 prerequisites remain unsatisfied. A colour theme or unavailable imagery state does not complete terrain.

## Work packages

- [ ] **P12-W02 — Add admitted terrain/hillshade assets and honest imagery capability state**
  - [ ] Acceptance: Terrain shows real DEM-derived content; satellite unavailable state has no broken network loop.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P12-T006` — Terrain hillshade requires admitted DEM; execute all variants.
- [ ] `P12-T007` — DEM encoding seams voids and zoom behaviour; execute all variants.
- [x] `P12-T008` — Satellite unavailable state is stable and informative; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
