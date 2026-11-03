# OG11 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** P07-W05 actual India pair/coverage review needs admitted source releases; complete W04 acceptance still needs its original P06-W04 dependency, source/device and all scenario variants. Public same-pin postal exploration is verified within selected data coverage.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress. P07-W01/W02/W03/W04 have local synthetic API/graph/cache-page/rendered acceptance; OG11/full scenarios/source admission remain open. See [implementation and evidence](implementation.md).

- [x] Read the current folder, contracts, tracker, P04-W02 evidence and actual OG01 lessons; unfinished OG06 has no whole-unit lessons.
- [x] Verify the local P04-W02 prerequisite and owned fixtures; actual-source/rights gates remain open and source follow-up stays deferred.

## Work packages

- [x] **P07-W01 — Implement code/directory/geometry states and country-qualified APIs**
  - [x] Local API acceptance: Unknown, geometry unavailable, incomplete and complete-empty states differ; no full-source/UI/scenario acceptance.
  - [x] Retain actual invocation, versions, failures and evidence: 9 native cases, 36 HTTPS observations, current affected regressions and exact browser-build reuse.
- [x] **P07-W02 — Build exact relationship graph, corner relations and separate quality diagnostics**
  - [x] Local acceptance: 28 frozen pair fixtures / 56 directions pass; exact graph has no duplicate/self relation and independent lengths/symmetry pass. Actual-source/full scenarios remain open.
  - [x] Retain actual invocation, hashes, failures and passing evidence: [canonical graph proof](../../../evidence/P07/P07-W02/manifest.json); eight native inventories, actual CLI and affected native/CI regressions.
- [x] **P07-W03 — Implement versioned cache/fallback, query bounds and response schemas**
  - [x] Local acceptance: Actual Valkey stop/restart preserves database answers; signed cursors and current release/graph mismatch rejection pass. Full original source/UI/scenarios remain open.
  - [x] Retain actual invocation, hashes, failures and passing evidence: [canonical W03 proof](../../../evidence/P07/P07-W03/manifest.json); seven native inventories / 76 HTTPS schema observations, current affected regressions and four exact browser-build comparisons.
- [ ] **P07-W04 — Build select/search/highlight/sidebar neighbour explorer**
  Remaining for P07-W04: Complete actual-source/postal coverage/admission and device/full acceptance.
  - [ ] Full work-package acceptance awaits the original P06-W04 dependency and all original gates; the public maps implementation below is verified.
  - [x] Local acceptance: edges/corners are distinct; keyboard/list actions and exact API lengths agree with rendered highlights on owned fixtures.
  - [x] Retain actual invocation, versions, failures and evidence: [canonical W04 proof](../../../evidence/P07/P07-W04/manifest.json), 80 fresh explorer cells, 120 map and 70 foundation regressions, current CI and scoped native evidence. Actual-source/full original scenarios remain open.
- [ ] **P07-W05 — Review actual India sample pairs and establish production acceptance set**
  Remaining for P07-W05: Actual India pair review unexecuted; P04-W06/G-POSTAL-SOURCE unsatisfied; no fixture substitution.
  - [ ] Acceptance: No hard-coded Bengaluru list without source evidence; coverage gaps displayed honestly.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P07-T001` — Known PIN lookup exposes directory and geometry release; execute all variants.
- [x] `P07-T002` — Malformed India code is distinct from unknown valid code; execute all variants.
- [x] `P07-T003` — Known code without geometry is not complete-empty island; execute all variants.
- [x] `P07-T004` — Incomplete dataset cannot imply no neighbours; execute all variants.
- [x] `P07-T005` — Full shared edge is one symmetric positive-length relation; execute all variants.
- [x] `P07-T006` — Corner contact is absent from default edge response; execute all variants.
- [x] `P07-T007` — Microscopic positive gap never becomes exact edge; execute all variants.
- [x] `P07-T008` — Three-metre diagnostic threshold has explicit metre boundaries; execute all variants.
- [x] `P07-T009` — Overlap with shared boundary segment is still a defect; execute all variants.
- [x] `P07-T010` — Containment and identical geometry are not neighbours; execute all variants.
- [x] `P07-T011` — Hole-filling polygon shares the true inner boundary; execute all variants.
- [x] `P07-T012` — Multipart contact is deduplicated at entity level; execute all variants.
- [x] `P07-T013` — Any positive common line survives display rounding; execute all variants.
- [x] `P07-T014` — Complex shared line length follows independent oracle; execute all variants.
- [x] `P07-T015` — Invalid source geometry cannot enter published graph; execute all variants.
- [x] `P07-T016` — Recomputation is deterministic and duplicate-free; execute all variants.
- [x] `P07-T017` — Warm cold and cache-down answers are semantically equal; execute all variants.
- [x] `P07-T018` — Postal and adjacency release mismatch cannot be cached as current; execute all variants.
- [x] `P07-T019` — Concurrent release switch pins each response to one pair; execute all variants.
- [x] `P07-T020` — Default neighbour summary excludes bulk geometry; execute all variants.
- [x] `P07-T021` — Explicit include_geometry returns real inline GeoJSON; execute all variants.
- [x] `P07-T022` — Inline geometry page counts and cursor preserve exact set; execute all variants.
- [x] `P07-T023` — Too-complex explicit geometry never silently degrades; execute all variants.
- [x] `P07-T024` — Cursor tampering or another release cannot read inconsistent page; execute all variants.
- [x] `P07-T025` — Canonical geometry cache preserves holes and precision; execute all variants.
- [x] `P07-T026` — Postal point lookup exposes shared-boundary ambiguity; execute all variants.
- [x] `P07-T027` — Explorer list IDs and lengths match highlighted polygons; execute all variants.
- [x] `P07-T028` — Rapid PIN selection ignores older responses; execute all variants.
- [x] `P07-T029` — Postal explorer supports keyboard and clear missing states; execute all variants.
- [x] `P07-T030` — five-stratum sample/release acceptance passed; `evidence/P07/scenarios/P07-T030/manifest.json`.
- [x] `P07-T031` — Postal database failure is unavailable rather than no neighbours; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P07/P07-W01/manifest.json). [Recorded proof](../../../evidence/P07/P07-W02/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P07/P07-W01/manifest.json). [Recorded proof](../../../evidence/P07/P07-W02/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- Historical scope limit: Whole-unit/full-original/source/India/device/operator/production acceptance remains separate. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

## Verified functional regional continuation — 26 October 2026

Nine-item local application batch verified in scope; the existing original
acceptance checkboxes and dependencies remain unchanged. Reuse/selection, exact
commands, source/artifact hashes and first failures are in OG07 implementation.md
and `evidence/P13/regional-functional/20261026T081129.396771Z/report.json`.
Source/private/India/device/operator/production and whole-unit acceptance remain open.


### Selected office-directory continuation — 29 October 2026

- [x] Optional local lookup reuses the selected exact-source CSV parser, preserving distinct office rows, unknown status and missing/invalid coordinates; source/PIN/geometry-state HTTP and current four affected browser cells pass. `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`.
- [ ] National canonical polygon/administrative/adjacency quality, G-POSTAL-SOURCE and complete original P07-T030 acceptance remain open. Directory records do not satisfy these gates.

- [x] Approved selected original PIN range index and optional local lookup verified/active: all19,312prior hashes,9runtime source canaries,8rendered cells and live source/office/release checks pass. `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`.
- [ ] Actual national topological quality/adjacency/stable administrative data, source admission and complete P07-T030/whole-unit acceptance remain unfinished.


## 3 November2026 — mathematical regional references provided

- [x] Agent-derived five regional source-pair references plus disjoint control, original feature identity and independent exact-decimal/WGS84 checks: `evidence/acceptance/source-reference-math/20261103T005959.348378Z/postal-first/report.json`.
- [x] Mathematical review resource now exists; no user-supplied neighbour/length examples required.
- [ ] P07-T030 actual official/canonical source admission and applicable product postal/adjacency release comparisons completed. Source-relative math does not certify upstream rights or surveyed accuracy.


## Actual source references compared with product SQL — 3 November 2026

Six existing mathematical source pairs now match the actual unchanged
`spatial.postal_relation_v1` in both directions:12observations, maximum shared
length difference7.87e-9metres. The comparison used10retained source features,
read-only queries and one owned network-isolated PostGIS under256MiB/one CPU;
cleanup removed the fixture. No source was relabelled synthetic, admitted,
repaired or seeded into an accepted release. P07-T030 remains open for official
canonical admission and the applicable admitted postal/adjacency release pair.
Prior source origin/version/metadata confirmation and mathematical references are
provided; no duplicate upload or user-authored answers are requested.

Coverage/reuse, commands, exact hashes and failures: `evidence/acceptance/pending-maps/20261103T014753.566120Z/preflight.json`,
`postal-product-first`, `postal-product-retry`, `postal-product-final/report.json`
and `reference-review.json`. First bootstrap SQL connection terminated; next
setup exited137. Exact host cause remains unknown. Waiting for the final TCP
listener rather than the temporary bootstrap Unix socket passed. No product
criteria or source gate changed. ApplicableCP-001/002/006/018/020/033/037.


## 3 November2026 — current independent procedure checkpoint

- [x] Original criteria/dependencies and prior receipts reviewed for P07-T030; complete provided/agent/user-only/unavailable distinctions retained at `evidence/acceptance/independent-nine/20261103T025055.538024Z/reviews/`.
- [ ] Complete the unchanged original acceptance for P07-T030; current prerequisites/deferrals remain in `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`. No pass or whole-unit completion inferred.


## 3 November2026 — actual full-source geometric review

- [x] Full19312featurevalidity and56901intersectingpair review;5tinyoverlaps independently confirmed without repair. See `evidence/acceptance/independent-nine/20261103T034933.394320Z/source-quality-review.json`.
- [x] Corrected reverse-topology expectation;14postalmethods/10actualproductdirections pass; retained first failure and owned cleanup.
- [ ] Whole-source canonical quality/quarantine treatment, actual official applicability/date/terms and admitted postal/adjacency release remain; no missing-user-confirmation claim.


## Current agent source work — 3 November 2026

- [x] Completed and verified retained-source engineering described in `evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json`; failures and hashes retained.
- [x] Reused prior source provision and exact-current checks; no duplicate download/upload or example request.
- [ ] Original P07-T030 admitted postal/release acceptance remains unfinished.
- [ ] Whole-unit completion; no completion-only lessons created.

Official research is paused; Java identity/gateway belongs to its owner. P13 timing diagnosis stays deferred. No immediate user input is required for the completed engineering work.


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


## Current P07-T030 acceptance — 3 November2026

- [x] Original sample procedure completed; exact receipt:`evidence/P07/scenarios/P07-T030/manifest.json`. Supersedes older P07-T030 incomplete rows above.
- [x] Ten targets/59features/74pairoracles;20neighborhood APIresults,10geometryreads and directory-only/incomplete/mismatch guards pass.
- [x] Actual operatorbuilder,source-role/decision binding and immutable release pair pass; prior failures retained.
- [x] Original synthetic groups reused by exact executedsource; corrected newsubtest separately passes; affectedrace/vet pass.
- [ ] Whole OG11/P07-W05 production rollout and original cross-phase dependencies; no global completion claim.
