# Phase 2 validation

In the FoodDeliveryAppUI clone:

```bash
npm ci
npx vitest run --reporter=json --outputFile=<run>/vitest.json
python3 <maps>/scripts/testing/vitest_outcomes.py <baseline>/vitest.json <run>/vitest.json --moved src/shared/ui/=packages/labouffe-ui/src/
npm --prefix packages/labouffe-ui run build
python3 RandomDocuments/UIRedesign_2026-09-18/tools/validate_phase2.py
```

In Maps:

```bash
python3 scripts/dev/labouffe_ui.py check
python3 scripts/testing/shared_signin_ui.py phase3
python3 scripts/testing/liquid_glass_ux.py phase2
npm --prefix apps/web run build
```

`liquid_glass_ux.py phase2` asserts, by parsing files rather than grepping:

- **tokens_declared:** a CSS tokenizer (written in the script, tested) reads the pinned package's `theme.css` and the
  built `labouffe-ui.css`. Each new token is declared under `:root` and under `.dark`. Each one resolves to an opaque
  colour inside `@supports not (backdrop-filter…)`, `@media (prefers-reduced-transparency: reduce)` and
  `@media (prefers-contrast: more)`.
- **glass_contrast:** for each text token × glass token × theme, composite the glass background (with its alpha)
  over the eight worst-case backdrop colours. Those colours are the extremes of fill and line colours in the pinned
  streets and dark style JSON, read with `json`. Compute the WCAG 2.2 contrast ratio. Body text needs ≥ 4.5, and
  icons and large text need ≥ 3.0. The script prints the failing pair.
- **exports_present:** the package's `dist/index.d.ts` exports `Sheet`, `IconButton`, `SegmentedControl`,
  `SearchField`, `Chip`, `ContextMenu`, `Switch`, `ToastRegion`, `Skeleton`, `ThemeToggle`, `StatusPill` and
  `mapMarker`. This is read with Vite's `parseSync` through a node helper.
- **pin_matches:** `labouffe-ui.pin.json` commit equals the reviewed PR head, and the installed tree digest equals the
  pin (reusing `labouffe_ui.py` functions).

Seen failing first: a planted token missing its `.dark` value, a glass alpha lowered until contrast fails, a removed
export, a drifted pin.
