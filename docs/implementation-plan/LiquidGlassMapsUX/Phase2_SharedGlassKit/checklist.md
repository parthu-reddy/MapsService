# Phase 2 checklist

Pitfalls: CP-103, CP-104, CP-085. Workflow: `docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md`.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P2.1 · Sonnet** (after P1.7): In the existing clone
      `MapsDependenciesClones.nosync/FoodDeliveryAppUI-shared-signin`, fetch and merge `origin/main` into
      `codex/maps-production-integration` (4 commits ahead on 22 December, merges cleanly). Record the full vitest
      baseline and the import closure of the eight primitives.
- [ ] **P2.2 · Opus** (after P2.1): Add the glass and accent tokens with all fallbacks, and the `glass-float` surface.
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
