# Phase 1 — tooling (done 17 Dec 2026, no VM contact)

Build every step the live phases run, so that no live step is improvised (DECISIONS B1-B5):

- `scripts/recovery/staging_restore.py`: restore in place, journal aside/back, edge stop/fenced/normal, scopes,
  incident, probe and events. One receipt per step under `evidence/P15/recovery-oracle/RUN/`.
- `scripts/recovery/drill_vm.py`: the VM-side seed, revoke and matrix, reusing `load_users_vm`.
- `record.py` and `bounds.json`: the recorder for P15-T031/XC-T020 (and P15-T011's data/ACL part), frozen bounds.
- `scripts/deploy/edge_drill.py`: P15-T020's public probes and judges.
- Tests in `tests/deploy/` (so `make deploy-test` runs them), planted defects in `tests/deploy/mutations/p15_recovery.json`.

Reused, not duplicated: `load_users_vm` (sign-in, HTTPS client, `emit`), `load_users.checked_output` and `vm_config`,
`remote.run/send_bytes`, `stack.COMPOSE/BACKUPS/PROJECT`, `stack.py backup --local`, `operate.VERSION_SQL`, and
`mutate.py`. P14-T006's `stress_guard.py` (branch `claude/p14-t017-t018-prep-d24d3d`) watches load runs, which these
drills are not; the restore instead refuses while a load container exists.
