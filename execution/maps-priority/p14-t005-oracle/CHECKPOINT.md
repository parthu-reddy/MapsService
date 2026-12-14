# P14-T005 checkpoint — 14 December 2026

Unfinished. **Phase 1 is complete.** Commit 173438ebb (code, coverage manifest and plan) was shipped with pins
afed52329; staging deploy 20261214T030420Z. `stack.py verify` is green, with all six `private:*` checks passing.
Coverage release `ae97d9b4-0c04-563a-80b4-0577c8c7e061` (425 cells, admitted) is loaded. The P15-T007 and P15-T002
receipts are refreshed (CP-107). Ledger unchanged at 484/507. Lessons are in
`Phase1_PrivateAreas/mistakes_and_improvements.md` (new pitfall CP-113).

Next: Phase 2 (Phase2_LoadUsers), in its checklist order.

Done:
- User decisions recorded (README).
- Endpoint contract mapped for all six operations, sign-in and quotas (summary in DECISIONS D2–D5).
- Staging state read:
  - edge private configs empty;
  - DB has no postal releases, no coverage, no actor authorities, no `areas_runtime` login;
  - existing runtime logins are `relay_runtime` and `martin_runtime`.
- Plan folder written: Phase1_PrivateAreas → Phase2_LoadUsers → Phase3_Generator → Phase4_RatedRun.


Open, for the user:
- On 14 Dec 2026 an ad-hoc env probe printed the `martin_runtime` DSN password into the session transcript.
  Recommended: rotate it (re-run the secret step so `stack.py` sets a new password). Not done.
- The Martin DSN now uses `verify-full`, shipped in 173438ebb (resolved).
