# Phase 1 checklist

- [x] Baseline in the clone at `09512b1`: `npm ci`, typecheck, lint and full `vitest run` pass (1788 of 1788; JSON outcome kept). `UIRedesign` gates 1 to 5 pass.
- [x] Phase-1 validator written and seen failing before the move ("package directory exists").
- [x] Create `packages/labouffe-ui`: package.json, tsconfig.build.json, `scripts/scope-preflight.mjs` and the src tree. Root toolchain, no package lock.
- [x] Move the primitives and their tests with `git mv`. Rewrite their internal imports to relative ones.
- [x] Move `AuthForm` and `SessionManagementModal`. Add the `theme` prop and `SessionChoice`. Add `OtpSignIn`, `SignInSheet` and `model.ts`.
- [x] Move the tokens into `theme.css`. `index.css` imports it and gains `@source` for the package.
- [x] Add the aliases to tsconfig, vite and vitest. Add the tsconfig exclude and the eslint ignore for the package's `dist`.
- [x] Update every importer the scan listed: the barrel, `shared/ui` internals, `ReorderStrip` and the `formatPhone` users.
- [x] Update `LoginScreen`, `AdminStepUp` and `useOtpLogin` (`sessionChoices`).
- [x] `boundary.test.ts` seen failing on a planted relative `tokenStore` import (leaves `src`) and on a planted `@/features/identity` import (not allowlisted), then reverted.
- [x] Validator mutations seen failing, then reverted: an `export function Button` in `src/shared/ui`, `'Send One-Time OTP'` in `LoginScreen`, a `tokenStore` import in the package.
- [x] Rerun: typecheck 0, lint 0, `npx vite build` 0. `vitest_outcomes.py` against the baseline: all 1786 baseline keys pass, none missing (7 moved test files mapped by `--moved`). New: 2 boundary tests and 4 SignInSheet tests; the package suite passes 47 of 47.
- [x] `UIRedesign` gates: 3 path-only failures, explained in the plan; the proposed patch makes all five match the baseline.
- [x] Package build twice: `dist` holds JS, d.ts and `labouffe-ui.css`; both builds give dist digest `98c10a7e…`.
- [x] Commit with a detailed body, push `codex/maps-production-integration`, open the PR and add the top-level comment. FoodDeliveryAppUI PR #7 was merged as `dadcace` on 10 December 2026.
- [x] Record `mistakes_and_improvements.md` (updated 10 December 2026 with the gate fix `5131cdd`).
