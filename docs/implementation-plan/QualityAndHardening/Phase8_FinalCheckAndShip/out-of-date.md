# Recorded checks that this plan outdates

Made by `tools/outdated_since.py 2c3823209` on 29 December 2026. These acceptance checks were recorded with files that this
plan changed, so their passes no longer speak for the present code. The receipts and `CURRENT-LEDGER.json` are unchanged: a
pass is taken back or renewed only by a recorded run. The unit, contract and race tests of the changed files pass; the
recorded procedures, most of which need Docker and the Java services, were not run again. Which to run again is the
user's choice.

- P05-T001: `internal/roads/editor.go`
- P05-T002: `internal/roads/editor.go`
- P05-T003: `internal/roads/editor.go`
- P05-T010: `internal/roads/editor.go`
- P05-T011: `internal/roads/editor.go`
- P05-T012: `internal/roads/editor.go`
- P05-T014: `internal/roads/editor.go`
- P05-T015: `internal/roads/editor.go`
- P05-T017: `internal/roads/editor.go`
- P05-T018: `internal/roads/editor.go`
- P05-T019: `internal/roads/editor.go`
- P05-T020: `internal/roads/editor.go`
- P05-T021: `internal/roads/editor.go`
- P05-T022: `internal/identity/fixture_credential_test.go`
- P05-T025: `internal/roads/editor.go`
- P05-T026: `internal/roads/editor.go`
- P05-T028: `internal/identity/java_relay.go`
- P07-T034: `internal/relations/private.go`
- P10-T023: `internal/identity/fixture_credential_test.go`
- P10-T043: `internal/graphupgrade/engine_controls_native_integration_test.go`, `internal/graphupgrade/engine_native_integration_test.go`, `internal/graphupgrade/native.go`, `internal/graphupgrade/worker.go`, `internal/routingcontrols/compiler.go`, `internal/routingcontrols/store.go`
- P12-T030: `internal/identity/java_relay.go`
- P13-T025: `internal/identity/java_relay.go`, `internal/publicmaps/retained_test.go`, `internal/releases/store.go`
- P13-T028: `internal/catalogue/bundle.go`, `internal/catalogue/store.go`, `internal/identity/java_relay.go`, `internal/releases/authority.go`, `internal/releases/manifest.go`
- P15-T002: `scripts/security/supply_chain.py`
- P15-T003: `internal/identity/fixture_credential_test.go`
- P15-T005: `internal/relations/private.go`, `internal/savedroutes/write_http.go`, `internal/identity/fixture_credential_test.go`
- P15-T024: `internal/delivery/jobs.go`, `internal/identity/java_relay.go`, `internal/machinecredentials/lifecycle.go`
- XC-T010: `internal/identity/fixture_credential_test.go`
- XC-T011: `internal/areas/editor.go`, `internal/areas/saved_http.go`, `internal/identity/java_relay.go`
- XC-T013: `internal/identity/fixture_credential_test.go`
- XC-T021: `internal/roads/editor.go`

215 recorded checks, 100 valid today, 31 outdated since 2c3823209.
