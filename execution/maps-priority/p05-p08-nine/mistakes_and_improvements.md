# Batch maps-p05-p08-nine: mistakes and improvements

Written after `--finish` reported `complete` (see `finish.json`). Every entry is from an
observed run listed in `first-failure.json` or `first-failure-later.json`.

## Mistakes

1. **Unknown-ID ETag (P05-T023).** The unknown-ID PUT sent an If-Match naming the real area,
   so the request was refused as malformed (400) before any lookup. The probe must differ from
   the real request only in the ID.
2. **Probe matched echoed input (P05-T030).** The catalogue pattern matched the request path
   inside a Gateway 404 body. Diagnosed by adding a short body excerpt, not by guessing (CP-053).
3. **Timer longer than the harness (P05-T029/P08-T036).** The real 5-minute idle expiry
   cannot fit the 240 s global bound, and the test was silently skipped (CP-052).
4. **Assumed UI flow (P08-T036).** The test expected a clickable Save after expiry and an
   automatic resume after re-authentication. The product withholds save controls and resumes
   through "Check saved area access". Read the rendering condition before writing the step.
5. **Assumed lock order (P05-T031).** A post-commit read in a separate transaction was
   treated as ordered behind a queued revoke (CP-051).
6. **Sticky notice tried before reading its consumer.** Keeping the account-change message
   visible would have blocked `reopen()`, which refuses while any message is set. Reverted
   before it reached a run.

## Defects found and fixed

- An unsaved user-authored area draft survived expiry, and a different account signing in
  from another tab could save it. Fixed with `account_changed`; shown red live.
- The expiry notice was erased by the next poll. Fixed in the controller; shown red live
  (run 20261117T082326) and by unit mutations (`red-checks.json`).

## Unexplained

- One 401 on editor A's first API create in `beforeAll` (run 20261117T083233). The diagnostics
  retained only identity entries and proxy 502s. A single selective retry passed unchanged.
  Cause unknown; recorded rather than explained away.

## Improvements kept

- `--budget-seconds` for live runs, capped at 1200, with the default unchanged.
- A session-controller unit test covering notice persistence and account change, extending
  the existing suite rather than adding a new one.
