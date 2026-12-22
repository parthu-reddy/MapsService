# Phase 2 — Shared liquid-glass kit in `@labouffe/ui`

**Goal:** every glass surface, control and motion Maps needs comes from the one shared package. labouffe.in gets
the same primitives for free. Work happens in FoodDeliveryAppUI on `codex/maps-production-integration`, following
`docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md`. That means a review PR, a detailed commit body,
and a PR conversation comment for each push. Maps then pins the new commit.

## 1. Liquid-glass tokens (`packages/labouffe-ui/src/theme.css`, the only place tokens may live)

The existing glass is a flat translucent fill with a blur. "Liquid" adds four optical cues. All four are cheap: they
use no SVG displacement filters, because backdrop displacement only works in Chromium and costs a full-screen filter
pass on every frame over a WebGL canvas.

| Cue | Token | Implementation |
| --- | --- | --- |
| Frosted body | `--glass-float-bg` (light/dark), reuse `--blur-chrome` | A new third tier for controls that float over a moving **map**: slightly more opaque than chrome so text holds contrast over saturated roads |
| Specular rim | `--glass-rim` | A 1 px gradient border (`border-image` is avoided). A `::before` mask ring with `linear-gradient(to bottom, rgba(255,255,255,.65), rgba(255,255,255,.08))`. Dark uses `.22 → .04` |
| Inner light | `--glass-sheen` | A top `radial-gradient` highlight at 6–10 % opacity, layered under content |
| Depth | existing `--elevation-2..4` | Unchanged. Its inset highlight already provides the light source. |
| Press | `--glass-press-scale: .97`, `--ease-spring` | A transform-only press with no layout shift |

Fallbacks are part of the tokens, not of components:

- `@supports not (backdrop-filter: blur(1px))` → the glass vars resolve to the opaque `--color-paper` equivalents.
- `@media (prefers-reduced-transparency: reduce)` → the same opaque values.
- `@media (prefers-contrast: more)` → opaque, with a 1 px `--glass-*-line` at full strength.
- `.dark` variants exist for every new token. "Auto" follows `prefers-color-scheme`, through the existing
  `ThemeToggle` logic once that is moved into the package.

Add `--color-maps-accent` and `--color-maps-accent-ink` as product tokens: the current teal, retuned to ≥ 4.5:1 on
`--glass-float-bg` in both themes (README decision 7, "labouffe Maps").

## 2. `Surface` variant `glass-float`

Extend `SurfaceVariant` with `'glass-float'` and add its case to `variantStyle`. Update the package doc comment: glass
belongs on surfaces that float over scrolling **or moving** content. A map is moving content. `Surface.test.tsx`
covers the new variant and the reduced-transparency fallback.

## 3. Primitives: move what labouffe already has, add only what is missing

Move these from `FoodDeliveryAppUI/src/shared/ui/**` into the package, the same way SharedSignInUI phase 1
did. Six of them (`Switch`, `Tabs`, `ToastRegion`, `SearchInput`, `StatusPill`, `mapMarker`) import only package or peer
modules and move unchanged (read 22 December). `Skeleton` imports `Surface` from the app's barrel: import it from the package.
`ThemeToggle` imports labouffe's `ThemeContext`: make it take `theme` and `onToggle` as props, and have labouffe's headers pass
them from the context. Keep its accessible names, which labouffe's smoke tests select. labouffe's `@shared/ui` barrel re-exports them, which is the app's single import point and not a shim.
`Switch`, `Tabs` (as the basis of `SegmentedControl`), `ToastRegion`, `Skeleton`, `SearchInput` (as the basis of
`SearchField`), `ThemeToggle`, `StatusPill`, `mapMarker`. Before moving, scan each file's import closure (the same
Python closure scan SharedSignInUI used) and refuse any that reach `authApi`, `tokenStore`, zodios or app state.

New primitives, each with a vitest suite in the package:

- **`Sheet`.** It has three detents (`peek` ≈ 112 px, `half` ≈ 50 dvh, `full` = viewport minus safe area), a drag
  handle, velocity-based snapping (`motion` drag with `dragElastic` and springs), and `overscroll-behavior: contain`
  inner scrolling that hands off to the drag only at scroll-top. It has a desktop `placement="floating-start"` mode:
  a 380 px card with an 16 px inset and its height fitted to content up to the viewport. It is not modal by default,
  so the map stays interactive (`role="region"`, labelled). `modal` mode reuses `Overlay` for the focus trap. Keys:
  Escape pops, `Ctrl/Cmd+↑/↓` changes detent. `onDetentChange` reports height, so the map can pad its camera.
- **`IconButton`.** It is 44 px minimum, needs `aria-label`, has a `pressed` state, and takes a `glass-float`
  surface through `surfaceStyle`.
- **`SegmentedControl`.** It uses a radiogroup with roving tabindex and an animated selection pill (a shared
  `layoutId`).
- **`SearchField`.** It follows the ARIA 1.2 combobox pattern: `role=combobox`, `aria-expanded`, `aria-controls`
  pointing at a `listbox`, and `aria-activedescendant`. It has a clear button and a leading slot (back or menu) and a
  trailing slot (avatar). It renders no data and fetches nothing: the host passes options and handlers.
- **`Chip`.** Toggle and action chips, scrollable in a row with fade masks.
- **`ContextMenu`.** It opens at a point (long-press or right-click), contains a menu with arrow-key navigation, and
  portals through `Overlay`.

## 4. Gates in FoodDeliveryAppUI

- Extend `packages/labouffe-ui/src/boundary.test.ts`: the new modules import nothing outside the package except the
  declared peers.
- Extend labouffe's existing Phase-2/Phase-4 design gates (`RandomDocuments/UIRedesign_2026-09-18/tools/`): the new
  tokens are declared only in `theme.css`, and `glass-float` is used only by floating roles.
- labouffe's full vitest outcome matches the baseline test by test (`scripts/testing/vitest_outcomes.py` in Maps,
  CP-103). Moved tests keep their names.

## 5. Maps pin bump

Update `apps/web/labouffe-ui.pin.json` to the reviewed commit and tree digest with `scripts/dev/labouffe_ui.py`.
`labouffe_ui.py check` and `shared_signin_ui.py phase3` stay green. Nothing in Maps uses the new primitives yet:
phase 4 does.

## Out of scope

Any Maps screen change.
