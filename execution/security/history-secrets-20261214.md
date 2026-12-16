# Possible secrets in the MapsService history — 14 December 2026

`scripts/security/history_secrets.py` searched all 9031 file versions reachable from any branch or tag. It flagged 107 versions in 45 files. It records only the kind of match and where; no matched value is in this report. The values were **not reviewed**: the permission check refused reading them, and you chose to make the repository public anyway.

**Also known:** the old `martin_runtime` database password is in the history. It was rotated in `e37a554f1`, so it no longer works.

| Kind | Versions |
|---|---|
| Password, key or token set in code | 78 |
| Database address with a password | 27 |
| Load-test user phone number | 2 |

## By file

"In HEAD" means the current version of the file still contains a match; "history only" means only older versions do.

| File | Kind | Versions | First commit | In HEAD |
|---|---|---|---|---|
| `cmd/maps-db/main_test.go` | Database address with a password | 1 | `cc766568c` 2026-10-24 | yes |
| `cmd/maps-db/retention_test.go` | Database address with a password | 1 | `3a16cfdba` 2026-10-30 | yes |
| `cmd/maps-postal-graph/main_test.go` | Database address with a password | 1 | `cc766568c` 2026-10-24 | yes |
| `execution/maps-priority/batch-p05-nine/harness/stack.py.snapshot` | Database address with a password | 1 | `bee19c9d8` 2026-11-16 | yes |
| `execution/maps-priority/next-java-combined-runtime/startup-identity.log` | Password, key or token set in code | 1 | `69dbe498d` 2026-11-25 | yes |
| `execution/maps-priority/nine-resilience/logs/startup-identity-1.log` | Password, key or token set in code | 1 | `bf1b3d376` 2026-11-26 | yes |
| `execution/maps-priority/p05-completion/harness/stack.py.snapshot` | Database address with a password | 1 | `2b811eea9` 2026-11-17 | yes |
| `execution/maps-priority/p05-p03-nine/harness/stack.py.snapshot` | Database address with a password | 1 | `68ba3e1eb` 2026-11-17 | yes |
| `execution/maps-priority/p05-p08-nine/harness/stack.py.snapshot` | Database address with a password | 1 | `a2b43fe55` 2026-11-17 | yes |
| `execution/maps-priority/p10-t025/harness/stack.py.snapshot` | Database address with a password | 1 | `efa2dfe7c` 2026-11-17 | yes |
| `execution/maps-priority/p10-t025/harness/withdrawal-stack.py.snapshot` | Database address with a password | 1 | `4d2e89f17` 2026-11-17 | yes |
| `execution/maps-priority/pr-10-review/harness/stack.py.snapshot` | Database address with a password | 1 | `c6482dc3e` 2026-11-13 | yes |
| `execution/maps-priority/pr-12-review/harness/stack.py.snapshot` | Database address with a password | 1 | `97541c074` 2026-11-13 | yes |
| `execution/maps-priority/pr-22-review/harness/stack.py.snapshot` | Database address with a password | 1 | `eb6854822` 2026-11-17 | yes |
| `execution/maps-priority/pr-3-4-revalidation-20261111T134134.995653Z/stack.py.snapshot` | Database address with a password | 1 | `cec9c1d7d` 2026-11-11 | yes |
| `execution/maps-priority/pr-5-followup/diagnostic-harness-stack.py.snapshot` | Database address with a password | 1 | `30674b88f` 2026-11-12 | yes |
| `execution/maps-priority/pr-5-followup/live-harness-stack.py.snapshot` | Database address with a password | 1 | `30674b88f` 2026-11-12 | yes |
| `execution/maps-priority/pr-5-followup/overlay-harness-stack.py.snapshot` | Database address with a password | 1 | `30674b88f` 2026-11-12 | yes |
| `execution/maps-priority/pr-5-review/stack.py.snapshot` | Database address with a password | 1 | `?`  | yes |
| `internal/identity/controls_integration_test.go` | Password, key or token set in code | 3 | `cc766568c` 2026-10-24 | yes |
| `internal/identity/delivery_integration_test.go` | Password, key or token set in code | 8 | `cc766568c` 2026-10-24 | yes |
| `internal/identity/native_integration_test.go` | Password, key or token set in code | 1 | `cc766568c` 2026-10-24 | yes |
| `internal/identity/permissions_integration_test.go` | Password, key or token set in code | 1 | `cc766568c` 2026-10-24 | yes |
| `internal/identity/session_integration_test.go` | Password, key or token set in code | 1 | `cc766568c` 2026-10-24 | yes |
| `internal/platform/database/routing_test.go` | Database address with a password | 1 | `6d0d5fb13` 2026-11-10 | yes |
| `internal/platform/readiness/dependencies_test.go` | Database address with a password | 3 | `cc766568c` 2026-10-24 | yes |
| `internal/privateareas/config_test.go` | Database address with a password | 2 | `6d0d5fb13` 2026-11-10 | yes |
| `internal/releasepool/native_metadata_integration_test.go` | Password, key or token set in code | 2 | `177cae50e` 2026-11-15 | yes |
| `scripts/deploy/vault_secrets.sh` | Password, key or token set in code | 7 | `8ab63b112` 2026-12-02 | yes |
| `scripts/dev/local_routing_fixture.py` | Password, key or token set in code | 1 | `6d0d5fb13` 2026-11-10 | yes |
| `scripts/dev/private_areas_contract.py` | Password, key or token set in code | 2 | `6d0d5fb13` 2026-11-10 | yes |
| `scripts/e2e/session_recovery.py` | Password, key or token set in code | 4 | `cc766568c` 2026-10-24 | yes |
| `scripts/implementation/identity_fixture.py` | Password, key or token set in code | 2 | `cc766568c` 2026-10-24 | yes |
| `scripts/implementation/run_amd64_sql_probe.py` | Password, key or token set in code | 2 | `cc766568c` 2026-10-24 | yes |
| `scripts/technology/run_postgis_probe.py` | Password, key or token set in code | 3 | `cc766568c` 2026-10-24 | yes |
| `scripts/testing/java_relay.py` | Password, key or token set in code | 4 | `dd328bf3f` 2026-11-04 | yes |
| `scripts/testing/run_p13_t012.py` | Database address with a password | 2 | `1f5f93bc1` 2026-11-14 | history only |
| `tests/contract/test_source_intake.py` | Password, key or token set in code | 3 | `cc766568c` 2026-10-24 | yes |
| `tests/deploy/test_map_data.py` | Password, key or token set in code | 8 | `a718d28c3` 2026-12-03 | yes |
| `tests/deploy/test_private_features_check.py` | Database address with a password | 1 | `173438ebb` 2026-12-14 | yes |
| `tests/deploy/test_registry.py` | Password, key or token set in code | 10 | `1ba536d13` 2026-12-03 | yes |
| `tests/deploy/test_stack_rollout.py` | Password, key or token set in code | 8 | `8ab63b112` 2026-12-02 | history only |
| `tests/map/workflow_batch_procedures.test.mjs` | Password, key or token set in code | 2 | `d62db616e` 2026-11-11 | history only |
| `tests/map/workflows.test.mjs` | Database address with a password | 5 | `16bcd4bd0` 2026-11-11 | yes |
| `tests/performance/test_load_users.py` | Load-test user phone number | 2 | `ff243a073` 2026-12-14 | yes |

Full list with blob ids: `execution/security/history-secrets-20261214.json`. Rerun: `python3 scripts/security/history_secrets.py`.
