# OG02 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress. W01 verified with 18 source-tool tests; real-source admission remains open.

**New resource receipt:** separate directory CSV and boundary metadata PDF now
received/preserved. Directory receipt is fulfilled; six inspector tests and the
full-file inventory/independent reconciliation passed. W02 remains open for exact
source/version/terms and applicable quality acceptance; remaining follow-up is
parked by user. See [the findings](HumanResponsibility/directory-metadata-review-2026-10-19.md).

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve remaining full-acceptance prerequisites/gates: Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.

## Work packages

- [x] **P01-W01 — Create source/resource/licence manifest schema and immutable storage convention**
  - [x] Acceptance: Original and transformed objects cannot be confused; required fields validated.
  - [x] Retain actual invocation, versions, observed results and evidence.
- [ ] **P01-W02 — Acquire official postal directory/boundary resource and exact metadata/terms**
  Remaining for P01-W02: Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.
  - [ ] Acceptance: Original bytes/hash obtained, or acquisition remains explicitly blocked; no fabricated pass.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P01-W03 — Acquire approved coverage/political and administrative data**
  Remaining for P01-W03: Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.
  - [ ] Acceptance: Product/version/terms and country coverage documented.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P01-W04 — Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake**
  Remaining for P01-W04: Auxiliary/DEM and source-rights/admission review remain open.
  - [ ] Acceptance: Each source has a clear development/production role; free-form editor records need no construction-specific source.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P01-W05 — Produce feasibility dossier: counts, sample geography, costs and source blockers**
  Remaining for P01-W05: Exact-source terms applicability, effective date/datum, directory/postal quality and reviewer admission remain open. Country/political review stays deferred; auxiliary/DEM admission is missing. Supplied publisher/origin information and original uploads are already received.
  - [ ] Acceptance: Each production dataset passes all four admission gates or is a named launch blocker.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P01-T001` — Complete source manifest preserves original identity; execute all variants.
- [x] `P01-T002` — Missing required provenance blocks admission; execute all variants.
- [x] `P01-T003` — Official access obstacle is recorded honestly; execute all variants.
- [x] `P01-T004` — Mirror does not inherit official authority; execute all variants.
- [x] `P01-T005` — Publicly downloadable source without derivative rights fails permission gate; execute all variants.
- [x] `P01-T006` — Terms change requires a new reviewed source version; execute all variants.
- [x] `P01-T007` — Same latest URL with new bytes creates a new object; execute all variants.
- [x] `P01-T008` — Interrupted download cannot become a complete source; execute all variants.
- [x] `P01-T009` — Concurrent duplicate acquisitions preserve one verified identity; execute all variants.
- [x] `P01-T010` — Tokens and access URLs stay out of committed manifests; execute all variants.
- [x] `P01-T011` — Directory offices are not equated with PIN polygons; execute all variants.
- [x] `P01-T012` — Mixed CRS and reversed coordinates remain feasibility findings; execute all variants.
- [x] `P01-T013` — Coverage product and political display roles are independent; execute all variants.
- [x] `P01-T014` — OSM extract requires complete dependencies; execute all variants.
- [x] `P01-T015` — DEM feasibility distinguishes colour theme from terrain; execute all variants.
- [x] `P01-T016` — Optional metadata source never restricts editor fields to construction; execute all variants.
- [x] `P01-T017` — Feasibility dossier reconciles source age and representative geography; execute all variants.
- [x] `P01-T018` — Source admission requires four independent gates; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P01/P01-W01/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P01/P01-W01/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

Actual evidence and limitations: [implementation.md](implementation.md). The 18 tool tests are not a claim that all source-dependent scenario acceptance or production data gates passed.

## Latest partial evidence, without closing work packages

- Postal candidates: 11 uploaded files preserved, all copy hashes verified;
  two GeoJSON inventories, selected actual PostGIS checks and uploaded archive
  interoperability complete. Exact official provenance/terms/dates, directory
  and full quality remain open; P01-W02 is not accepted.
- Political/coverage acquisition: deferred by direct user instruction on
  2026-10-19. No current human submission requested; P01-W03 and its production
  gate are not accepted or silently cancelled.
- Actual OSM: new tiny reference-complete returned set and bounded native engine
  experiments recorded. DEM/auxiliary/full-source rights/quality remain open;
  P01-W04 is not accepted. The dossier is updated as partial P01-W05 evidence.
- Five Go source-inspector tests passed; these are engineering tests, not
  first-party service tests or all P01 scenario variants.

See [detailed review and evidence](HumanResponsibility/source-review-2026-10-19.md).

## Additional actual OSM receipt

Seven raw OSM extracts supplied; dated publisher checksums, copy SHA-256 and all
headers verified. Boundary tags confirmed in a bounded smallest-region scan.
P01-W04 remains partial; no national build/admission or complete scenario closure.
See [latest review](HumanResponsibility/osm-extract-review-2026-10-19.md).

## Latest human instruction

- [x] Inspect available local file/download metadata; preserve screenshot and hashes.
- [x] Record the human's deferral of remaining official source-information/terms/date follow-up.
- [ ] Admit the exact official source/version/rights/full quality; still open, not waived.

Six Downloads counterparts match supplied bytes and retain WhereFroms. Directory purpose is explained; no new acquisition is requested now. See [the review](HumanResponsibility/download-properties-review-2026-10-19.md).

## Publisher receipt correction — 26 October 2026

- [x] Supplied Department of Posts metadata PDF, directory data.gov.in resource identity and human Kaggle origin rechecked; exact distributor version-1 bytes match the preserved upload.
- [x] Human receipt records corrected so supplied publisher/origin information is not requested again; source selection/original uploads preserved.
- [ ] Remaining applicability/date/datum/quality and reviewer admission stay open separately; broader coverage/political review remains deferred.


## 3 November2026 — approved original political/operator reviews completed

Direct user reply **Approve internal references and blocked-launch review** is
retained with exact proposal/review/product hashes in OG02/OG31 resources and
`evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/operator-decision.json`. Original **P01-T013 and P15-T022 passed**;
canonical receipts retain every original precondition/step/assertion. Delta+2:
404/507scoped,65/168delivery,39Maps remaining. The nine-target batch stays
unfinished at7passed/2missing-input originals.

P01-T013 uses approved actual official internal political references and the
separate smaller approved local search footprint. Display, service admission,
completeness and national network reachability remain independent. P15-T022 uses
its explicitly allowed blocked-launch branch: eight actual products/terms/dates/
geography/publication obligations are reviewed and every unresolved source/rights/
quality/operator requirement visibly blocks production. General gates, parent work
packages/dependencies and whole units remain unfinished; no political map runtime
integration, redistribution or commercial permission is inferred.


## 3 November2026 — actual full-source geometric review

- [x] Full19312featurevalidity and56901intersectingpair review;5tinyoverlaps independently confirmed without repair. See `evidence/acceptance/independent-nine/20261103T034933.394320Z/source-quality-review.json`.
- [x] Corrected reverse-topology expectation;14postalmethods/10actualproductdirections pass; retained first failure and owned cleanup.
- [ ] Whole-source canonical quality/quarantine treatment, actual official applicability/date/terms and admitted postal/adjacency release remain; no missing-user-confirmation claim.


## User-supplied mirror references — 3 November2026

- [x] Bharatlas/Kaggle metadata inspected; original distributor byte receipt reused; no dataset redownload.
- [x]19,312count/GODLmirror assertion and different declared GeoJSON size recorded separately from KaggleCC0and exactversion1bytes.
- [ ] Exact upstream government-version/byte/terms applicability and original source admission remain unverified.

Evidence:`evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`. User report of maintenance is retained as reported, not independently checked. No repeated input request is due. Publisher-provenance inspection is optional and pending the scoped response.


- [x] User-authorised publisher-provenance follow-up completed inside10min; research stopped, pending-question wording above superseded.
- [ ] Original official-source admission/release acceptance remains unresolved for the exact reasons in `evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`. No repeat upload/download or unchanged research is due.


## Current accepted postal baseline — 3 November2026

- [x] Supplieddocument andramSeraphDatagovreference reviewed; exactcopy/hash retained.
- [x] Postal source-validity follow-up closed under the explicituserdecision in `phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json`. This supersedes historical missing-input wording; do not repeat it in user updates or re-request/research it.
- [ ] Remaining actual postal product/release/acceptance assertions continue using the accepted existing source. Source-original/topology/active-release behavior unchanged.
