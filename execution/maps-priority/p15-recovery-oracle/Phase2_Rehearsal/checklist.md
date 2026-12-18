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
