# Phase 2 checklist

Pitfalls: CP-103, CP-104, CP-085. Workflow: `docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md`.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P2.1 · Sonnet** (after P1.7): In the existing clone
      `MapsDependenciesClones.nosync/FoodDeliveryAppUI-shared-signin`, fetch and merge `origin/main` into
      `codex/maps-production-integration` (4 commits ahead on 22 December, merges cleanly). Record the full vitest
      baseline and the import closure of the eight primitives.
- [x] **P2.2 · Opus** (after P2.1): Add the glass and accent tokens with all fallbacks, and the `glass-float` surface.
      Write `glass_contrast` in `scripts/testing/liquid_glass_ux.py` and choose values that pass it.
- [x] **P2.3 · Sonnet** (after P2.1): Move the eight primitives as plan §3 says, including the two that need a changed
      import or props. Update labouffe's call sites in the same commit. Test outcomes match the baseline.
- [x] **P2.4 · Opus** (after P2.2): Build `Sheet`: detents, drag and scroll hand-off, keyboard, focus, reduced motion,
      height reporting. Unit tests cover the snapping maths and ARIA.
- [x] **P2.5 · Sonnet** (after P2.2, P2.3): Build `IconButton`, `SegmentedControl` and `Chip` with tests.
- [x] **P2.6 · Sonnet** (after P2.3, P2.5): Build `SearchField` (ARIA 1.2 combobox) and `ContextMenu` with tests.
- [x] **P2.7 · Sonnet** (after P2.4, P2.6): Extend `boundary.test.ts`, the labouffe design gates and the remaining
      `phase2` checks. Prove each red with a planted violation.
- [x] **P2.8 · Opus** (after P2.7): Review the whole package in light, dark and opaque-fallback screenshots. Push the
      branch, open the PR, add the PR comment.
- [x] **P2.9 · Sonnet** (after P2.8): Bump `apps/web/labouffe-ui.pin.json` with `scripts/dev/labouffe_ui.py pin`. Build,
      check, run the `phase2` gate, update `PROGRESS.md`, draft `mistakes_and_improvements.md`.

## P2.1 record

22 December 2026. The branch had nothing that `origin/main` lacked: pull request 7 had merged it. It was fast-forwarded to `origin/main`
at `5bc9afe`, so the "4 commits ahead" note above no longer applies. Baseline on that commit: vitest 1,801 of 1,801 passed, type check
and lint clean (`evidence/ux/liquid-glass/phase2/baseline/`, on this Mac only).

Import closure of the eight primitives (`import-closure.json` beside the baseline): six reach only the package or its peers, as the plan
says. `Skeleton` reaches 287 app files through the `@shared/ui` barrel, 173 of which import protocol modules. `ThemeToggle` reaches one,
`ThemeContext`.

## P2.2 record

- **Alpha.** `--glass-float-bg` is 88% paper in light and 92% in dark. Every allowed text colour is at least 4.55:1 over all 16 fill and
  line colours of the two national styles, with the glass's own `saturate()` and sheen applied.
- **`ink-3` is barred from glass.** It is 2.96:1 on plain paper, below even the 3:1 for icons (`theme.css` says 3.97).
- **Accent names follow the action pair:** `--color-maps-accent` is a fill for white text, `--color-maps-accent-ink` is text. On dark
  glass no teal can be both, so the plan's "both at 4.5:1 on glass" became one rule for each.
- **The dark sheen is 5%,** not the plan's 6 to 10%: at 6% the rose text fell to 4.41:1.
- **The other glass tiers stay as they are.** They are for labouffe's own pages. Toasts use `glass-overlay` over the map with `ink`,
  and that pair is checked.

The full suite count differs by tool: vitest reports 1,801 tests at the baseline, `vitest_outcomes.py` 1,799, because two share a name.

## P2.3 record

The eight primitives moved in FoodDeliveryAppUI `cc5d52c`. App code still imports them from `@shared/ui`. `ThemeToggle` takes `theme` and
`onToggle`; its five call sites pass them. The `StatusPill` test file also held app-model tests, so it was split, which
`vitest_outcomes.py --split` follows. All 1,799 baseline tests are present and passing; no name was changed.

## P2.4 record

`Sheet` is in `packages/labouffe-ui/src/sheet` (`d51eeeb`, `b5582fa`, `8c27a18`): 30 unit tests, and every planted defect is caught. Three
survived at first and each got a test: a throw's speed kept for later moves, a press that catches the sheet in flight, a cancelled drag that
keeps its speed. The handle is full width but 28px high; phase 4 asks for 44px, and the header around it already takes the drag.

## P2.5 and P2.6 record

`IconButton`, `SegmentedControl`, `Chip`, `ChipRow`, `SearchField` and `ContextMenu` (`1487655`). `SearchInput`, moved in P2.3 and rendered
by nothing, was replaced by `SearchField` and deleted.

**First failure:** in WebKit with touch, a tap on a suggestion or on the clear button did nothing. The code cancelled `pointerdown` to keep
focus in the field, and WebKit then sends no click. All unit tests passed. It cancels `mousedown` now, checked in both engines.

## P2.7 record

- **Package** (`9449cf3`): tokens only in `theme.css`; floating glass only in four components; every exported component carries the reset
  scope on its own root (nine did not). A planted violation failed each rule.
- **Maps:** `tokens_declared`, `exports_present` and `pin_matches` join `glass_contrast`. 25 of 25 planted defects are killed by the intended
  test (`tests/foundation/mutations/liquid_glass_kit.json`).
- **No duplicates:** `shared_signin_ui.py` covers the new names, and phase 3 now looks for duplicates in Maps too. It never had: a planted
  second `SearchField` passed until this was added.
- **labouffe design gates:** the five gates name old paths, so their files needed an update. It is commit `c2579c0` on local branch
  `codex/glass-kit-gates` in the clone `MapsDependenciesClones.nosync/RandomDocuments-glass-gates`. RandomDocuments is not one of the four
  repositories this work may push to, so **it is not pushed**, and the published gates 2 to 5 fail on the branch until it is.

## P2.8 record

[FoodDeliveryAppUI pull request 8](https://github.com/parthu-reddy/FoodDeliveryAppUI/pull/8), head `9449cf3`, with a review comment for each
commit. It is open; its merge is not part of this work. That repository runs no CI checks on it. On that commit: 1,945 of 1,945 distinct
tests, type check, lint and build clean, five design gates pass with the updated files.

`scripts/testing/glass_gallery.mjs` renders the whole kit over the real map colours: 69 of 69 checks in Chromium and WebKit, and 16
screenshots in light, dark and opaque (`evidence/ux/liquid-glass/phase2/gallery`, on this Mac only).

Not checked: a physical phone, and VoiceOver.

For the next phases: a toast covers the search field on a phone, so Maps must place it elsewhere; on a wide screen the search field must
stack above the sheet card (the sheet is at `z-index` 30), or the card covers the suggestions.

## P2.9 record

Maps pins `9449cf3`. `labouffe_ui.py check`, `shared_signin_ui.py` phases 1 to 3, `liquid_glass_ux.py phase2 --labouffe` (4 of 4) and the web
build pass. The pin check was seen failing with the old commit pinned and with one installed file edited. No Maps screen imports a new
component yet.

The sign-in screen is the one Maps screen the package draws. Its browser tests (`tests/e2e/maps-session`) pass 25 of 25 in five browser
setups. First failure: `scripts/e2e/maps_session.py` stopped before any test, because its public test address did not serve the app within
90 seconds. The same tests were then run against the same server on a local HTTPS address with a throwaway certificate.

**Re-pinned after the review, 22 December 2026.** Pull request 8 was merged as `1689b18`. Maps pins its reviewed head `7a8b411`, whose tree is
the same as the merge commit's. The review fixed a drag lost when the host renders, two second-finger faults, a mouse that leaves the header,
a swallowed key press after a touch drag, and Safari's Enter that ends a composition. On this pin: `labouffe_ui.py check`,
`shared_signin_ui.py` phases 1 to 3, `liquid_glass_ux.py phase2 --labouffe` (4 of 4), 53 foundation tests of the pin and the kit, type check
and web build pass; the gallery passed 70 of 70 on the same package source. `tests/e2e/maps-session` was not run again.
The design gates named under P2.8 are pushed to RandomDocuments `main` as `aaec872`.
