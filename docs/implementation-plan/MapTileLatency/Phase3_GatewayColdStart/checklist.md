# Phase 3 checklist

**Tile goal met without a change (22 December 2026)**, run `20261222T093741Z`; see `plan.md`. The steps below wait for the decision on a warm-up of
search and tiles in the deploy.

- [ ] Phase 1's tool is in the repository.
- [ ] Measure CPU per request in the local container with both settings. Save the numbers under this unit's evidence folder.
- [ ] Decide between A, or A and B, from those numbers. Write the reason into `plan.md`.
- [ ] Make the change with its test in `tests/deploy/` (`test_stack_configure.py` for A, `test_stack_rollout.py` for B).
- [ ] Plant the defects from [validation.md](validation.md) and see each test fail.
- [ ] Ask the user, then deploy and start a full run **without** the calibration, so the stack is cold.
- [ ] Run V2 on that run.
