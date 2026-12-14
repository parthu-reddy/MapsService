# P14-T005 checkpoint — 14 December 2026

Unfinished. **Phase 1 is complete.** Commit 173438ebb (code, coverage manifest and plan) was shipped with pins
afed52329; staging deploy 20261214T030420Z. `stack.py verify` is green, with all six `private:*` checks passing.
Coverage release `ae97d9b4-0c04-563a-80b4-0577c8c7e061` (425 cells, admitted) is loaded. The P15-T007 and P15-T002
receipts are refreshed (CP-107). Ledger unchanged at 484/507. Lessons are in
`Phase1_PrivateAreas/mistakes_and_improvements.md` (new pitfall CP-113).

**Phase 2 is complete.** `scripts/performance/load_users.py sign-in|approve|smoke|cleanup`
works on six seeded Dev customers (D13–D17). Smoke 20261214T034410Z passed on staging and cleaned up to 0. The six
load users stay approved editors with no resources, and their sessions are on the VM for Phase 3. Lessons are in
`Phase2_LoadUsers/mistakes_and_improvements.md`.

**Phase 3 is implemented and verified; nothing is committed.** One generator with frozen P13/P14 profiles, the shared
`oracle_load.py`, the in-shard session keeper (`p14_keeper.py`) and the controller `p14_oracle.py` (D18–D22). Tests:
62 Python and 20 node, also green in a clean worktree, plus 21 planted defects killed. Four bounded 150 s live runs
found and fixed three generator defects: the body cap, setup against `AREA_BUSY`, and the keeper look-ahead. Cleanup
left 0 every time. At the full 220/s the service saturates (map 500s and timeouts, about half the offers unsent);
every completed 2xx answer was correct. Lessons are in `Phase3_Generator/mistakes_and_improvements.md` (new pitfall
CP-115).

Next: Phase 4 (Phase4_RatedRun). Before the 30-minute run, explain the map 500s and timeouts at the full rate, and
decide whether the tile set matches the workload's 200 logical tiles/s (D22).

Done:
- User decisions recorded (README).
- Endpoint contract mapped for all six operations, sign-in and quotas (summary in DECISIONS D2–D5).
- Staging state read:
  - edge private configs empty;
  - DB has no postal releases, no coverage, no actor authorities, no `areas_runtime` login;
  - existing runtime logins are `relay_runtime` and `martin_runtime`.
- Plan folder written: Phase1_PrivateAreas → Phase2_LoadUsers → Phase3_Generator → Phase4_RatedRun.


Open, for the user:
- The `martin_runtime` DSN password that an ad-hoc probe printed on 14 Dec 2026 was rotated the same day at the
  user's request, with the new `scripts/deploy/rotate_secret.py`. Vault went from version 1 to version 2
  (`evidence/deploy/oracle-staging/rotation/20261214T032351Z-rotate-maps-martin-password.json`). Deploy
  20261214T032804Z applied it, and the check shows the runtime copy matches version 2 (`20261214T032816Z-check-…`).
  Verify 20261214T033023Z is green, with every map/tile check passing through Martin on the new password.
  Resolved.
- The Martin DSN now uses `verify-full`, shipped in 173438ebb (resolved).
