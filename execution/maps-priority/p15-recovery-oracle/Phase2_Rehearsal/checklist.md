# Phase 2 checklist

- [ ] The soak session says the Maps VM is clear; `docker ps` on the VM shows no `maps.p13-oracle`/`maps.p14-oracle`
      container; `python3 scripts/deploy/stack.py verify` passes.
- [x] R7 (reuse of customers 489/490 and the Dev OTP lookup) confirmed by the user, 18 Dec 2026 (`INPUT-DECISIONS.md`).
- [x] Public paths read from the live `GET /api/v1/release/bootstrap` (through Cloudflare): one content-addressed style and
      one populated z14 tile. Written once into `bounds.json` `public_paths`, committed, before the run (dbcc79127,
      18 Dec 2026; read from the web bundle's release.json, since `/api/v1/release/bootstrap` names only a base).
- [ ] Phase 3 steps 1-19 run as a rehearsal RUN. Every receipt written; record `record.py RUN --check` output here.
- [ ] Measured: dump time, `database_restored_s`, time from the viewer's last activity to the Variant B matrix (K1),
      reconcile time per scope, Martin restart count, public probe statuses throughout.
- [ ] Any script fault fixed in Phase 1 tooling with a test and a killed mutant before Phase 3; frozen bounds unchanged
      except `public_paths`.

## Rehearsal 1 — RUN 20261218T100838Z (18 Dec 2026, 10:08–10:14 UTC): stopped at Variant B, tooling and product findings

The soak session declared the VM clear at 10:03 UTC. Rechecked before starting: no P13/P14 container, load 0.23,
`stack.py verify` run. Worktree-local `map:*` checks are false because this worktree lacks the web build; main's
00:21 verify passed them. The same comparison was kept before and after.

Steps run, each with its receipt under `evidence/P15/recovery-oracle/20261218T100838Z/`:
1. **`probe seed t0`:** ok. Both users signed in; the area was granted; the viewer read it.
2. **T0 dump** `maps-20261218T100848Z.dump`, then `restore-check` of that dump into scratch: 91 tables equal.
3. **`probe revoke t1`:** acknowledged; the viewer was refused afterwards. `incident` declared.
4. **`restore`:** all checks true. The database restored in 8.6 s, the edge was left stopped, and Martin did not
   restart.
5. **`journal aside`: FAILED.** The set-aside container ran in the edge image, which is distroless and has no shell.
   The receipt did not name the failed stage. My command then chained into `edge fenced variant-b` with `;`, so the edge
   started fenced with the intact journal. Variant B of this run is therefore not valid.
6. **`scopes variant-b`:** no scope opened. Every scope logged `journal_integrity`, not `journal_coverage`. That led
   to finding F9.
7. **`probe matrix variant-b`:** every protected probe answered 503 with no canary and no ETag; all three public paths
   answered 200; the pre-loss viewer session was still live (K1). The `code` field read null, because the probe read a
   top-level `code` but Maps errors are `{"error":{"code":...}}`.
8. **Back to normal:** `edge normal normal`. `load_users.py cleanup` deleted 1 area and left every owned table at 0.
   `verify` afterwards had only `map:release` false (the missing local web build).
   - The staging edge was fenced, so protected features answered 503, from 10:09:55 to 10:12:17 UTC.
   - After the return to normal, the restored stale grant was live until cleanup deleted the drill area at 10:12:18.
     It was drill data only.

Tooling fixed (Phase 1 rules: a test, a killed mutant; 29/29 killed in `mutations/20261218T-rehearsal-fixes`):
- The journal steps run in the database image (`test_journal_steps_run_in_an_image_with_a_shell`, mutant
  `journal_in_distroless_edge_image`).
- The probe reads `error.code` (`test_reduce_keeps_status_code_leak_and_validator_only`, mutant
  `probe_reads_top_level_code`).
- Every receipt now carries its `failed` stage names.
- Phase 3's live steps now start with `set -e`, and they `restore-check` the T0 dump before the drop.

**R11 (a) done, 18 Dec 2026 10:22 UTC:** the user chose to archive the four files. `journal retire` (new step, test
`test_retire_moves_only_unverifiable_genesis_files_and_keeps_them`, 31/31 mutants killed) moved exactly those 4 after an
idle-VM check; 51 files remain and all verify. **Next:** rehearsal 2 needs a fresh VM clearance; its Variant A is the
first read of the cleaned journal by the edge itself.

~~**Next:** rehearsal 2, after the user decides R11. Without it, Variant A cannot open on staging, and the rehearsal
could show only Variant B.~~

## Rehearsal 2: RUN 20261218T102357Z (18 Dec 2026, 10:23–10:31 UTC); every step ran, every reachable gate passed

The soak session cleared the VM at 10:23 UTC. The driver rechecked for load runs (0) and ran the Phase 3 live steps with
`set -e`; the only change was skipping the 900 s session wait. A failure would have put the edge back to normal; none
happened. Receipts are under `evidence/P15/recovery-oracle/20261218T102357Z/`.
`record.py --check` returned **failed**, which a rehearsal is expected to give: it skips the session wait.

| Gate | State | Observed |
|---|---|---|
| restore_in_place | pass | dump checksum verified; database restored in 8.4 s; edge left stopped; Martin restarts 0 → 0 |
| lost_security_update | pass | seed, dump `maps-20261218T102402Z.dump`, acknowledged revoke, incident, all in order; 1 acknowledged write lost; data-loss window 10.0 s |
| variant_b_stays_fenced | pass | held 61.6 s; all six protected probes 503 `RECOVERY_SECURITY_FENCED`, no canary, no ETag; three public paths 200; all four scopes `journal_coverage` only |
| variant_b_administrator_reapproval | blocked | not built (R4) |
| variant_a_reconciled | pass | all four scopes opened between 10:25:35.15 and 10:25:35.24, with no failures logged. Rehearsal 1's `journal_integrity` is gone, so the edge's own loader accepts the journal that R11 (a) cleaned. The pre-loss viewer gets 404 for the area and export; the owner gets 200. |
| variant_a_fresh_identities | pass | newly signed-in sessions see the same result |
| replay_idempotent | pass | revoke events: 1 after the first replay, still 1 after a second fenced start; every scope reopened |
| preloss_sessions_invalidated | fail (expected) | scopes reopened 83 s after the incident, less than the 900 s policy; the pre-loss viewer session was still authenticated but saw no protected data |
| rpo_rto | blocked | no adopted objectives (R1) |

Afterwards: `edge normal normal`. `stack.py verify` found only `map:release` false, because this worktree lacks the
local web build. `load_users.py cleanup` deleted 1 area and reported ok.

Recorder faults found and fixed (test + killed mutant; 33/33 in `mutations/20261218T-rehearsal-2`):
- **Reconciliation time was negative (−0.4 s).** It was measured from the edge's healthy instant, but every scope
  opened before `up --wait` returned.
  - Fix: the edge step now stamps `requested_at` before `up`, and the recorder measures from it (mutant
    `reconciliation_from_healthy_instant`).
  - This run's receipts lack the stamp and are not edited. Bound for this run: the scopes opened at most 1.3 s after
    `journal back` finished, and the start request came after that.
- **A failed gate still showed the pass reason.** Failed gates now read `not met: …` (mutant
  `failed_gate_reads_as_met`).

K1, measured again: the pre-loss viewer session was still alive in Variant B and in Variant A. On staging's data size, the
900 s wait is the only thing that makes the session gate pass. Phase 3 keeps that wait.

Phase 2 is done. Every remote script has run on staging and the tooling faults are fixed. The run of record (Phase 3)
waits on R1, R4, R5 and R6.
