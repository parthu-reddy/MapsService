# Handover, 22 December 2026, about 21:20 IST

Phase 1 is finished. Phase 2 is built, reviewed, merged and pushed; only two passing hosted runs in a row are left (the first pair had one failure, from a flaky test that is now fixed; see its checklist). No ship is in progress.
Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file.

## Where everything is

Everything is on `main` and pushed. The worktrees `.claude/worktrees/faster-pipeline` and `.claude/worktrees/faster-pipeline-p23` hold nothing that `main` lacks.

## Finish phase 2 (P2.7)

1. Ask the user to approve one public window. Then run, in the main checkout, `python3 scripts/deploy/ship_public.py --user-confirmed --checks 2`. It opens the repository, starts
   `foundation-checks` twice on the tip of `main`, and closes it when both end, after 20 minutes at most. Tell the UI/UX session before and after; it holds its pushes until then.
2. Confirm that the repository is private, and report the times it was public.
3. Judge both runs: `python3 scripts/testing/pipeline_checks.py phase2 --run A --run B --node-modules /Users/parthureddy/Documents/MapsService.nosync/apps/web/node_modules`. Targets: same tests, no new skips, 4 minutes or less each.
4. Tick P2.7, and write `mistakes_and_improvements.md`.

## After phase 2

- **P6.5:** reviewed and accepted with fixes. Old and new runner agree on the 135 Python defects of the seven split-test specs. The new runner is still going through the
  other specs. The six `p14_phase1` defects that need `target.json` are left to P6.7.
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
- D2 (refresh age) is unanswered; 7 days is used as one setting in `config/deploy/images.json`.
- Another session, "Maps UI/UX improvement plan", works on the same `main`. Message it and wait for its answer before a push, ship or deploy. It has been told that the
  baseline ship is finished.
- Do not touch these in the main checkout; they belong to others: `execution/maps-priority/p14-t020-oracle/Phase4_InFlightWrite/checklist.md`,
  `MapsService-workspace.code-workspace`, `scripts/performance/compare_runs.py`.
- Run the address check (`scripts/deploy/validate_plan.py`) in the main checkout; it refuses to run in a worktree.

## Open question

The test "every endpoint of the adopted mix" failed once in a full local run, then passed alone, in its shard and in the hosted run. The cause is unknown.
