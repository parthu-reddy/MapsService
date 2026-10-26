# OG25 — Implementation checklist

**State:** in progress; verified English maps engineering evidence is retained in implementation.md. Full package/scenario acceptance remains open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.

## Work packages

- [ ] **P12-W05 — Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility**
  - [ ] Acceptance: Textual/non-colour feedback; permission-denied location, high-DPR, resize/orientation and context-loss recovery tested.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P12-T024` — Keyboard user completes map and editing workflows; execute all variants.
- [ ] `P12-T025` — Real mobile touch high-DPR resize and orientation; execute all variants.
- [ ] `P12-T026` — Current location consent denied timeout and stale location; execute all variants.
- [ ] `P12-T027` — Map controls and coordinate pick stay consistent; execute all variants.
- [ ] `P12-T028` — WebGL context loss and unsupported GPU recovery; execute all variants.
- [ ] `P12-T029` — Chromium Firefox WebKit workflow compatibility; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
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
- [ ] Whole-unit/full-original/source/India/device/operator/production acceptance remains separate.
