# P14-T005 checkpoint — 15 December 2026

Unfinished. **Phase 1 is complete.** Commit 173438ebb (code, coverage manifest and plan) was shipped with pins
afed52329; staging deploy 20261214T030420Z. `stack.py verify` is green, with all six `private:*` checks passing.
Coverage release `ae97d9b4-0c04-563a-80b4-0577c8c7e061` (425 cells, admitted) is loaded. The P15-T007 and P15-T002
receipts are refreshed (CP-107). Ledger unchanged at 484/507. Lessons are in
`Phase1_PrivateAreas/mistakes_and_improvements.md` (new pitfall CP-113).

**Phase 2 is complete.** `scripts/performance/load_users.py sign-in|approve|smoke|cleanup`
works on six seeded Dev customers (D13–D17). Smoke 20261214T034410Z passed on staging and cleaned up to 0. The six
load users stay approved editors with no resources, and their sessions are on the VM for Phase 3. Lessons are in
`Phase2_LoadUsers/mistakes_and_improvements.md`.

**Phase 3 is complete** (committed with the generator, D18–D22).

**Phase 4: the rated run passed; recording is next.** Rated run **20261215T104510Z** passed all 15 assertions
(D24): 402,600 offers, all sent and correct, 25 actors, cleanup 0, per-endpoint p95/p99 in D24. Its raw rows,
shard summaries, samples and `report.json` are under `evidence/P14/P14-T005/generator-runs/20261215T104510Z/`
(git-ignored). Bounded run 20261215T101708Z also passed. Fixes on the way, all on main and pushed unless noted:
- ApiGateway `19826b6` (PR #10): upstream pool 512 per backend; pinned in MapsService `1d6024e0f`.
- `62ce37dd1`: lifecycle test waits on an event (CP-116).
- `fd54ca049`: public 2 CPU, proxy 1 CPU; the tile service passes Martin's stored gzip through. Images `4fcd34abb`,
  staging deploy 20261215T100538Z.
- `d6bd2ba20` (D23) and `a2e4f56a5` (D24): generator reads tiles in gzip from city viewports at z10–14; stages run
  detached on the VM and `p14_oracle.py --resume RUN_ID` finishes a cut-off run. **Not pushed**: git transport to the
  private repo is refused for billing, so pushing needs the public/private cycle (memory actions-billing-public-toggle).

Next, in order:
1. Write `execution/maps-priority/p14-t005-oracle/record.py <run> [--check]`, modelled on
   `execution/maps-priority/p13-t011-oracle/record.py`. It must satisfy `Phase4_RatedRun/validation.md`: rows equal
   offered per endpoint, every row correct, percentiles re-derived from rows (nearest rank, after the 30 s warm-up)
   equal the report's, budgets judged as stated (D24 maps each endpoint to `config/contracts/workloads.v1.json`;
   `immutable_tile_hit` is not measured on this path), warm-up recorded, ≥25 actors, geography spread (postal circles,
   search cities, route cities), cleanup 0, `engineering_only` false, and it refuses a bounded run. Also 4xx/429/5xx/
   timeouts per endpoint (ledger expected[0]). Writes `evidence/P14/P14-T005/rated-load-histograms.json` and
   `manifest.json` (audit with `review_maps_core.audit_manifest`), marks the ledger row
   (`execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json`, now 484/507, row status
   `environment_procedure_review_pending`), `execution/STATE.json`, and the OG28 checklist/validation entries the row
   names. Limitations: one 4-CPU VM, no edge cache, capacity_rated and production_ready false, run resumed after a
   lost controller connection. Add a test and planted defects for the recorder.
2. Update PROGRESS.md, then write `Phase4_RatedRun/mistakes_and_improvements.md` (lessons: measure container caps
   before blaming code; per-request re-encoding; generator realism (Accept-Encoding); stages must not depend on one ssh
   session; verify which population a target is defined on).
3. Push main through the public/private cycle when the user approves it.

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
