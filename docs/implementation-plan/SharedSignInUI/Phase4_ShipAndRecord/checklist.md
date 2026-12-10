# Phase 4 checklist

- [x] FoodDeliveryAppUI commit `fee3743` pushed to `codex/maps-production-integration`. PR https://github.com/parthu-reddy/FoodDeliveryAppUI/pull/7 opened, with a top-level comment for the push. The PR reports no CI checks; the repository runs none on this branch.
- [x] The Maps pin names `fee3743c8db024053da13a53c839f2d8ca570814`; `git branch -r --contains` lists `origin/codex/maps-production-integration`.
- [x] The user approved on 10 December 2026: "PR you provided is merged, you can proceed and complete this work", then "test things properly and deploy".
- [x] Committed `8540b3ba8` to `main` and pushed. `ship.py --skip-publish` exited 0: no image changed, the web bundle is built by the deploy. Foundation-checks run 48522191188 passed on `8540b3ba8`; in it, `CHECKOUT_TOKEN` checked out FoodDeliveryAppUI, and `labouffe_ui.py build --source` on Linux produced the pinned digest `37b82f8d…`. The deploy's checks are all `ok`, including `web_assets`/`web_index`. Capabilities: postal, routing and search are available.
- [x] Live check on https://maps.labouffe.in/ (in-app browser, 10 December 2026):
  - "Sign in" lazily loads `Sheet-*.js`/`.css` and opens the "Sign in" dialog with labouffe's screen.
  - At 375px the phone field (x 109–325) and the send button (x 49–326) stay inside the viewport, with no horizontal overflow; at 1280×800 the layout is correct.
  - Only `maps-session/session` GETs were sent: no OTP request before submit.
  - Cancel closes the sheet and restores "Sign in".
- [x] `mistakes_and_improvements.md` recorded for Phases 1 to 3. CP-103 and CP-104 added to COMMON-PITFALLS.
- [x] PR #7 merged as `dadcacea7a7f0831e59ee04c5d0caa915cbc3ef7` (on `origin/main`). The merge also includes `1bb0a71`, which only adds `Input.test.tsx`. Re-pinned to `dadcace`; digest `37b82f8d…` (it differs from `beaaaf58…` only through the stamped `labouffeUiCommit`). Rebuilt, then `npm ci`; `check` verified.
- [x] On the final pin: `tests/map` 84/84; `tests/foundation` OK; `tests/deploy` 214 OK (2 skipped); web build; `tests/e2e` typecheck; `repository_guard`; validators phase1 (against the merged tree), phase2 and phase3 all pass.
- [x] UIRedesign gates: the user asked on 10 December 2026 to apply the gate patch. RandomDocuments `main` already held `5131cdd`, a fuller fix (the gates scan the package itself). The narrower patch was not applied and has been deleted. On the `Food Delivery.nosync/FoodDeliveryAppUI` checkout at merged `dadcace`, `validate_phase1` to `validate_phase4` pass (18/18, 15/15, 13/13, 13/13). `validate_phase5` 16/16, which includes labouffe's typecheck, lint and full test run.
- [x] The live check is now automated: `stack.py` `public_verify` has a `web_sign_in` check. It runs on every `deploy` and `verify`, so the manual browser check above need not be repeated. It requires that:
  - the served entry bundle lists the lazy `Sheet-*.js` and `Sheet-*.css` chunk;
  - the script serves as JavaScript, with `data-lb-ui` and "Send One-Time OTP";
  - the stylesheet serves as CSS, with `@scope([data-lb-ui])`.
  The fixture is shaped from the captured live bytes. Eight faults each fail only `web_sign_in`, and removing any one guard turns its test red. `stack.py verify` against https://maps.labouffe.in exits 0, with `web_sign_in` ok. The rendered behaviours are already automated in `maps_session` E2E: opening, 375px containment, no OTP before submit, cancel, and session replacement.
