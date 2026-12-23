# Phase 9 — Verify and ship

**Goal:** check the main journeys once on the finished site, record honestly what was not tested, and deploy to `maps.labouffe.in`.

## 1. The few main checks

`validation.md` names them, by the testing rule in `EXECUTION.md`. A pass on the same code is reused. Finished phases are not checked again.

## 2. What is not tested

Listed in this folder's checklist and in `PROGRESS.md` as not tested, never as passed: the other browsers and suites, real iPhone Safari, real Android Chrome,
VoiceOver and TalkBack.

## 3. Acceptance evidence

- A script lists every acceptance manifest that pins a file changed since phase 1.
- **Only pinned bytes changed, journey unchanged:** rebind with `execution/maps-priority/release-admin/harness/rebind_ledger.py`.
- **Journey changed:** mark the receipt out of date. Its procedure is not rerun, so the ledger count drops by that many. Never rebind such a receipt: that would claim
  a test that did not happen. The user can ask for a rerun of any of them later.

## 4. Ship

- Use the `ship-to-staging` skill (delegated to another agent, per AGENTS.md) to publish images and deploy to the
  Oracle host. Then run `check-staging`. On failure, use `diagnose-staging`.
- After deploy, run `ux_baseline.mjs` against `https://maps.labouffe.in` (cold and warm, Chromium and WebKit). Record
  it beside the phase 1 baseline so the before/after is one comparison.
- Record the deploy and measurements in `PROGRESS.md`, the Oracle deployment record, and this folder.
- At the idle boundary, run `archive-and-cleanup` for the run evidence and disposable browser outputs.

## 5. Done means

- The main checks pass, and everything else is listed as not tested.
- The ledger count is recorded with the number marked out of date.
- One staging measurement is recorded against `budgets.json`; a miss is stated as a miss.
- The shipped product is named "labouffe Maps" with the teal accent, and accounts have saved places (user decisions of
  11 December 2026).
