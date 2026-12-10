# Phase 3: Maps renders the shared sign-in; the old form is deleted

Depends on Phase 2: `@labouffe/ui` is installed in `apps/web` from the pin.

## Consumers today (`git grep`, 7 December 2026)

- `apps/web/src/Account.tsx` is the only sign-in UI.
  - It renders the account status, Sign in/Sign out, the inline OTP form, the session `<select>`
    and the notices.
  - It is used by `main.tsx` (both app shells), `tests/e2e/session-app/main.tsx` and
    `tests/e2e/private-projections-app/main.tsx`.
- `session-controller.ts` owns the protocol (`beginSignIn`, `signInOperation`, `cancelSignIn`).
  It is unchanged in this phase.

## Design

- `apps/web/src/signin/maps-sign-in.ts`: a pure `MapsSignIn` state machine with no React. It drives
  a `SignInPort` (`beginSignIn`, `signInOperation`, `cancelSignIn`), which `SessionController`
  satisfies structurally, and publishes the fields of `OtpSignInModel`.
  - `open()`: `beginSignIn()`. A `null` result means another tab already signed in, so the sheet
    stays closed.
  - `sendOtp`: checks for 10 digits, then `otp`.
  - `verifyOtp`: checks for 6 digits, then `login`. A `SESSION_LIMIT` result opens the session
    choice (`sessionChoices` from `{id, device, os, browser}`, without `lastActive`, which Maps'
    protocol does not report).
  - `replaceSession(id)`: `login` with `replace_session_id`. The controller still handles a stale
    choice (`SESSION_CHOICE_UNAVAILABLE`) and refreshes the choices.
  - `resendOtp`: `beginSignIn()` renews the pre-login binding, then `otp` for the same number, so
    an expired binding recovers in one action (the old "Request a new code", then "Send code").
  - `back` (change number) and `cancel` (`cancelSignIn`).
  - Errors are the controller's own messages. A validation failure sends nothing.
  - Failures are logged with structured fields: operation `sign_in`, stage, run ID, elapsed time,
    error class. Never a phone number or code.
- `apps/web/src/signin/useMapsSignIn.ts`: `useSyncExternalStore` over `MapsSignIn`, returning an
  `OtpSignInModel` whose form handlers call `preventDefault`.
- `apps/web/src/Account.tsx` keeps the status line, Sign in/Sign out, Check account, Retry sign out
  and the controller notices. Sign in opens `<SignInSheet>` from `@labouffe/ui`. The inline form,
  the `<select>`, the local `phone`, `otp`, `sent` and `choices` state and their copy are deleted.
- `apps/web/src/main.tsx` imports `@labouffe/ui/labouffe-ui.css` once.
- `apps/web/src/style.css`: every global element rule (`button`, `input`, `header`, `main`,
  `aside`, `nav`, `h1`, `h2`, `p`, focus rings) becomes `:where(.app) …`. Specificity is
  unchanged, so `.app` content looks the same, and the portaled sheet is outside `.app`. `:root`,
  `*` and `body` stay global.
- Narrow viewports: the form leaves the 64px header for a full-screen sheet, so it no longer
  overflows. The header keeps only the status and one button.

## Tests at the right layer (after mapping existing coverage, CP-018)

| Behaviour | Existing coverage | Action |
| --- | --- | --- |
| Controller protocol: CSRF, stale choice, 409 limit | `tests/map/session-controller.test.mjs` | Keep unchanged |
| Sign-in state machine: validation, otp then login, limit then replace, resend renews the binding, cancel, back, errors, no phone in logs | None | New `tests/map/maps-sign-in.test.mjs` with a fake port |
| Rendered journey: OTP, session replacement, resend, cancel then retry sign-out | `tests/e2e/maps-session/lifecycle.spec.ts` (mocked transport) | Change selectors to the shared form's labels. Add a narrow-viewport assertion that the phone field, code field and buttons stay inside the viewport. It runs across the existing desktop and emulated mobile projects. |
| Live sign-in helper | `tests/e2e/maps-live/fixtures.ts`, plus the mask selectors in `lifecycle.spec.ts` | Change selectors only. A live run is not part of this phase. |
| Shared view | Package tests (`SignInSheet`, `AuthForm` and the primitive tests) in FoodDeliveryAppUI | Owned by Phase 1 |
