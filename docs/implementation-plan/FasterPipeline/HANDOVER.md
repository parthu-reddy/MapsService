# Handover, 23 December 2026

**Paused 23 December, 15:00.** Phases 1 to 5 and P6.1 to P6.6 are finished. Only P6.7 is open, on `claude/faster-pipeline-phase6-d22b10` (local, not pushed).

- **Five of the six phase 6 checks pass** on `5bebde24b`, among them `same_verdicts`: 982 verdicts unchanged, 142 new defects killed, six `p14_phase1` defects not run. Do not
  repeat that two-hour run. Its record is `verdicts-after.json` in `~/Library/Application Support/Claude/side-session-notes/local_8fa35cfc-a873-4ad1-ab30-1eaa162ccd77/pause-20261223/`
- **`preflight_quick` fails:** 101.4, 105.6, 107.5, 111.8 and 119.6 s, median 107.5 s, limit 75 s, on a Mac that other sessions also used. More files at a time do not solve it
  (4: 98.6 s, 6: 82.7 s, 8: 95.2 s and a foundation test failed). The tests must cost less; `prof/` in that folder shows where: 164 Python starts of `settle`, 106 rollouts, 936 git
  calls. That work was stopped before any change. The plan now records this
  as a missed target and moves on, because the user wants no more time spent on testing (23 December). Speed it up only if the user asks. The limit stays at 75 s.
- Then: lessons for phase 6, tick P6.7, merge with `main` (`5a925436b`, no overlapping file) and ask before a push.
- The user wants only the few main things tested (23 December). Run the affected tests once and nothing wider.

Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file and the lessons of [phase 2](Phase2_FastChecks/mistakes_and_improvements.md) and
[phase 3](Phase3_BuildOnlyWhatChanged/mistakes_and_improvements.md).

Staging runs pins commit `d9e817611` (phase 4's ship of `d95e89825`). The branches `claude/faster-pipeline`, `-p23` and `-p52` and their worktrees hold nothing that `main` lacks.

## What the user allowed

- "go ahead with phase 3, if needed take new session" (23 December). This covered P3.6 and P3.7 only.
- "yes, go ahead with P3.5, P5.2 and P6.1 too" (after P3.3). **Ask before any other package.**
- "go ahead with phase 5 in a new session" (23 December), for P5.3 to P5.7, and "Yes, six deploys" for its staging deploys; all are done.
- "go ahead with phase 4 in a new session" (23 December), for P4.1 to P4.6; "Yes, one window" for its experiment, used up; "Yes, stop it" for ships starting the scan.
- "Open and ship", for one public window and one ship; both are used up. Every ship needs a new yes.

## The first ship with everything

| | 22 December, baseline | `cc3bb479e` | `8080496b7` |
| --- | --- | --- | --- |
| Checks on GitHub | 663 s | 206 s | 174 s |
| Publish | 304 s | 300 s | 199 s (3 images, not 14) |
| Deploy | 368 s | 282 s | 280 s |
| `ship.py` | 1,375 s | 822 s | 698 s |
| Local preflight before it | none | none | 198 s on a busy Mac, about 80 s on a quiet one |

From the command to the end the last ship took 896 s, longer than the 822 s before it, because of that preflight. Public from 00:56:30 to 01:03:24 UTC, then confirmed private.

## Where the time is now

1. **Deploy.** 42 s with no change, 57 s for a Caddyfile change, 77 s for one image, 83 s for an app change, 121 s when everything restarts, against 238 to 280 s
   ([phase 5](Phase5_DeployOnlyWhatChanged/mistakes_and_improvements.md)).
2. **Preflight, 89 s on a quiet Mac.** The deploy tests run four files at a time since phase 5 (79 s). `foundation` is now the longest group (84 s).
3. **Cleanup, 94 s,** no longer holds up the ship: the deploy of `d95e89825` started 8 s after the pins, while cleanup still ran.

## How to split the work into sessions

The user's rule, relayed on 23 December: complete one whole phase in one session, and start a fresh session for the next phase. Switch in the middle of a phase only when the
session truly cannot continue, and then at a committed, clean point. Never switch during a ship, a public window or a running test.

## What remains in each phase

This list approves nothing. It is here so the user can approve a whole phase at once.

| Phase | Remaining | Can start | What it needs from the user besides approval |
| --- | --- | --- | --- |
| 1 to 5 | nothing | | |
| 6 Fewer failed ships | P6.2 `--plan` and early end; P6.3 `--status` and the measurement lock; P6.6 checks; P6.7 review | after phases 3 and 5 | |
| 7 Prove and hand over | P7.1 to P7.4, the whole phase | after phases 4, 5 and 6 | five ordinary ships |

Recommended order: 6, 7.

## Not proven yet

- The `gateway`, `mirror` and `join` jobs of the new publish workflow, and the 7-day refresh, have not run on GitHub. Since P3.6 their scripts, conditions and artifact names are tested here with
  stubs. The first publish after 29 December 23:40 UTC refreshes eight images and runs `gateway` and `join`; look at that run.
- `--rollback` works for `app`, `tools`, `public` and `release`; it refuses the other images until each has been built once more. It was tried for `public` on 23 December.
- A rotated Vault value restarting only its readers is tested in the sandbox, not on staging.

## Notes for the next packages

- **P6.7:** the Go specs are `internal/**/*_mutations.json` and `proxy/**/*_mutations.json`, easy to miss when listing `tests/`. Six `p14_phase1` defects need `target.json` and
  were not run; read what they do first, because they may contact the staging server.
- A Python test removed with its code needs an entry under `replaced` in `Phase2_FastChecks/tests-before.json`, or `same_tests` fails.
- Small improvement not started: print a failed Python test's message in the hosted log. Today it names only the test.
- `pipeline_checks.py` refuses ship receipts from before P6.1, because they have no `preflight` stage.
- `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.

## Rules and permissions that matter here

- **The vulnerability scan is on hold** (user). Do no scan work and start no scan. Ships no longer start it (user, 23 December): in a public repository it would really run and
  others could read its report. The workflow and `scripts/security` stay as they are.
- **The repository stays public until this plan and LiquidGlassMapsUX are finished** (user, 23 December; the rule is in `AGENTS.md`). Ask for no public window, do not make it
  private and do not use `ship_public.py`. Every push is public at once, so before each push run `repository_guard.py`, `validate_plan.py` in the main checkout, and this scan of
  the commits since the last one, which must print 0 (scanned up to `d8a59ffdf`; the two hits before it are made-up values in phase 5's tests):

  ```bash
  git diff d8a59ffdf..HEAD -- . ':!docs/implementation-plan/FasterPipeline/HANDOVER.md' | grep '^+' | grep -cEi 'BEGIN [A-Z ]*PRIVATE KEY|ghp_|github_pat_|AKIA[0-9A-Z]{12}|ocid1\.[a-z]|postgres(ql)?://[^ ]*:[^ ]*@|eyJ[A-Za-z0-9_-]{20,}'
  ```
- For hosted checks without a ship: `gh workflow run foundation.yml --ref main`. GitHub refuses private runs for billing (D1); that matters again once the repository is private.
- D2 (refresh age): 7 days, accepted by the user on 23 December; one setting in `config/deploy/images.json`.
- The UI/UX work (since 23 December in `local_12be6285-7a0f-45df-a905-981538017ea0`, "Liquid Glass phase 4") uses the same `main` and ships from it. Message that session and wait for its answer before a push, ship, deploy or public window.
- Do not touch these in the main checkout; they belong to others: `execution/maps-priority/p14-t020-oracle/Phase4_InFlightWrite/checklist.md`,
  `MapsService-workspace.code-workspace`, `scripts/performance/compare_runs.py`.
- Run the address check (`scripts/deploy/validate_plan.py`) in the main checkout; it refuses to run in a worktree.

## Running things on this Mac

- Judge hosted runs with `python3 scripts/testing/pipeline_checks.py phase2 --run A --run B --node-modules <main checkout>/apps/web/node_modules`. A worktree has no `node_modules`.
- `python3 scripts/testing/clean_group.py <job> --out <folder> --ui <FoodDeliveryAppUI checkout>` runs one hosted job in a clean copy. The relay step of `go` needs PostgreSQL,
  which this Mac lacks; only hosted runs cover it.
- The Node performance tests measure real time. Run them, and planted defects over them, with nothing heavy beside them, and ask the UI/UX session first.
- Start parallel suites from Python, not with a shell `&` (phase 1 lessons). In zsh, a command kept in a variable is not split into words, so it does not run.

## Open question

The test "every endpoint of the adopted mix" failed once in a full local run, then passed alone, in its shard and in every hosted run since. The cause is unknown.
