# Handover, 22 December 2026, about 21:45 IST

Phases 1 and 2 are finished, and so is P6.5. Hosted checks take 157 s instead of 663 s, with the same tests. Nothing of this plan is running.
Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file and the [phase 2 lessons](Phase2_FastChecks/mistakes_and_improvements.md).

Everything is on `main`. The worktrees `.claude/worktrees/faster-pipeline` and `.claude/worktrees/faster-pipeline-p23` hold nothing that `main` lacks.

**Ask the user before starting phases 3 to 7.** Ready: P3.3, P5.2 and P6.1 (all Sonnet).

## Notes for the next packages

- **P6.5:** done and ticked. Six `p14_phase1` defects that need `target.json` are left to P6.7.
- **P3.3 (Sonnet), then P3.5 (Opus).** Notes from the P3.2 review:
  - a pin without `_INPUTS` means "build", because the commits behind today's pins may lack a matching recipe;
  - P3.5 must replace `RecipeMatchesWorkflow` and the builder check in `PushAction` (`tests/deploy/test_image_inputs.py`), and the `file: deploy/...` checks in `test_registry.py`;
  - the gateway job checks this repository out in a subfolder, and registry login stays in the calling job;
  - `.github/actions/push-image` has never run on GitHub.
- `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.

## Rules and permissions that matter here

- **The vulnerability scan is on hold** (user). Leave it as it is. `ship.py` still starts it, it fails, and that blocks nothing.
- GitHub refuses private runs for billing (D1), so a hosted run needs the repository public. Ask the user before each window: no message giving standing permission was found, and
  the ship skill asks for a confirmation each time. Scan for secrets first, keep the window short, confirm it is private again, and report the times.
- For hosted checks without a ship: `python3 scripts/deploy/ship_public.py --user-confirmed --checks 2`, in the main checkout. It opens the window, runs `foundation-checks`
  twice and closes it.
- D2 (refresh age) is unanswered; 7 days is used as one setting in `config/deploy/images.json`.
- The session "UI/UX: Liquid Glass Maps phase 2" works on the same `main` and ships from it. Message it and wait for its answer before a push, ship, deploy or public window.
- Do not touch these in the main checkout; they belong to others: `execution/maps-priority/p14-t020-oracle/Phase4_InFlightWrite/checklist.md`,
  `MapsService-workspace.code-workspace`, `scripts/performance/compare_runs.py`.
- Run the address check (`scripts/deploy/validate_plan.py`) in the main checkout; it refuses to run in a worktree.

## Open question

The test "every endpoint of the adopted mix" failed once in a full local run, then passed alone, in its shard and in every hosted run since. The cause is unknown.
