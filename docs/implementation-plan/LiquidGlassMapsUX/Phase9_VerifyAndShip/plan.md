# Phase 9 — Verify and ship

**Goal:** prove the whole experience on every supported browser shape, bring acceptance evidence up to date for the
changed UI, and deploy to `maps.labouffe.in`.

## 1. Full gate run

`python3 scripts/testing/liquid_glass_ux.py all` runs every phase's checks against the final tree. Beside it run the
existing gates: contracts, all Go packages touched in phases 3, 5, 6 and 7, `node --test tests/map`, the E2E
typecheck, `shared_signin_ui.py phase3`, `labouffe_ui.py check` and `repository_guard.py`.

Before launching, record the AUTOMATION.md preflight in this folder's checklist: the affected selection, the unique
risks, the required gates, exact-current reuse and the expected runtime.

## 2. Browser matrix

`scripts/testing/run.py --matrix` covers the five projects (`chromium-desktop`, `firefox-desktop`, `webkit-desktop`,
`chromium-android-emulated`, `webkit-ios-emulated`) for the map, foundation, independent, assets and editor suites,
plus the controlled and live `maps_session.py` journeys. Firefox matters here: `backdrop-filter` support and
performance differ, and the opaque fallback must look intentional.

The following physical-device gaps stay explicitly tracked (AGENTS.md), and are not claimed: real iPhone Safari
(gestures, safe areas, haptics are a no-op on iOS), real Android Chrome (`vibrate`, the Back key with history),
VoiceOver and TalkBack.

## 3. Acceptance evidence

- Take the files changed since the phase 1 commit from `git diff --name-only`, and list every acceptance manifest that pins any
  of them. That is the 86 that pin `apps/web/src` plus those pinning assets, routing, contracts and the proxy (README facts).
  For each, decide from the phase 1 interaction map:
  - **Rendered journey changed** (any spec it ran was edited): re-run the original procedure on a fresh owned stack.
    Record a new receipt. Keep the old receipt bytes (history).
  - **Only pinned bytes changed, journey unchanged:** rebind with
    `execution/maps-priority/release-admin/harness/rebind_ledger.py`.
- Then run `scripts/testing/verify_core_acceptance_audit.py` and `acceptance_batch.py --finish`. The ledger count
  must not decrease. P12-T029 and P15-T025 test browser workflows of the old interface: rerun them on the new one.
- The P14 load receipts bind the proxy file and image pins. Ask `benchmark_evidence.py` whether they still stand; if not, rerun the
  rated run on the Oracle host. The new startup and suggest traffic is not in the frozen workload, so report it separately. Any procedure that no longer passes is a defect to fix, never a procedure to weaken.

## 4. Ship

- Use the `ship-to-staging` skill (delegated to another agent, per AGENTS.md) to publish images and deploy to the
  Oracle host. Then run `check-staging`. On failure, use `diagnose-staging`.
- After deploy, run `ux_baseline.mjs` against `https://maps.labouffe.in` (cold and warm, Chromium and WebKit). Record
  it beside the phase 1 baseline so the before/after is one comparison.
- Record the deploy and measurements in `PROGRESS.md`, the Oracle deployment record, and this folder.
- At the idle boundary, run `archive-and-cleanup` for the run evidence and disposable browser outputs.

## 5. Done means

- Every phase's gate is green, and every new check was seen red once.
- The five-project matrix passes, with first failures retained.
- The acceptance ledger is at or above its pre-work count, and the audit is clean.
- Staging meets `budgets.json`, and the frame floor holds.
- The shipped product is named "labouffe Maps" with the teal accent, and accounts have saved places (user decisions of
  11 December 2026).
