# Phase 3 checklist

- [ ] Phase 1's tool is in the repository.
- [ ] Measure CPU per request in the local container with both settings. Save the numbers under this unit's evidence folder.
- [ ] Decide between A, or A and B, from those numbers. Write the reason into `plan.md`.
- [ ] Make the change with its test in `tests/deploy/` (`test_stack_configure.py` for A, `test_stack_rollout.py` for B).
- [ ] Plant the defects from [validation.md](validation.md) and see each test fail.
- [ ] Ask the user, then deploy and start a full run **without** the calibration, so the stack is cold.
- [ ] Run V2 on that run.
