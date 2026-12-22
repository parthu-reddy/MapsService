# Handover, 22 December 2026, about 19:45 IST

The user paused this work because the session's usage limit was nearly reached. Phase 1 is finished. Phase 2 is partly built. Nothing is running, and no ship is in progress.
Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file.

## Where everything is

| Branch | Worktree | Holds | State |
| --- | --- | --- | --- |
| `main` | the main checkout | phase 1 closed, P3.1, P3.2, P3.4, P5.1, P6.4, and this file | Shipped up to `525e7512f`. The commits after the pins commit `997693f45` are local, **not pushed** |
| `claude/faster-pipeline` | `.claude/worktrees/faster-pipeline` | P2.2 (`b214a38a9`), then P6.5 as the last commit | P2.2 is final. **P6.5 is unreviewed** |
| `claude/faster-pipeline-p23` | `.claude/worktrees/faster-pipeline-p23` | P2.2, P2.3 and P2.4 (`14b9190f1`), then P2.5 as the last commit | P2.3 and P2.4 are reviewed. **P2.5 is unreviewed** |

`main` has commits that neither branch has. Merge `main` into a branch before testing it.

## Finish phase 2, in this order

1. **Review P2.5** on `claude/faster-pipeline-p23`: `.github/workflows/foundation.yml`, `scripts/dev/verify_groups.py`, `pipeline_report.py`, `shared_signin_ui.py` and
   `tests/deploy/test_foundation_workflow.py`. Before it was stopped, its foundation (201), deploy (468) and maintenance (77) suites passed. Its run of the `quick` group in a
   clean copy was cut off, so repeat that. It gave no report, so check these yourself:
   - `verify` fails for a group that failed, was cancelled, was skipped, is empty or is missing;
   - every step of the old job still runs, and only `go` saves the Go cache;
   - each job has the tools whose absence makes tests **skip silently** (table in the phase 2 plan);
   - the report adds up all jobs, and still reads the old single-job runs.
   Plant a few defects of your own, then tick P2.5.
2. **Run the planted defects for the split tests:** the seven specs `tests/performance/mutations/p14_{phase3,phase4,t004,t006,t007,t017,t020}.json`. Only their file names were
   checked so far. They measure real time, so run them with nothing else beside them.
3. **P2.6 (Sonnet):** the phase 2 checks in `pipeline_checks.py` with planted defects, and each group run alone in a clean copy. The `go`, `web` and `performance` groups have never
   run for real; only their selection was tested, with stand-in commands.
4. **P2.7 (Opus):** merge to `main`, rerun the affected suites, push, and run `foundation-checks` on GitHub twice. Targets: same tests, no new skips, 4 minutes or less each time.
   Then rebind the four current receipts that pin `p14-load.test.mjs`, tick, and write `mistakes_and_improvements.md`.

The shards need no rebalancing before that: the old suite took 339 s hosted and 334 s locally, and the shards took 88, 88, 86 and 79 s locally.

## After phase 2

- **P6.5:** review `scripts/testing/mutate.py`, then compare the verdicts of all 41 specs with those of the old runner (P6.7). The foundation suite passed (210). Its builder gave no report.
- **P3.3 (Sonnet), then P3.5 (Opus).** Notes from the P3.2 review:
  - a pin without `_INPUTS` means "build", because the commits behind today's pins may lack a matching recipe;
  - P3.5 must replace `RecipeMatchesWorkflow` and the builder check in `PushAction` (`tests/deploy/test_image_inputs.py`), and the `file: deploy/...` checks in `test_registry.py`;
  - the gateway job checks this repository out in a subfolder, and registry login stays in the calling job;
  - `.github/actions/push-image` has never run on GitHub.
- `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.

## Rules and permissions that matter here

- **The vulnerability scan is on hold** (user). Leave it as it is. `ship.py` still starts it, it fails, and that blocks nothing.
- GitHub refuses private runs for billing (D1), so a hosted run needs the repository public. The user has given standing permission; scan for secrets first, keep the window
  short, confirm it is private again, and report the times. Claude Code's auto mode may still block the command: then ask the user, and do not work around it.
- `ship_public.py` opens the window only around a full ship. The two runs in P2.7 deploy nothing, so they need their own bounded way to open and close it.
- D2 (refresh age) is unanswered; 7 days is used as one setting in `config/deploy/images.json`.
- Another session, "Maps UI/UX improvement plan", works on the same `main`. Message it and wait for its answer before a push, ship or deploy. It has been told that the
  baseline ship is finished.
- Do not touch these in the main checkout; they belong to others: `execution/maps-priority/p14-t020-oracle/Phase4_InFlightWrite/checklist.md`,
  `MapsService-workspace.code-workspace`, `scripts/performance/compare_runs.py`.
- Run the address check (`scripts/deploy/validate_plan.py`) in the main checkout; it refuses to run in a worktree.

## Open question

The test "every endpoint of the adopted mix" failed once in a full local run, then passed alone, in its shard and in the hosted run. The cause is unknown.
