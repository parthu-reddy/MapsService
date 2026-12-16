# Phase 2 checklist

- [x] `sign-in`: ten sessions valid; receipt `evidence/P14/P14-T005/load-users/20261216T024100Z-sign-in.json` (passed).
  Deviation from the plan: the plan expected four new sign-ins and six reused sessions, but the six T005 sessions had
  passed their idle expiry, so all ten users signed in fresh (20 sign-in tokens from the one loopback client, inside
  the gateway's 30 per client per hour).
- [x] `approve`: ten approved editor actors, 0 conflicts; receipt `evidence/P14/P14-T005/load-users/20261216T024109Z-approve.json`.
- [x] `cleanup`: ok, 10 subjects, 0 rows remain across all 15 counts; receipt `evidence/P14/P14-T005/load-users/20261216T024126Z-cleanup.json`.
