# Phase 2 (load users): mistakes and improvements

Written 14 December 2026, after the live smoke passed on staging. Every item below was observed in this phase.

## Mistakes

1. **A hand-written cleanup list missed a table.** The first list came from reading the area and metadata migrations.
   The first live smoke (`evidence/P14/P14-T005/load-users/20261214T034320Z-smoke.json`) refused to delete: the
   foreign-key closure read from `pg_constraint` also holds `spatial.delivery_jobs` (resource export jobs). The
   guard did its job. Nothing was deleted from the wrong place, and the 18 rows that smoke made stayed until
   `cleanup` ran with the table added (`20261214T034358Z-cleanup.json`, 0 left in all 14 tables). Lesson: when a
   delete list must be complete, derive the set from the catalogue on every run and refuse on a difference
   (D16). Reading the migrations by hand is not enough.
2. **The driver evaluated a payload whose bodies it had already removed.** `main` popped `bodies` from the VM payload
   (so no body reaches evidence) and then passed the payload to `evaluate_smoke`, which read the bodies from it. Every
   reply that the browser's validators accepted still failed `browser_accepts_every_reply`. The unit tests built the
   payload with the bodies still inside, so they never exercised `main`'s own plumbing. The fix passes the bodies
   explicitly. `test_main_evaluates_the_bodies_the_vm_returned` runs `main` end to end with the VM call stubbed. Its
   planted defect, `main_evaluates_popped_payload`, is killed.
3. **A receipt field overwrote the VM's per-user rows.** `payload.update(users=USERS)` replaced the VM's `users` list
   (checks, statuses, timings) with the bare user numbers in the passing smoke receipt `20261214T034410Z-smoke.json`.
   The assertions were already computed, so the verdict stood, but the receipt lost its per-user detail. Renamed to
   `load_users`. The same test checks that the rows reach the receipt (planted defect `receipt_overwrites_user_rows`).
4. **Two test inputs could not fail.** `uuid.UUID(int=1).upper()` is all digits, so the "uppercase UUID" literal case
   matched the lowercase pattern. An exact float comparison on a parsed nanosecond timestamp could never hold. Both
   were caught on the first run and replaced: a real uppercase UUID, and `assertAlmostEqual` against the epoch
   computed independently with `date -u -r`.

## Improvements kept

- `load_users_vm.cleanup` reads the foreign-key closure on every run and refuses on `schema_drift`, so a new child
  table can never leave rows behind silently.
- Sessions are reused while valid and refreshed through `/maps-session/activity` near the idle expiry. This spends no
  sign-in tokens; the gateway allows 30 per client per hour. A local budget refuses a 15th sign-in in an hour before
  the gateway would.
- `apps/web/src/map/relations.ts` (`checkAnalysis`) makes the browser's relations check importable. The smoke now runs
  the browser's own validators on all 36 live bodies (CP-095).
- Every VM output line passes `emit`, which replaces the line with `secret_in_output` if a phone number, cookie, CSRF
  token or subject is present. The driver checks again for phone numbers before parsing or writing a receipt.

## Applicable pitfalls

CP-095 (browser validators on live answers), CP-097 (bounded VM calls), CP-107 (no ship in this phase, so no receipt
went stale), CP-110 (the DummyData cross-check skips when the Food Delivery checkout is absent; the test reads no
ignored file), CP-111 (nothing pushed), CP-113 (mutation runs never overlapped another suite or a CI run), CP-114 (new: mistakes 1 and 2).
