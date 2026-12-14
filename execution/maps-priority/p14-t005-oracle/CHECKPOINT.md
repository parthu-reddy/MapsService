# P14-T005 checkpoint — 14 December 2026

Unfinished. Phase 1 code and tests are done and verified locally and on the VM; coverage release
`ae97d9b4-0c04-563a-80b4-0577c8c7e061` is loaded on staging. Nothing committed or shipped yet: the commit waits for the
user. Ledger unchanged at 484/507.

Phase 1 next steps, in order: commit (user's go-ahead) → push → ship with `ship-to-staging` (nothing else pushed
meanwhile, CP-111) → `stack.py verify` green including `private:*` → `acceptance_batch.py --finish` and P15 refreshes
(CP-107) → `mistakes_and_improvements.md`.

Done:
- User decisions recorded (README).
- Endpoint contract mapped for all six operations, sign-in and quotas (summary in DECISIONS D2–D5).
- Staging state read:
  - edge private configs empty;
  - DB has no postal releases, no coverage, no actor authorities, no `areas_runtime` login;
  - existing runtime logins are `relay_runtime` and `martin_runtime`.
- Plan folder written: Phase1_PrivateAreas → Phase2_LoadUsers → Phase3_Generator → Phase4_RatedRun.

Next: Phase 1 in its checklist order, starting with `area_coverage.py build` and the validator change.

Open, for the user:
- On 14 Dec 2026 an ad-hoc env probe printed the `martin_runtime` DSN password into the session transcript.
  Recommended: rotate it (re-run the secret step so `stack.py` sets a new password). Not done.
- The Martin DSN uses `sslmode=require`, not `verify-full` (noted 3 Dec in staging-gated/CHECKPOINT.md).
  Fix it in Phase 1 alongside the areas DSN.
