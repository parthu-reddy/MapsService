# Shared sign-in UI: one labouffe sign-in screen for labouffe.in and maps.labouffe.in

User decision, 7 December 2026: there is one labouffe account across products, like a Google account
used by Google Maps. The Maps sign-in screen must be the **same UI code** as labouffe.in's login
screen. That code lives in one shared package, and each app pins it. Each app keeps its own session
protocol:

- labouffe.in uses bearer tokens: `useOtpLogin`, `authApi` and `tokenStore`.
- Maps uses an HttpOnly cookie plus a CSRF token: `session-controller`, through
  `/api/v1/maps-session/*`.

Out of scope: replacing Ola Maps inside the food delivery app, and single sign-on across the two
origins. Nothing here may block either of them.

## Facts this plan rests on

Each fact was read in code or printed from a real run on 7 December 2026.

| Fact | How verified |
| --- | --- |
| `AuthForm.tsx` and `SessionManagementModal.tsx` pull in 29 files. The only route to `authApi`, `tokenStore`, `authFetch` and zodios is the `type Session` import in `SessionManagementModal.tsx`. | A Python import-closure scan over the FoodDeliveryAppUI clone at `09512b1`, resolving the `@shared/ui` barrel by named export. Its output is in Phase1's `plan.md`. |
| The presentational closure is `Button`, `Spinner`, `Input`, `Surface`, `surfaceStyle`, `Modal`, `Overlay` and `motionPresets`, plus `ThemeContext` (only `AuthForm` reads it), `lib/phone` and `shared/time` (only for `formatDateTime`). | Same scan |
| The external dependencies are `react`, `react-dom`, `motion/react` and `lucide-react`. | Same scan |
| Maps' sign-in is the inline form in `apps/web/src/Account.tsx`. It is rendered by `main.tsx` and by two E2E harness apps (`tests/e2e/session-app`, `tests/e2e/private-projections-app`). | `git grep` over `apps/web/src`, `tests` and `scripts` |
| The OTP-form E2E suites are `tests/e2e/maps-session/lifecycle.spec.ts` (owned mocked transport, run by `scripts/e2e/maps_session.py`) and `tests/e2e/maps-live/fixtures.ts`, which `lifecycle.spec.ts`, `selection.spec.ts` and `workflows.spec.ts` use. `tests/e2e/identity/login.spec.ts` and `session-recovery` drive the OIDC-fixture provider form, which this plan does not change. | Reading each spec |
| Maps' web bundle is built in two places: locally (`scripts/deploy/stack.py` `build_web`, through `local_identity_stack.web`) and in `foundation.yml` (`npm --prefix apps/web ci`, then `scripts/dev/ci.py`, which runs `npm --prefix apps/web run build`). It is not built in Docker. | Reading `stack.py`, `foundation.yml` and `ci.py` |
| FoodDeliveryAppUI and MapsService are private repositories. The local `gh` token has `repo` but not `read:packages`. Maps' workflows hold `CHECKOUT_TOKEN`, which reads the private Java and Deployment repositories. | `gh repo view`, `gh auth status`, the publish-images header comment |
| Maps' global element CSS (`h2`, `p`, `button{min-height:44px}`, `header`, `main`, `aside`, `nav`) is unlayered. It would beat Tailwind's layered utilities inside the shared form. | Reading `apps/web/src/style.css` |
| The main Maps web has no CSP header, and it does not load Google Fonts. | Searching `internal`, `cmd`, `deploy` and `index.html` |

## Decisions

1. **Where the package lives:** `FoodDeliveryAppUI/packages/labouffe-ui`, named `@labouffe/ui`,
   version `1.0.0`. It is a real package: relative imports only, its own `package.json`, its own
   build (JS, `.d.ts`, compiled CSS) and its own boundary test. labouffe.in reads its source through
   the `@labouffe/ui` alias (tsconfig, vite and vitest), so it always runs the code at its own
   commit. labouffe's `@shared/ui` barrel re-exports the moved primitives. That barrel is the app's
   single import point, so this is not a compatibility shim.
2. **How Maps pins it:** by FoodDeliveryAppUI commit. `apps/web/labouffe-ui.pin.json` records
   repository, commit, package version and the SHA-256 of the built package tree.
   `scripts/dev/labouffe_ui.py` fetches that commit, builds the package and verifies the tree
   digest. It then writes the package to `apps/web/.labouffe-ui/` (gitignored), which
   `apps/web/package.json` names as `file:.labouffe-ui`, with `install-links=true` in
   `apps/web/.npmrc`. Foundation CI checks the commit out with `CHECKOUT_TOKEN`.
   Rejected: GitHub Packages. Every local web build and deploy would need `read:packages`, which the
   local token lacks, and a publish workflow would publish before review. Also rejected: a committed
   tarball, which would duplicate code.
3. **How styling ships:** the package ships compiled CSS (`@labouffe/ui/labouffe-ui.css`), built by
   Tailwind 4 from the package's own source and tokens.
   - Tailwind's preflight is wrapped in `@scope ([data-lb-ui])`, so it resets only the shared
     subtree. The `AuthForm` root and the `Overlay` portal root carry `data-lb-ui`.
   - Maps' global element rules move under `:where(.app)`. Specificity is unchanged, and the
     portaled sign-in is no longer reached by them.
   - Maps does not adopt Tailwind. labouffe keeps its own Tailwind build, which scans the package
     source and imports the package's `theme.css`. The design tokens are defined once, in the
     package.
4. **Hooks:** the package exports the view-model interface `OtpSignInModel` and the composed view
   `OtpSignIn` (`AuthForm` plus `SessionManagementModal`).
   - labouffe: `useOtpLogin` returns that model.
   - Maps: `useMapsSignIn` wraps `SessionController` through a pure `MapsSignIn` state machine,
     which `node --test` can exercise.
   - Maps omits portals, `CompleteProfileModal` and Dev autofill.

## Phases, ordered by dependency

| Phase | Owns | Depends on |
| --- | --- | --- |
| [Phase1_LabouffeUIPackage](Phase1_LabouffeUIPackage/plan.md) | Extract `@labouffe/ui` in FoodDeliveryAppUI. labouffe's login switches to it with no behaviour change. | None |
| [Phase2_MapsPackagePin](Phase2_MapsPackagePin/plan.md) | Maps pins, fetches, builds and verifies the package locally and in CI. | Phase 1, pushed |
| [Phase3_MapsSignInScreen](Phase3_MapsSignInScreen/plan.md) | The Maps adapter hook and full-screen sign-in. The old form is deleted, the narrow overflow fixed and the session limit kept. | Phase 2 |
| [Phase4_ShipAndRecord](Phase4_ShipAndRecord/plan.md) | The PR and its comments, the MapsService commit (after asking the user), the deploy (after the user approves) and the records. | Phases 1 to 3 |

The phases have no migration or compatibility step. The old Maps form is deleted in the same change
that adds its replacement.

Validation for every phase: `python3 scripts/testing/shared_signin_ui.py <phase>`, described in
each phase's `validation.md`.
