# Phase 2 checklist

Pitfalls applied: CP-095, CP-097, CP-107, CP-110, CP-111, CP-113 (detail in `mistakes_and_improvements.md`).

- [x] Find the seeded Dev customers' phone source in the DummyData generator; choose enough users for D4.
      Source: Food Delivery `Deployment/OracleDeployment/DummyData/generate_users_dummy_data.py` (customers
      i = 1..500, phone `800000` + i padded to 4, read at commit 7cd5bc2). Six users, customers 481–486: 20 writes a
      minute each at 2 writes/s (D13). `test_dummydata_generator_still_numbers_customers_this_way` re-reads the
      generator when the checkout is present.
- [x] `load_users.py` with unit tests: SQL shape, refusing a non-load subject, redaction, the re-sign-in schedule.
      `scripts/performance/load_users.py` (driver), `load_users_vm.py` (VM side), `web_private_check.mjs` (browser
      validators). `python3 -m unittest tests.performance.test_load_users`: 32 passed. Planted defects
      `tests/performance/mutations/p14_phase2.json`: 21 of 21 killed on their intended tests against the final source
      (`evidence/P14/P14-T005/mutations/phase2-final/mutations.json`), including the three that validation.md names:
      `cleanup_not_filtered_by_owner`, `phone_in_sign_in_steps` and `resign_after_expiry`. `repository_guard.py`
      passed, and `tsc --noEmit` in apps/web passed after the relations check moved to `map/relations.ts` (D17).
- [x] On the VM: approve, sign in, do one create/read/note/relations round, clean up to zero (an automated check, not by hand).
      14 Dec 2026, all through `load_users.py`, receipts in `evidence/P14/P14-T005/load-users/`:
      - `sign-in` 034247Z: 6/6 users through bind → otp → dev_otp → login → session, all 200; no SESSION_LIMIT.
      - `approve` 034304Z: 6 editor/approved/active rows, 0 conflicts.
      - first `smoke` 034320Z: every reply correct, but cleanup refused on `schema_drift` (`spatial.delivery_jobs`),
        and the driver mis-evaluated the browser verdicts (mistakes 1–2). Exit 1.
      - `cleanup` 034358Z: 18 resources deleted, 0 left in all 14 tables and 0 owned.
      - `smoke` 034410Z: **passed**. 6 users × (2 creates, read, update with If-Match, note + read, relations
        EDGE_NEIGHBOUR); the browser's validators accepted all 24 area, 6 metadata and 6 relations bodies; cleanup
        deleted 18 and left 0 everywhere. Exit 0.
      - `sign-in` 034624Z (idle refresh): the sessions from 034247Z had about 85 s of idle time left, inside the 120 s
        margin. All 6 were refreshed through `/maps-session/activity` back to 300 s, `reused: true`, with no bind, OTP
        or login steps and no sign-in tokens spent.
- [x] `mistakes_and_improvements.md` once the phase is done.
