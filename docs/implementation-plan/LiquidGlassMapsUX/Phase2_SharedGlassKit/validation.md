# Phase 2 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

In the FoodDeliveryAppUI clone:

```bash
npm ci
npx vitest run --reporter=json --outputFile=<run>/vitest.json
python3 <maps>/scripts/testing/vitest_outcomes.py <baseline>/vitest.json <run>/vitest.json \
  --moved OLD_FILE=NEW_FILE --split OLD_FILE=NEW_FILE   # one per moved file; a prefix would also map files that stayed
npm --prefix packages/labouffe-ui run build
python3 RandomDocuments/UIRedesign_2026-09-18/tools/validate_phase2.py   # and phases 1, 3, 4, 5
```

In Maps:

```bash
python3 scripts/dev/labouffe_ui.py check
python3 scripts/testing/shared_signin_ui.py phase3
python3 scripts/testing/liquid_glass_ux.py phase2 --labouffe <FoodDeliveryAppUI>
node scripts/testing/glass_gallery.mjs --labouffe <FoodDeliveryAppUI> --out <run>/gallery   # Chromium and WebKit
npm --prefix apps/web run build
```

`liquid_glass_ux.py phase2` asserts, by parsing files rather than grepping:

- **tokens_declared:** a CSS tokenizer (written in the script, tested) reads the pinned package's `theme.css` and the
  built `labouffe-ui.css`. Each new token is declared under `:root` and under `.dark`. Each one resolves to an opaque
  colour inside `@supports not (backdrop-filter…)`, `@media (prefers-reduced-transparency: reduce)` and
  `@media (prefers-contrast: more)`.
- **glass_contrast:** for each text token × glass token × theme, composite the glass background (with its alpha)
  over every fill and line colour of the two national styles, taken from the style build, with the glass's sheen and
  `saturate()` applied. Compute the WCAG 2.2 contrast ratio. Body text needs ≥ 4.5, and
  icons and large text need ≥ 3.0. The script prints the failing pair.
- **exports_present:** the package's `dist/index.d.ts` exports `Sheet`, `IconButton`, `SegmentedControl`,
  `SearchField`, `Chip`, `ChipRow`, `ContextMenu`, `Switch`, `Tabs`, `ToastRegion`, `Skeleton`, `ThemeToggle`,
  `StatusPill`, `createMapPin` and the primitives that were already there, each as a value and not only a type. This is read with Vite's `parseSync` through a node helper.
- **pin_matches:** `labouffe-ui.pin.json` commit equals the reviewed PR head (with `--labouffe`), and the installed tree digest equals the
  pin (reusing `labouffe_ui.py` functions).

Seen failing first: a planted token missing its `.dark` value, a glass alpha lowered until contrast fails, a removed
export, a drifted pin.
