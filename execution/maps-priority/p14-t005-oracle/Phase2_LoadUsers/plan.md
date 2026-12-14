# Phase 2 — load users

- `scripts/performance/load_users.py approve|sign-in|cleanup` works only on seeded Dev customers (D1 in README):
  - **approve** inserts `spatial.actor_authorities` rows (role editor, approved, active) for the subjects that
    `/api/v1/maps-session/session` reports after sign-in. The owner role does this on the VM.
  - **sign-in** runs bind → OTP → Dev OTP lookup → login → session CSRF for each user. It returns the cookie and CSRF
    that the generator needs, and it runs again before the 15-minute expiry (D5).
  - **cleanup** removes every row whose `resource_authorities.owner_subject` is one of the load users, children first,
    and proves the count is 0 afterwards. It refuses any subject that is not a load user.
- Phone numbers and session secrets are never written to evidence. Logs carry only hashed subjects.
- Each user gets a fresh `Idempotency-Key` per write and `If-Match` on updates.
