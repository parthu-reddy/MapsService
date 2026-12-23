# Handover, 23 December 2026, about 06:10 IST

Phases 1 and 2, P6.5 and P3.3 are finished and on `main`. P3.5, P5.2 and P6.1 are finished on the branch `claude/faster-pipeline-p23` and **not pushed**.
Read [README.md](README.md) and [EXECUTION.md](EXECUTION.md) first, then this file and the [phase 2 lessons](Phase2_FastChecks/mistakes_and_improvements.md).

The user approved P3.3, P3.5, P5.2 and P6.1 on 23 December. **Ask before starting any other package.**

## Do first

1. Ask the UI/UX session (`local_8fa35cfc-a873-4ad1-ab30-1eaa162ccd77`) whether its map compression fix has shipped. It ships first, with the old workflow. Do not push before it answers.
2. Merge `origin/main` into the branch, rerun the affected suites, scan for secrets, run `validate_plan.py` in the main checkout, then push to `main`.
3. Watch the first ship after that. It is the first run on GitHub of the new publish workflow and of `.github/actions/push-image`, and the first deploy over one shared connection.
   Read the `gate` job's reasons, compare the images built with what changed, and compare the times with the ship of `cc3bb479e` (checks 206 s, publish 300 s, deploy 282 s). None of
   the three packages has a measured gain yet.

## Notes for the next packages

- **P6.7:** the Go specs are `internal/**/*_mutations.json` and `proxy/**/*_mutations.json`, easy to miss when listing `tests/`. Six `p14_phase1` defects need `target.json` and
  were not run; read what they do first, because they may contact the staging server.
- A Python test removed with its code needs an entry under `replaced` in `Phase2_FastChecks/tests-before.json`, or `same_tests` fails.
- Small improvement not started: print a failed Python test's message in the hosted log. Today it names only the test.
- **The preflight misses its 75 s target by about 4 s.** The deploy tests are one process. Run as three groups side by side they took 51 s instead of about 85 s here, with every test.
- `pipeline_checks.py` refuses ship receipts from before P6.1, because they have no `preflight` stage.
- `python3 scripts/testing/pipeline_plan.py --next` lists what is ready.

## Rules and permissions that matter here

- **The vulnerability scan is on hold** (user). Leave it as it is. `ship.py` still starts it, it fails, and that blocks nothing.
- GitHub refuses private runs for billing (D1), so a hosted run needs the repository public. Ask the user before each window: no message giving standing permission was found, and
  the ship skill asks for a confirmation each time. On 22 December another session relayed these words of the user: "Inform both sessions that they are authorized to make the repo
  public when ever needed." The user did not confirm that directly in this session, so confirm it once with them. Scan for secrets first, keep the window short, confirm it is
  private again, and report the times. `repository_guard.py` checks the files; for the commits since the last scan (`a991d9e64`, no hits) this must print 0:

  ```bash
  git diff a991d9e64..origin/main | grep '^+' | grep -cEi 'BEGIN [A-Z ]*PRIVATE KEY|ghp_|github_pat_|AKIA[0-9A-Z]{12}|ocid1\.[a-z]|postgres(ql)?://[^ ]*:[^ ]*@|eyJ[A-Za-z0-9_-]{20,}'
  ```
- Windows opened for this phase, both approved by the user and both confirmed private afterwards: 15:43:49 to 15:46:56 and 16:05:27 to 16:08:24 UTC.
- For hosted checks without a ship: `python3 scripts/deploy/ship_public.py --user-confirmed --checks 2`, in the main checkout. It opens the window, runs `foundation-checks`
  twice and closes it.
- D2 (refresh age): 7 days, accepted by the user on 23 December; one setting in `config/deploy/images.json`.
- The session "UI/UX: Liquid Glass Maps phase 2" works on the same `main` and ships from it. Message it and wait for its answer before a push, ship, deploy or public window.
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
