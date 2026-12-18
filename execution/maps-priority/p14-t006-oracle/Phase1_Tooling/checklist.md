# Phase 1 checklist

- [x] DECISIONS T1–T12 written from measured evidence: P14-T005 run, P14-T004 E14, gateway `application-maps.yml`
  at 19826b6.
- [x] Phase3_StepStress/validation.md written with every bound fixed, before any run (CP-117).
- [x] Generator profile `p14-t006`, `schedule()`, `validSteps`, `row.step`.
- [x] Shared `run_stage` side arguments with `{label}`.
- [x] `stress_guard.py`.
- [x] Controller procedure P14-T006, `step_plan`, `offer_schedule`, `guard_facts`, stepped assertions.
- [x] `record.py`, with all 15 gates and the safety-stop path.
- [x] `test_p14_t006_record.py` (26 tests, gate tests strengthened after the first defect run) and `test_p14_t006_oracle.py` (11 tests) pass.
- [x] The three P14-T006 node tests pass. First-second lag at 1,350 s was 3.1 ms on the Mac.
- [x] Planted defects killed: `p14_t006.json` 17/17 and `p14_t006_record.json` 18/18 (run 20261217T134634Z, evidence/P14/P14-T006/mutations/).
  - First runs (20261217T085824Z):
    - The recorder spec killed 15 of 19. `workload_mix_unchecked`, `write_quota_unchecked` and `cleanup_count_unchecked`
      survived because their gate tests did not plant exactly that defect; each now has a test.
    - `window_offers_unchecked` could never be killed: `rows_pass` already refuses any missing or repeated offer, so
      the check was redundant. It was removed from the gate, and the entry was dropped.
    - The tooling spec crashed: a mutant that let the refusal test accept a stage ran it for its full 1,350 s, past
      mutate's 1,200 s limit. Each refusal case now carries a 2 s abort signal, and each P14-T006 node test a timeout.
- [x] `ci.py` `performance` and `performance-node` commands pass in the worktree: 191 Python tests (69 s) and 32 node tests (155 s, budget 300 s). `repository_guard.py` passes.
- [ ] Committed on `claude/p14-t006-prep-6f969e`. Merge to main after the P14-T007 soak is recorded.
