# OG25 — Implementation checklist

**Active scope clarification — 27 October 2026:** physical Android/iPhone/GPU/native assistive observations below are historical pending work moved to the separate final checklist by amendment16. Active browser/mobile and keyboard/focus procedures use the stated pinned profiles; product/Java/source/operator gates remain. Current reviewed scenario receipts are in validation.md; this note does not close any work package.


**Current remaining work — reconciled 26 October 2026:** Actual Android/iPhone/Safari/GPS, touch and assistive-technology observations and the deferred private/area product journeys remain open. Desktop and emulated public-map/location checks do not complete physical-device acceptance.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; verified English maps engineering evidence is retained in implementation.md. Full package/scenario acceptance remains open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve remaining full-acceptance prerequisites/gates: Actual Android/iPhone/Safari/GPS, touch and assistive-technology observations and the deferred private/area product journeys remain open. Desktop and emulated public-map/location checks do not complete physical-device acceptance.

## Work packages

- [ ] **P12-W05 — Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility**
  Remaining for P12-W05: Physical Android/iPhone, assistive technology and affected deferred product journeys.
  - [ ] Acceptance: Textual/non-colour feedback; permission-denied location, high-DPR, resize/orientation and context-loss recovery tested.
  - [x] Retain actual commands, versions, hashes, failures and results for the recorded P12-W05 engineering scope; full package acceptance remains unchecked. [Recorded proof](../../../evidence/P12/P12-W05/manifest.json).

## Primary scenario execution

- [x] `P12-T024` — Keyboard user completes map and editing workflows; execute all variants.
- [ ] `P12-T025` — Real mobile touch high-DPR resize and orientation; execute all variants.
- [x] `P12-T026` — Current location consent denied timeout and stale location; execute all variants.
- [x] `P12-T027` — Map controls and coordinate pick stay consistent; execute all variants.
- [x] `P12-T028` — WebGL context loss and unsupported GPU recovery; execute all variants.
- [ ] `P12-T029` — Chromium Firefox WebKit workflow compatibility; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P12/P12-W05/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P12/P12-W05/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

## Maps engineering verification

- [x] Preserve exact pre-edit client/runner/source/execution bytes and prerequisite boundaries.
- [x] Implement focus/keyboard, bounded location fixes, container resize and graphics recovery.
- [x] Pure location boundary and TypeScript checks; selective Chromium 11/11 before the pending-route barrier extension.
- [x] Complete current root/subpath five-project compatibility after removing the duplicate resize observer: 110 pass, zero skips/flaky.
- [x] Complete affected workflow/native/browser regressions: 920 total current browser checks and all 16 required gates.
- [x] Refresh four-raster visual proof after the resize lifecycle correction; prior reviewed rasters remain retained.
- [x] Record canonical proof and 87 exact predecessor versions; final plan/contract/execution/source integrity is checked by scripts/compatibility/finalize.py.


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

- [x] Distinguish browser phone/tablet emulation from physical Safari/GPS/VoiceOver; provide a Safari web testing guide and temporary HTTPS preview workflow.
- [ ] Physical-device/assistive-technology results remain missing until observed and validated; deferred private/area workflows remain outside the public regional preview.

- [x] Current temporary HTTPS public map passes Chromium/Firefox and Android/iPhone/tablet emulated journeys, with strict asset/pin checks and retained failures.
- [x] Reproduce and fix the measured iPhone banner overflow without hiding overflow or relaxing the width assertion.


## Scoped location correction — 26 October 2026

- [x] Verify inside-marker geometry/focus, four outside-coverage edges and privacy in five local browser profiles; retain one actual HTTPS iPhone-emulation check, strict build/model and full local Firefox regional regression.
- [x] Preserve earlier failures, historical proof and every original full-acceptance checkbox; see `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.
