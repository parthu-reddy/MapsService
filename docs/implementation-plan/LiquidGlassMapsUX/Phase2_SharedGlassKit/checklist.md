# Phase 2 checklist

Pitfalls: CP-103, CP-104, CP-085. Workflow: `docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md`.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P2.1 · Sonnet** (after P1.7): In the existing clone
      `MapsDependenciesClones.nosync/FoodDeliveryAppUI-shared-signin`, fetch and merge `origin/main` into
      `codex/maps-production-integration` (4 commits ahead on 22 December, merges cleanly). Record the full vitest
      baseline and the import closure of the eight primitives.
- [x] **P2.2 · Opus** (after P2.1): Add the glass and accent tokens with all fallbacks, and the `glass-float` surface.
      Write `glass_contrast` in `scripts/testing/liquid_glass_ux.py` and choose values that pass it.
- [ ] **P2.3 · Sonnet** (after P2.1): Move the eight primitives as plan §3 says, including the two that need a changed
      import or props. Update labouffe's call sites in the same commit. Test outcomes match the baseline.
- [ ] **P2.4 · Opus** (after P2.2): Build `Sheet`: detents, drag and scroll hand-off, keyboard, focus, reduced motion,
      height reporting. Unit tests cover the snapping maths and ARIA.
- [ ] **P2.5 · Sonnet** (after P2.2, P2.3): Build `IconButton`, `SegmentedControl` and `Chip` with tests.
- [ ] **P2.6 · Sonnet** (after P2.3, P2.5): Build `SearchField` (ARIA 1.2 combobox) and `ContextMenu` with tests.
- [ ] **P2.7 · Sonnet** (after P2.4, P2.6): Extend `boundary.test.ts`, the labouffe design gates and the remaining
      `phase2` checks. Prove each red with a planted violation.
- [ ] **P2.8 · Opus** (after P2.7): Review the whole package in light, dark and opaque-fallback screenshots. Push the
      branch, open the PR, add the PR comment.
- [ ] **P2.9 · Sonnet** (after P2.8): Bump `apps/web/labouffe-ui.pin.json` with `scripts/dev/labouffe_ui.py pin`. Build,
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
