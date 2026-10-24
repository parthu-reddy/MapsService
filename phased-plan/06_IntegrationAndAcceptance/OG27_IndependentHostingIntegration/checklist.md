# OG27 — Implementation checklist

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
  - [ ] Acceptance: HOST/TILE/STYLE/FILTER/MAPCTRL suites pass; authorised second-origin integration uses no app-internal assumptions.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P06-T031` — WebGL unsupported or lost context has useful recovery state; execute all variants.
- [ ] `P06-T033` — Viewport stress respects bounded resource and browser budgets; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
