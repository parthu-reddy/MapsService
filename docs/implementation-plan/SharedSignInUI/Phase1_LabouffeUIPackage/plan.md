# Phase 1: extract `@labouffe/ui` in FoodDeliveryAppUI

Repository: FoodDeliveryAppUI. Branch: `codex/maps-production-integration`. Clone:
`/Users/parthureddy/Documents/MapsDependenciesClones.nosync/FoodDeliveryAppUI-shared-signin`, taken
from `origin/codex/maps-production-integration` = `origin/main` = `09512b1`.

The old clone `MapsDependenciesClones.nosync/FoodDeliveryAppUI` carries one unpushed commit,
`abe3a47`. Its PR #6 merged as `09512b1`, which superseded it (CP-086). That clone is not used.

## Import closure before the change (scan output, 7 December 2026)

Entry points: `AuthForm.tsx`, `SessionManagementModal.tsx`.

- Presentation, which moves into the package:
  - `shared/ui/action/Button.tsx`, `feedback/Spinner.tsx`, `Input.tsx`
  - `surface/Surface.tsx`, `surface/surfaceStyle.ts`
  - `overlay/Modal.tsx`, `overlay/Overlay.tsx`
  - `motion/motionPresets.ts`
  - `formatPhone` from `lib/phone.ts`
- App state, which does not move:
  - `contexts/ThemeContext.tsx`: `AuthForm` will take `theme` as a prop, as
    `SessionManagementModal` already does.
  - `shared/time/*`: the modal will receive `lastActive` already formatted.
- Protocol, which must never move: `features/identity/model/authApi.ts`, `lib/tokenStore.ts`,
  `lib/authFetch.ts`, `lib/zodiosConfig.ts`, `lib/axiosFetchAdapter.ts`, `lib/logger.ts`,
  `lib/env.ts`, `types/index.ts` and the generated schemas. They are reached only through
  `import type { Session } from '../model/authApi'` in `SessionManagementModal.tsx`.
- External: `react`, `react-dom` (Overlay's portal), `motion/react`, `lucide-react`.

## Target layout

```
packages/labouffe-ui/
  package.json          @labouffe/ui 1.0.0, type module, exports ".", "./labouffe-ui.css", "./theme.css"
                        peerDependencies: react, react-dom, motion, lucide-react (labouffe's resolved versions)
                        no lockfile and no devDependencies: it builds with the FoodDeliveryAppUI root
                        toolchain (root npm ci, then npm --prefix packages/labouffe-ui run build), so there
                        is one React and one csstype (a package-local install duplicated React; see lessons)
  tsconfig.build.json   emits dist/*.js and dist/*.d.ts from src, tests excluded
  scripts/scope-preflight.mjs  after the Tailwind CLI (root devDependency @tailwindcss/cli 4.3.2) compiles
                        standalone.css, wraps preflight in @scope ([data-lb-ui]) and rewrites html,:host to
                        :scope; throws if a document-root selector survives
  src/
    index.ts            the public entry
    theme.css           every design token (moved out of src/index.css), the dark variant and .lb-button press
    standalone.css      the compiled-CSS entry, used only by the package build
    action/Button.tsx, feedback/Spinner.tsx, form/Input.tsx, surface/Surface.tsx, surface/surfaceStyle.ts,
    overlay/Overlay.tsx, overlay/Modal.tsx, motion/motionPresets.ts, phone/formatPhone.ts,
    signin/AuthForm.tsx, signin/SessionManagementModal.tsx, signin/OtpSignIn.tsx, signin/model.ts,
    signin/SignInSheet.tsx (the full-screen container for hosts without Tailwind: only classes used in the
    package source exist in the compiled CSS, so the container lives here too)
    (each existing test moves with its file; boundary.test.ts is new)
```

## Changes in labouffe (all callers updated in the same change, with no shims)

- `src/shared/ui/index.ts` re-exports `Button`, `Spinner`, `Input`, `Surface`, `surfaceStyle`,
  `Overlay`, `Modal` and the motion presets from `@labouffe/ui`. The 25 direct-path importers inside
  `shared/ui` and `ReorderStrip.tsx` import from `@labouffe/ui`. The scan lists them in
  `validation.md`.
- The 5 `formatPhone` importers import it from `@labouffe/ui`, and `lib/phone.ts` drops it.
- `LoginScreen.tsx` renders `<OtpSignIn model={…} theme={theme} />`. `AdminStepUp.tsx` renders the
  package's `SessionManagementModal`. Each maps `Session` to `SessionChoice` with `formatDateTime`.
  `useOtpLogin` keeps its protocol and returns `sessionChoices` in place of `activeSessions`.
- `src/index.css`:
  - imports `../packages/labouffe-ui/src/theme.css` in place of its token blocks
  - adds `@source "../packages/labouffe-ui/src"`
  - keeps the Google Fonts import, the `body` base, `.app-background`, the global reduced-motion
    `*` rule and the print rules, which are app policy
- tsconfig, vite and vitest gain the `@labouffe/ui` alias to `packages/labouffe-ui/src/index.ts`.
  tsconfig excludes the package's `node_modules` and `dist`.

## Model interface (the contract both apps implement)

```ts
interface SessionChoice { id: string; os: string; browser: string; lastActive?: string }
interface OtpSignInModel {
  phoneNumber: string; setPhone(v: string): void; otpCode: string; setOtpCode(v: string): void;
  otpSent: boolean; loading: boolean; error: string;
  sendOtp(e: FormEvent): void; verifyOtp(e: FormEvent): void; resendOtp(): void; back(): void;
  showSessionModal: boolean; setShowSessionModal(open: boolean): void;
  sessionChoices: SessionChoice[]; onReplaceSession(id: string): Promise<void>;
  // Dev autofill, labouffe only. Flat optional fields matching useOtpLogin, so its tests stay unchanged.
  canAutofillOtp?: boolean; devOtpLookupError?: string; autofillOtp?(): void;
}
```

## No behaviour change

- The DOM, classes, copy, labels, test ids and ARIA of `AuthForm` and `SessionManagementModal` stay
  the same. The only addition is the inert `data-lb-ui` attribute on the AuthForm root and the
  Overlay root.
- The existing `AuthForm.test.tsx` and `useOtpLogin.test.tsx` pass with only their import paths and
  the renamed `sessionChoices` field changed. So do the primitive tests (Button, Spinner, Surface,
  Modal, Overlay, motionPresets), the `AdminStepUp` tests and the full vitest suite.
- The `UIRedesign` phase 1 to 5 gates give the same results before and after.

Applicable pitfalls: CP-018 (map coverage before adding tests), CP-063 (structural enumeration),
CP-066 (a mutation must fail on its target assertion), CP-075 (read the other repository at the
pinned commit) and CP-086 (a review-clone commit that is never pushed is lost).

## Outcome (7 to 10 December 2026)

- The UIRedesign gates 2, 4 and 5 hard-code the old file paths, so three of their checks fail after the
  move even though the code is unchanged. They live in `RandomDocuments`, outside the four authorized
  repositories. The fix landed there as RandomDocuments `5131cdd` ("fix(gates): scan the @labouffe/ui
  package"). It covers the whole package rather than three paths, so the narrower patch prepared here was
  deleted. On merged FoodDeliveryAppUI `dadcace`, all five gates pass (18/18, 15/15, 13/13, 13/13 and 16/16).
- `npm run build` stops at `generate:api`, which needs sibling OpenAPI specs that this clone does not
  have. That is the environment, not this change. `npx vite build` is the local build check.
