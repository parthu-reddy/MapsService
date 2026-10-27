# OG34 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Country expansion stays inactive future scope; no second-country feature/import/onboarding acceptance is complete. Do not activate it during this checklist review.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Country expansion stays inactive future scope; no second-country feature/import/onboarding acceptance is complete. Do not activate it during this checklist review.

## Work packages

- [ ] **P16-W01 — Add synthetic second-country codes, coverage and source strategy**
  - [ ] Acceptance: Alphanumeric/leading-zero postal formats and same code in two countries remain distinct.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P16-W02 — Test antimeridian/high-latitude, languages, units and cross-border policy**
  - [ ] Acceptance: Core APIs do not assume India bbox, six digits or one country per route.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P16-W03 — Rehearse isolated country import/build/release with quotas**
  - [ ] Acceptance: Country failure cannot corrupt India release; graph format/release compatibility validated.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P16-W04 — Produce real-country onboarding and planetary capacity plan**
  - [ ] Acceptance: Source rights and measurements precede real expansion; no “bbox-only” scalability claim.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P16-T001` — Country-qualified postal identity prevents collisions; execute all variants.
- [ ] `P16-T002` — Alphanumeric leading-zero and formatted postal codes; execute all variants.
- [ ] `P16-T003` — Country directory office and geometry availability remain separate; execute all variants.
- [ ] `P16-T004` — Unknown country and unsupported coverage are distinct; execute all variants.
- [ ] `P16-T005` — Antimeridian polygon and path normalisation; execute all variants.
- [ ] `P16-T006` — High latitude and Web Mercator polar limit; execute all variants.
- [ ] `P16-T007` — Multiple languages scripts and units retain canonical data; execute all variants.
- [ ] `P16-T008` — Cross-border route admission follows explicit policy; execute all variants.
- [ ] `P16-T009` — Country timezone departure semantics; execute all variants.
- [ ] `P16-T010` — New-country missing source rights blocks real activation; execute all variants.
- [ ] `P16-T011` — Country import failure isolates active India; execute all variants.
- [ ] `P16-T012` — Country release activation and rollback are scoped; execute all variants.
- [ ] `P16-T013` — Graph format and cross-country binding compatibility; execute all variants.
- [ ] `P16-T014` — Country quotas and capacity budgets prevent national noisy neighbour; execute all variants.
- [ ] `P16-T015` — Country-specific private ACL and export privacy; execute all variants.
- [ ] `P16-T016` — Administrative code rename and postal ambiguity; execute all variants.
- [ ] `P16-T017` — Regional source freshness and political display policy; execute all variants.
- [ ] `P16-T018` — Planetary capacity plan uses measured component growth; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
