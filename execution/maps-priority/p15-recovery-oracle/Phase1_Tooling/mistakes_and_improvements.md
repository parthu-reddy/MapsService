# Phase 1 — mistakes and improvements (observed)

- **The restore first started the edge itself, fenced, with the journal still in place.** In Variant B that edge would
  have replayed the intact journal and opened every scope before the journal was set aside. Found while writing the
  recorder's step order, before any test. Fix: `restore` leaves the edge stopped, and `edge fenced` is a separate step
  after the journal choice. Guard: `test_the_edge_is_never_started_by_the_restore`, mutant `restore_starts_the_edge`.
- **The scope reader assumed JSON logs.** The edge logs through slog's default text handler. Caught by reading
  `cmd/maps-edge/main.go` before the first test. The reader now parses `key=value` fields after docker's timestamp,
  and it was tested against sample lines.
- **One recorded step name held two receipts.** `edge-fenced` was needed for both Variant B and Variant A, but the
  recorder refuses repeated steps. Edge, scope and event steps now carry a label.
- **Two planted defects survived the first mutation run.** Both were real test gaps (Phase 1 checklist). Prevention
  (CP-066): give each defect a case that differs from a correct answer only in the guarded field.
- **An expectation in my own test was wrong** (a 55 s data-loss window where the fixture gives 60 s). The recorder was
  right; the test was corrected.
- **The drill's sign-ins bypassed load_users' registry and budget.** `load_users.py cleanup` removes only the
  subjects in its registry, so the drill's area would have stayed on staging. Also, the drill's sign-ins would not have
  counted against the gateway's 30 per client per hour. Found while writing Phase 3's cleanup step. Fix: `drill_vm.signed_in`
  spends the shared budget and registers the subject. Guard: `test_drill_sign_ins_spend_the_shared_budget_and_join_the_cleanup_registry`,
  mutants `drill_skips_cleanup_registry` and `drill_ignores_sign_in_budget`.
