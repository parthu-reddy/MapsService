# Phase 3 checklist

- [x] `shared_signin_ui.py phase3` written before the change. It first failed on "Maps renders the package sign-in" while the old form was in place.
- [x] `apps/web/src/signin/maps-sign-in.ts` (`MapsSignIn`, `SignInPort`) and `useMapsSignIn.ts`.
- [x] `tests/map/maps-sign-in.test.mjs`, 9 tests. Seven planted defects each failed their own test, on its own assertion: supersession, phone in the log, resend skipping the binding, the device dropped, phone validation, cancel not sent, `replace_session_id` lost.
- [x] `Account.tsx` renders the package `SignInSheet`, loaded lazily through `signin/Sheet.tsx`, which also imports the stylesheet. The inline form and its state are deleted. Main chunk +4 KB; the sheet is its own 146 KB chunk (47.5 KB gzip) and 23.6 KB of CSS, fetched on first open.
- [x] `style.css` element rules are scoped under `:where(.app)`. Maps' `.grid` was renamed `.map-grid`: it collided with the session-limit modal's `grid` close button (CP-104).
- [x] Controller error copy now matches the shared screen: "Resend the code and try again."
- [x] Updated `maps-session/lifecycle.spec.ts`, `maps-live/fixtures.ts` (the label constants `PHONE_LABEL` and `CODE_LABEL`) and the `maps-live/lifecycle.spec.ts` mask selectors. Added the 375px containment test.
- [x] The `session` and `private-projections` harness vite configs build with the package and its lazy chunk.
- [x] Phase 3 validator: all 11 checks pass. Six planted regressions each failed their own check: `.grid`, an unscoped `button`, `@keyframes spin`, form copy, a deep import, a protocol import.
- [x] Affected checks: `node --test tests/map/*.test.mjs` 84/84; `npm --prefix apps/web run build` 0 (vite now drops only motion's "use client" directive warnings); `tests/e2e` typecheck 0, after a locked `npm ci`; `repository_guard.py` passed; `tests/foundation` 100/100; `phase2` and `phase3` passed.
- [x] `maps_session.py`, all 5 projects: **passed 25/25** in `evidence/integration/java-identity/browser/20261210T065859.405544Z` (inputs unchanged during the run).
  - Earlier attempts, all retained:
    - Run 1 (`T065236`) passed 25/25 but was refused for `input_drift`: I edited sources mid-run.
    - Runs 2–5 (`T065432`, `T065500`, `T065701`, `T065816`) each stopped on one quick-tunnel navigation failure (`ERR_NAME_NOT_RESOLVED`, or a 15 s `page.goto` timeout) before any page loaded.
  - Fix: `maps_session.py` now waits, for at most 90 s, until the new tunnel origin serves the app with HTTP 200, and records the result as `quick-tunnel-origin-ready`.
  - On the final pin (`dadcace`), run `20261210T100627.717142Z` **passed 25/25**. Its probe waited 77 attempts over 77 s on `gaierror` (the tunnel name not yet in DNS), then served: the probe caught exactly the condition that failed runs 2–5.
- [x] Screenshots at desktop and emulated phone sizes: Playwright keeps them only on failure. Visual review was done by hand on https://maps.labouffe.in on 10 December 2026, at 375px and 1280×800. The layout parts are now automated: the 375px containment and typeface test in `maps_session`, and `web_sign_in` on every deploy.
