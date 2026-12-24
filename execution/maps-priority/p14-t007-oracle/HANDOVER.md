# Handover: eight-hour soak (P14-T007) and 500 requests/s smoke (P14-T004)

Written 24 December 2026, 06:55 IST, while the soak was running. The server was not contacted to write this file.

**Next step:** after 12:50 IST, follow [COLLECT.md](COLLECT.md), then judge the run. Until then, leave the server alone.

## The soak of record

- Run `20261223T225301Z`, started from commit `b0ae51b2d`. It has no verdict yet.
- Load: 04:26:07 to 12:26:37 IST on 24 December 2026. Read-back, collection and cleanup should end by about 12:50 (estimate).
- The load runs on the server without the Mac. A controller on the Mac (pid 55176 at 06:54) collects by itself if the Mac
  stays awake. Its log is `evidence/P14/P14-T007/controller-logs/soak-20261224.log`.
- Do not start a second controller while that one lives. `--resume` refuses with `controller_still_running`.
- If it died, resume **once** only: the recorder accepts one interruption.

### Good run or bad run

| What you see | Meaning |
|---|---|
| `report.json` prints `soak [] None stage_running` | Not collected: still running, or the controller died. COLLECT.md step 3 |
| `soak [] removed` | Collected and cleaned up, but **not yet a pass**. Judge it |
| `kept_for_resume` | The controller lost the server. Resume if this is the first interruption |
| Errors left in the report, or any other cleanup value | Cannot be recorded as a run of record. Find out why; check for leftovers |
| `record.py 20261223T225301Z --check` says `passed`, no failing gates | Good run: all 15 gates hold |
| The same command names failing gates | Bad run: record it as failed. Do not relax a gate |

The gates are in [Phase3_Soak/validation.md](Phase3_Soak/validation.md). Do not edit that file before the run is recorded: the
recorder compares its hash. The first run's two causes of failure are explained in S23 of [DECISIONS.md](DECISIONS.md).

### After judging

1. Write the outcome as S26 in [DECISIONS.md](DECISIONS.md) and commit it.
2. Tell the session that owns `CURRENT-LEDGER.json` ("Remaining work beyond current session"). That owner runs `record.py` without
   `--check`, because it writes the ledger. The raw rows exist only in this worktree's Git-ignored `evidence/`, so
   **do not remove this worktree** before then.
3. Tell the `recovery-drills` and `signed-in-checks` sessions that the server is free. Both were asked to stay off it.

## Must not happen on the server until collection has finished

- No deploy, ship, rollback, restart or configuration change. A changed release or container fails gate 14.
- No recovery drill, other load run, national build, bulk import or image pull.
- No signed-in checks with load users 481 to 490, and no cleanup of those users: it would delete the soak's data.
- No removal of the run's containers or folder.

## What I put on the server

| Item | Removed by |
|---|---|
| Six load containers, labelled with the run id, and the two samplers | They end with the run; the controller removes the containers |
| Run folder `/opt/maps/p14-t007/runs/20261223T225301Z`, about 1 GB of results, with short-lived load-user sign-in files | The controller, after collection |
| Areas, notes and related rows of load users 481 to 486 | The controller's cleanup; `cleanup_after` in `report.json` must show 0 left |

If the run cannot be resumed, these need removing by hand. Collect the results first: deleting the folder destroys the evidence.
The load users' registry under `/opt/maps/p14-t005/load-users` existed before this work and stays. My earlier runs that night
(the P14-T004 starts and bounded run, and the soak calibration) each reported their cleanup as `removed`.

## P14-T004: cannot pass on the live release

- No new run of record was made; the earlier failed row stands.
- Bounded 30 s run `20261223T223230Z`: 15,000 requests sent, 6,166 answered 2xx (about 206/s). The proxy refused 8,515 with 503 and
  319 got 429. The four CPUs were 99.3% busy. No wrong answers and no lost writes.
- Failed assertions: `source_zero_5xx`, `dynamic_5xx_timeout_fraction_below_0_005`, `acl_sample_correct`.
- Evidence: `evidence/P14/P14-T004/generator-runs/20261223T223230Z/` (Git-ignored, this worktree only), and E21 in the
  [P14-T004 decisions](../p14-t004-oracle/DECISIONS.md).
- A passing rerun needs the load generator on another host (H28-GEN), which frees about 0.9 core. It probably also needs a larger
  server or less gateway CPU per tile: E20 estimates the services alone need at least 3.3 of the 4 cores.
- Do not repeat it on the current setup, and never at the same time as the soak.

## Risks

**Verified**
- The calibration `20261223T223717Z` (600 s) passed every scaled gate: 138,600 requests, none dropped or wrong.
- At 120 s the soak had 26,421 requests, none dropped or failed. I have not read its request counts since.
- Valhalla's own memory moved between 1,415 and 1,703 MiB in the calibration, against a 2,048 MiB limit, with no
  out-of-memory events.
- Docker's packages are held on the server. Its automatic update timer is due at about 12:01 IST, inside the soak.

**Suspected, not verified**
- Valhalla could keep growing over eight hours and hit its limit, which would restart it and fail the soak. Ten minutes of
  calibration cannot show this. Check its memory series first if gate 9 or 14 fails.
- The package update could slow requests around 12:01. It should not restart containers.
- P14-T004 answering fewer requests than the earlier trial (206/s against 408/s) may come from the short window without warm-up and a
  recently restarted gateway.

**Not run**
- The whole recorder test file after commit `94ed53678` (only its new test class was run), and the full Node test suite.

## Git state

- Worktree `.claude/worktrees/load-and-soak-07436b`, branch `claude/load-and-soak-07436b`, based on `f549916ce`.
- Last commit before this file: `1c6600218`. This file is committed on top of it. Nothing else was uncommitted, and nothing is pushed.
- The worktree also has Git-ignored links to pinned tools and data in the main checkout. The controller needs them.

## Needs the user's yes

- Pushing or merging this branch, and any ship, deploy or repository visibility change.
- A load generator on another host, or a larger server, for P14-T004. The separate Food Delivery server must not be used without asking.
- Another eight-hour run, if this one fails: it blocks the server for a working day.
- Deleting this worktree or its evidence.

Collecting and judging the current run is already part of the task. Its cleanup covers only the items listed above.
