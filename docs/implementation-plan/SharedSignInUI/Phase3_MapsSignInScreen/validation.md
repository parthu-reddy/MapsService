# Phase 3 validation

```bash
python3 scripts/testing/shared_signin_ui.py phase3
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build
npm --prefix tests/e2e run typecheck
python3 scripts/e2e/maps_session.py
python3 scripts/dev/repository_guard.py
```

`shared_signin_ui.py phase3` asserts:

- No `apps/web/src` file imports a labouffe protocol module (`authApi`, `tokenStore`, `authFetch`,
  zodios, `useOtpLogin`, `axiosFetchAdapter`, `sessionKeepAlive`).
- `@labouffe/ui` is imported only by its entry and its stylesheet, never by a deep path. A Maps file
  renders `<SignInSheet>` from it.
- No Maps source renders its own phone or one-time-code field (`autoComplete` `tel-national` or
  `one-time-code`). No Maps source carries sign-in copy, the package's or the old form's ("Session
  to sign out", "Request a new code").
- No class in the package stylesheet collides with a class used or styled by Maps, and no custom
  property collides.
- The package preflight sits inside `@scope ([data-lb-ui])`. No document-level element reset comes
  before it.
- Every element selector in `apps/web/src/style.css` is under `:where(.app)`, except `:root`, `*`,
  `body` and `html`.

Seen failing first: before the change, it reports the missing sheet, the old form's own fields and
copy, and the unscoped element rules.

`tests/map/maps-sign-in.test.mjs`: each guard is mutated and the run must fail on that guard's
assertion (CP-066). The mutations are:

- skip the phone-length check
- drop `replace_session_id`
- make resend skip `beginSignIn`
- log the phone number

The E2E (`maps_session.py`, owned mocked transport, every configured project including the
emulated Pixel 7 and iPhone 13):

- the session-replacement journey through the shared modal (the `replace_session_id` body is
  asserted)
- resend renewing an expired binding
- cancel followed by retry sign-out
- logout across tabs
- the narrow-viewport containment check: the bounding boxes of the phone field, code field and
  submit button lie within the viewport width

The first failure and any retry are kept separately.
