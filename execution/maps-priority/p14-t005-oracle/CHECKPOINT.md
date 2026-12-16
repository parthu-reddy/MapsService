# P14-T005 checkpoint — 15 December 2026

Phases 1–4 are complete; only the push remains. **Phase 1 is complete.** Commit 173438ebb (code, coverage manifest and plan) was shipped with pins
afed52329; staging deploy 20261214T030420Z. `stack.py verify` is green, with all six `private:*` checks passing.
Coverage release `ae97d9b4-0c04-563a-80b4-0577c8c7e061` (425 cells, admitted) is loaded. The P15-T007 and P15-T002
receipts are refreshed (CP-107). Ledger unchanged at 484/507. Lessons are in
`Phase1_PrivateAreas/mistakes_and_improvements.md` (new pitfall CP-113).

**Phase 2 is complete.** `scripts/performance/load_users.py sign-in|approve|smoke|cleanup`
works on six seeded Dev customers (D13–D17). Smoke 20261214T034410Z passed on staging and cleaned up to 0. The six
load users stay approved editors with no resources, and their sessions are on the VM for Phase 3. Lessons are in
`Phase2_LoadUsers/mistakes_and_improvements.md`.

**Phase 3 is complete** (committed with the generator, D18–D22).

**Phase 4 is complete.** Rated run **20261215T104510Z** passed all 15 assertions (D24) and is recorded:
`record.py 20261215T104510Z` re-derived it from the 402,600 raw rows (D25) and wrote
`evidence/P14/P14-T005/rated-load-histograms.json` and `manifest.json` (audited). Ledger **485/507**; `execution/STATE.json`,
OG28 checklist and validation, PROGRESS updated. Recorder: 20 tests, 18 planted defects killed
(`evidence/P14/P14-T005/mutations/phase4-record/`). Lessons in `Phase4_RatedRun/mistakes_and_improvements.md`
(CP-117, CP-118). Raw rows stay git-ignored under `evidence/P14/P14-T005/generator-runs/20261215T104510Z/`; the
manifest's committed artifacts are everything there except `*-responses.jsonl.gz`, so a commit must force-add them as
P13-T011 did. Fixes on the way, all on main: ApiGateway `19826b6` (PR #10, pinned in `1d6024e0f`); `62ce37dd1`
(CP-116); `fd54ca049` (CPU caps, gzip pass-through); `d6bd2ba20` (D23) and `a2e4f56a5` (D24), **not pushed**.

Next, in order:
1. On the user's word, commit the recording to main (only this work's files; COMMON-PITFALLS.md holds other sessions'
   hunks, so stage only CP-117/CP-118).
2. Push main through the public/private cycle when the user approves it (memory actions-billing-public-toggle).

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
