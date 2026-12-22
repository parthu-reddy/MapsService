# Phase 4 validation

```bash
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build
npm --prefix tests/e2e run typecheck
python3 scripts/testing/run.py --suite map --project chromium-desktop --project webkit-ios-emulated
python3 scripts/testing/run.py --suite foundation --project chromium-desktop --project webkit-ios-emulated
python3 scripts/testing/run.py --suite independent --project chromium-desktop
python3 scripts/testing/run.py --suite assets --project chromium-desktop
python3 scripts/testing/liquid_glass_ux.py phase4 --report <ux_baseline report.json>
python3 scripts/testing/shared_signin_ui.py phase3
python3 scripts/dev/repository_guard.py
```

`liquid_glass_ux.py phase4` asserts (AST and CSS-token parsing, no grep):

- **targets_realised:** for every `interaction-map.json` row targeted at phase 4, the parsed AST of `apps/web/src`
  contains an element with the target role and accessible name. No removed row's name remains.
- **old_layout_gone:** the files `Workspace.tsx`, `style.css` and `workspace.css` and the placeholder copy ("A good
  map starts") do not exist. No `grid-template-columns` with three tracks exists in Maps CSS.
- **tokens_only_from_package:** the Maps CSS tokenizer finds no literal colour, `box-shadow`, `backdrop-filter`,
  `border-radius` (other than `0`, `50%`) or duration. Every one is `var(--…)` and names a token declared in the
  pinned package.
- **glass_roles:** `backdrop-filter`/glass variants appear only on the shell's floating components (search pill,
  cluster, sheet header, toast, context menu). This is checked from the AST (`<Surface variant>` and `surfaceStyle()`
  arguments).
- **glass_budget:** in the phase-4 Playwright report, the number of elements with a computed `backdrop-filter` other
  than `none` is ≤ 4 in each captured state (home, place, pin, layers).
- **no_rebuild_on_theme:** in the Playwright trace, switching theme creates no second WebGL context. That is checked
  by counting `HTMLCanvasElement.getContext('webgl2')` calls through an injected init-script counter.
- **frame_floor:** desktop Chromium pan frame rate is ≥ max(55, baseline − 3).
- **brand_renamed:** `apps/web/index.html`'s `<title>` reads "labouffe Maps". No JSX text, attribute literal or HTML
  text in `apps/web/src` or `apps/web/*.html` contains "Atlas" or "atlas", checked through the AST and an HTML parser.
  Specs that asserted the old name (from the phase 1 inventory) are updated in the same change.
- **a11y_clean:** the `axe-core` results in the report have no serious or critical violation in any captured state.
- **panels_rehoused:** every panel component of phases 5–7 is still mounted, inside a sheet level. (Each later phase removes its
  own from this list.)
- **no_page_scroll:** in every captured state and on both browsers, `document.scrollingElement.scrollHeight ≤
  innerHeight` and `scrollWidth ≤ innerWidth` (CP-038).

Seen failing first, with a planted defect for each: a literal `#fff`, a fifth glass surface, `theme` put back in
the construction dependencies, a 3-column grid, a missing accessible name, and a 10 px horizontal overflow.
