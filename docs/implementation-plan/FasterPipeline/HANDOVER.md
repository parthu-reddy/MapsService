# Handover, 23 December 2026

Phases 1 and 2 are finished. Phase 3 is finished except for one real ship of a web-only change (P3.7). P5.2, P6.1, P6.4 and P6.5 are finished too. Nothing of this plan is running.
Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file and the lessons of [phase 2](Phase2_FastChecks/mistakes_and_improvements.md) and
[phase 3](Phase3_BuildOnlyWhatChanged/mistakes_and_improvements.md).

**To close phase 3:** after a ship that changes only web files, run `git fetch` and `python3 scripts/testing/pipeline_checks.py phase3 --run <its publish run>`. All five checks must pass and
say that no image was built, and the ship receipt must have passed. Then fill in the last column of the phase 3 lessons and tick P3.7. Such a change is waiting: `95986afd0`, the page-start fix of the Liquid Glass
session. It rebuilds none of the 14 images. It is on that session's branch, which must not reach `main` before its P4.9, and that session plans to ship at P4.12.

Staging runs `8080496b7` (pins commit `34333d1a0`). The branches `claude/faster-pipeline`, `-p23` and `-p52` and their worktrees hold nothing that `main` lacks.

## What the user allowed

- "go ahead with phase 3, if needed take new session" (23 December). This covered P3.6 and P3.7 only.
- "yes, go ahead with P3.5, P5.2 and P6.1 too" (after P3.3). **Ask before any other package.**
- "Open and ship", for one public window and one ship; both are used up. Every window and ship needs a new yes.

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

1. **Deploy, 280 s.** `secrets` 72 s and `up_secrets` 29 s (P5.3), public and map checks 117 s (P5.4), restarts 49 s (P5.5). P5.3 is ready.
2. **Preflight.** Splitting the deploy tests into three groups side by side took 51 s instead of about 85 s here, with every test. That would meet the 75 s target.
3. **Cleanup, 94 s.** The ship waits for it although the pins are already written. P4.3 and P4.4 end that wait.

## How to split the work into sessions

The user's rule, relayed on 23 December: complete one whole phase in one session, and start a fresh session for the next phase. Switch in the middle of a phase only when the
session truly cannot continue, and then at a committed, clean point. Never switch during a ship, a public window or a running test.

## What remains in each phase

This list approves nothing. It is here so the user can approve a whole phase at once.

| Phase | Remaining | Can start | What it needs from the user besides approval |
| --- | --- | --- | --- |
| 1, 2 | nothing | | |
| 3 Build only what changed | P3.7: one web-only ship | when a web-only change ships | a yes for that ship and its public window |
| 5 Deploy only what changed | P5.3 one secrets pass; P5.4 checks side by side; P5.5 restart only what changed; P5.6 tests; P5.7 review with four real deploys | now | deploys and one rollback on staging |
| 4 One run | P4.1 to P4.6, the whole phase | after phase 3 | public windows. The scan work in P4.3 stays on hold |
| 6 Fewer failed ships | P6.2 `--plan` and early end; P6.3 `--status` and the measurement lock; P6.6 checks; P6.7 review | after phases 3 and 5 | |
| 7 Prove and hand over | P7.1 to P7.4, the whole phase | after phases 4, 5 and 6 | five ordinary ships |

Recommended order: 5 (the deploy is now the longest part of a ship), 4, 6, 7.

## Not proven yet

- The `gateway`, `mirror` and `join` jobs of the new publish workflow, and the 7-day refresh, have not run on GitHub. Since P3.6 their scripts, conditions and artifact names are tested here with
  stubs. The first publish after 29 December 23:40 UTC refreshes eight images and runs `gateway` and `join`; look at that run.
- A ship that builds no image has not run yet.
- `--rollback` works again only for `tools`, `public` and `release`; it refuses the other images until each has been built once more.

## Notes for the next packages

- **P6.7:** the Go specs are `internal/**/*_mutations.json` and `proxy/**/*_mutations.json`, easy to miss when listing `tests/`. Six `p14_phase1` defects need `target.json` and
  were not run; read what they do first, because they may contact the staging server.
- A Python test removed with its code needs an entry under `replaced` in `Phase2_FastChecks/tests-before.json`, or `same_tests` fails.
- Small improvement not started: print a failed Python test's message in the hosted log. Today it names only the test.
- `pipeline_checks.py` refuses ship receipts from before P6.1, because they have no `preflight` stage.
- `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.

## Rules and permissions that matter here

- **The vulnerability scan is on hold** (user). Leave it as it is. `ship.py` still starts it, it fails, and that blocks nothing.
- GitHub refuses private runs for billing (D1), so a hosted run needs the repository public. Ask the user before each window: no message giving standing permission was found, and
  the ship skill asks for a confirmation each time. On 22 December another session relayed these words of the user: "Inform both sessions that they are authorized to make the repo
  public when ever needed." The user did not confirm that directly in this session, so confirm it once with them. Scan for secrets first, keep the window short, confirm it is
  private again, and report the times. `repository_guard.py` checks the files; for the commits since the last scan (`8080496b7`; its one hit was this command itself) this must print 0:

  ```bash
  git diff 8080496b7..origin/main -- . ':!docs/implementation-plan/FasterPipeline/HANDOVER.md' | grep '^+' | grep -cEi 'BEGIN [A-Z ]*PRIVATE KEY|ghp_|github_pat_|AKIA[0-9A-Z]{12}|ocid1\.[a-z]|postgres(ql)?://[^ ]*:[^ ]*@|eyJ[A-Za-z0-9_-]{20,}'
  ```
- Windows opened for this phase, both approved by the user and both confirmed private afterwards: 15:43:49 to 15:46:56 and 16:05:27 to 16:08:24 UTC.
- For hosted checks without a ship: `python3 scripts/deploy/ship_public.py --user-confirmed --checks 2`, in the main checkout. It opens the window, runs `foundation-checks`
  twice and closes it.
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
