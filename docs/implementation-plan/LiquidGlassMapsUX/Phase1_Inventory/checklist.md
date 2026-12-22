# Phase 1 checklist

Pitfalls to read first: CP-009, CP-010, CP-037, CP-042, CP-095, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P1.1 · Sonnet** (ready): Write `scripts/testing/ui_inventory.mjs` with Vite's `parseSync`: every interactive
      element in `apps/web/src/**/*.tsx`, and every locator literal in the specs and fixtures. Output is sorted and
      byte-stable. Unit tests in `tests/map/ui-inventory.test.mjs`, on small fixture files. CI's quick
      job runs `tests/foundation` without installed packages, so tests that need Vite or ajv go in `tests/map`.
- [x] **P1.2 · Sonnet** (after P1.1): Join the acceptance manifests to scenario IDs and spec titles, and list the
      manifests that pin any other file this plan changes. Generate `interaction-map.json` with empty targets.
- [x] **P1.3 · Opus** (after P1.2): Fill every row's `target` from plan §1. Quote the original procedure for each
      acceptance-owned row. Search the scenario texts for a clear-selection-on-move rule, and list the required
      disclosures with their owners. Record the commands and results here.
- [x] **P1.4 · Sonnet** (after P1.1): Write `scripts/testing/liquid_glass_ux.py` with the four `phase1` checks and their
      tests. Add a `scripts/testing/mutate.py` spec that plants the defects in validation.md; every one must be killed
      by its named check.
- [x] **P1.5 · Sonnet** (ready): Write `scripts/testing/ux_baseline.mjs` and `baseline.schema.json`, and pin `axe-core`
      in `tests/e2e`. Try it on a local build first.
- [x] **P1.6 · Sonnet** (after P1.5): Record the baseline against `https://maps.labouffe.in`: cold and warm, Chromium
      and WebKit, five samples. First confirm that nothing else is measuring or shipping there. Keep the report under
      `evidence/ux/liquid-glass/phase1/`.
- [x] **P1.7 · Opus** (after P1.3, P1.4, P1.6): Review, run the phase gate, commit with the ledger count at the start,
      update `PROGRESS.md`, write `mistakes_and_improvements.md`.

## P1.3 record

Started from `91debccb8`, ledger 491 of 507 passed (P12-T029 passed on 22 December; P15-T025 is still being tested on this interface).

**Homes.** Of 414 controls, 364 keep their name and role and 50 get a new home. Of 258 selectors that match no control, 134 are kept,
123 address other pages and one, a pre-release heading, is removed. A name changes only where the new design replaces the control,
because each rename means editing tests and proving acceptance rows again.

**Renamed controls that a scenario owns by test title,** so their phases must rerun those scenarios: open and close area studio, the
area studio dialog, the search field and its button, use as start and as destination, and the stop latitude and longitude fields. The
rows' `owners` name the scenarios.

**Selection may persist when the map moves.** A search of every string in the three `SCENARIOS-*.json` files for clearing, keeping or
losing a selection found four cases: P09-T019, P10-T030, P12-T002 and P06-T029. None asks for it to be cleared on a move. P12-T002
("Selection persists across style changes and reload") and P06-T029 require it to be kept.

**Disclosures that stay rendered.** All 414 rows include the named source and coverage regions, and every one of those is `kept`: basemap
source date, India basemap scope, national services scope, regional map scope, data notice, map availability, elevation source,
precision and attribution, PIN source, stop source, route data and identity, postal sources and release, and the source feature
detail. These sentences are asserted by tests and also stay word for word:

- "Terrain, hillshade, satellite and hybrid are unavailable"
- "Confidence unassessed · ambiguity unresolved · address unverified."
- "This page is not the complete boundary answer."
- "Selected postal office directory · source review pending; coverage unverified."
- "Advanced autocomplete is unavailable": P11-T021 requires it until type-ahead passes "its own
  index/corpus/limits". Phase 5 builds exactly that, removes the sentence only for a release that has the index, and reruns P11-T021.
- "Public links are paused while the map is focused on a private selection."
- "Private content is hidden because access could not be verified"

**What the map cannot prove.** Owners are found from test titles for 20 of the 86 manifests, from spec files for 47, and for 19 not at
all (P01-T015, P09-T027, P13-T021, T025 and T026, P14-T003, T009, T010, T011, T013 and T022, P15-T009, T010, T013, T014, T017 and T029,
XC-T004 and T017). A row without owners is therefore not proof that no scenario uses it. P9.3 checks these 19 by hand.

**Found on the way.** `tests/e2e/private-projections-app` and `tests/e2e/session-app` mount the real components by path (`PrivateAreas`,
`PrivateBoundaryLookup`, `SaveSelection`, `SavedRoutePanel`, `RoadPanel`, `Inspector`, `useMetadata`, `useSavedAreas`, `ResourceExport`,
`Session`, `Account`). A phase that moves or deletes one of these changes the test page in the same package.

## P1.6 record

`baseline.json` is run `20261222T132643Z` against the live site, five samples per browser, tool at `5b53d2554`. The waterfalls are in
`evidence/ux/liquid-glass/phase1/` on this Mac (ignored by git). Medians:

| | First tile requested | Map ready |
| --- | --- | --- |
| Desktop Chromium, cold | 12.4 s | 13.8 s |
| Desktop Chromium, warm | 9.7 s | 10.7 s |
| iPhone WebKit, cold | 10.6 s | 11.2 s |
| iPhone WebKit, warm | 10.4 s | 11.1 s |

Search 0.4 s, reverse lookup 0.4 s, PIN 1.1 s, short routes 0.4 to 0.55 s, Delhi to Bengaluru 1.9 to 2.1 s. Pan, zoom and rotate hold 60
frames a second on this Mac's graphics chip. One accessibility rule fails, `label-content-name-mismatch` (serious, three elements).

**How to compare with it.** The run seven minutes earlier, `20261222T131912Z`, was faster in nearly every figure, mostly by 5 to 25%, with
nothing changed on the site. It is not the baseline, because the recorder misjudged one of its loads. So a later phase may claim an
improvement or a loss only beyond 25%, or from old and new builds measured in turn in one session. The phase 3 targets (3 s cold,
1.5 s warm) are far outside that range.

## P1.7 record

`liquid_glass_ux.py phase1` passes 4 of 4. `mutate.py` on `tests/foundation/mutations/liquid_glass_ux.json`: 25 of 25 killed. The Opus
review planted 16 more: 14 were caught at once, and tests were added for the other two.
