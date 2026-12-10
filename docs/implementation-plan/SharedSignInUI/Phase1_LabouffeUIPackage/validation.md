# Phase 1 validation

Every check is programmatic. Run each from the stated directory and keep the output.

## 1. Structural validator (MapsService)

```bash
python3 scripts/testing/shared_signin_ui.py phase1 --labouffe /Users/parthureddy/Documents/MapsDependenciesClones.nosync/FoodDeliveryAppUI-shared-signin
```

The validator resolves imports through labouffe's aliases and the `@shared/ui` barrel. It asserts:

- package name, semver version, exports (`.`, `./labouffe-ui.css`, `./theme.css`) and peer-only runtime libraries
- the import closure of `packages/labouffe-ui/src/index.ts` resolves, stays inside the package and
  reaches only `react`, `react-dom`, `react/jsx-runtime`, `motion/react` and `lucide-react`
- no package file, tests included, imports `authApi`, `tokenStore`, `authFetch`, zodios,
  `useOtpLogin`, `axiosFetchAdapter` or `sessionKeepAlive`
- every import in labouffe `src/` resolves: no moved file leaves a dangling importer
- no file in labouffe `src/` exports a declaration named `AuthForm`, `SessionManagementModal`,
  `OtpSignIn`, `Button`, `Spinner`, `Input`, `Surface`, `surfaceStyle`, `Overlay`, `Modal`,
  `useMotionPresets` or `formatPhone`
- the sign-in copy ("Send One-Time OTP", "ENTER SECURE CODE", "Verify & Secure Log In", "Session
  Limit Reached", "Resend SMS Code") appears only in package source
- labouffe imports the package only by its entry, and `LoginScreen` renders `<OtpSignIn>`
- every token in `theme.css` is declared there only. `index.css` imports the theme and `@source`s
  the package.
- tsconfig, vite and vitest alias `@labouffe/ui` to the package source

Seen failing first: before the package existed it reported `FAIL package directory exists`
(7 December 2026). After the move, each of these mutations must fail exactly its own check:

- a planted `export function Button` in `src/shared/ui`
- a planted `'Send One-Time OTP'` string in `LoginScreen`
- a planted `import '@/lib/tokenStore'` in a package file

## 2. Package boundary test (FoodDeliveryAppUI, runs in its own CI)

`packages/labouffe-ui/src/boundary.test.ts` reads every package source file. It fails on any import
that is neither relative nor in the allowlist. It must fail on a planted `tokenStore` import, then
pass once the import is reverted.

## 3. Behaviour unchanged (FoodDeliveryAppUI)

```bash
npm run typecheck && npm run lint
npx vitest run --reporter=json --outputFile=<run>/vitest.json
npm run build
```

- Compare the vitest JSON outcomes test by test against the baseline taken at `09512b1`.
  - Every baseline test must still exist, under its new path where the file moved, and pass.
  - New tests are listed separately. A skip is not a pass (CP-075).
  - The comparison script is `scripts/testing/vitest_outcomes.py` in MapsService:
    `python3 scripts/testing/vitest_outcomes.py BASELINE.json AFTER.json --moved OLD=NEW…`.
- `UIRedesign` gates. Run them from a temporary workspace that links `FoodDeliveryAppUI` to the
  clone and copies the tools:
  `for p in 1 2 3 4 5; do python3 …/tools/validate_phase$p.py --skip-toolchain; done`. Each gate
  must give the same PASS/FAIL set as at baseline.

## 4. Package build reproducibility

```bash
cd packages/labouffe-ui
npm ci
npm run build
python3 -c "…tree_sha256(dist)…"
```

Two clean builds, in separate clones, must give the same tree digest. Phase 2 pins that digest.
