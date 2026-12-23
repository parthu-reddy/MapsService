# Phase 4: one run, checks and builds side by side

**Goal.** One dispatch gives tested, pinned images in about 5 minutes. The deploy starts the moment the pins land.

## Evidence

Today: checks (10.4 min), then a second run that first asks GitHub whether the checks passed, then builds (3 min to the pins), then deletes old images (97 s) while
`ship.py` waits. The vulnerability scan is dispatched after the repository is private again and is refused every time.

## Design

1. **The publish workflow calls the checks.** `checks` and the build jobs start together. `pins` needs **all** of them, so nothing untested is ever pinned or
   deployed. Images pushed before a failed check stay unpinned, nothing can deploy them, and the next cleanup removes them. The API lookup for a passed run goes away.
2. **The exact commit.** `ship.py` passes the commit it resolved, and `gate` refuses any other. This closes the CP-111 race.
3. **`ship.py` watches jobs, not the run.** It stops, names the job and cancels the run at the first failed job. It goes on to the deploy as soon as `pins` succeeds.
4. **Cleanup and the scan do not hold up the deploy.** Both become jobs after `pins` in the same run, so they start while the repository is still public. P4.1 finds out
   whether a job that has started survives the repository going private. If it does not, the window stays open until they finish, while the deploy goes ahead.
5. **The scan** covers the images built in this run, and all pinned images once a week. As today, its result does not block a deploy, but it is printed at the end of
   the ship so it cannot be missed.
6. `--skip-publish` still starts the checks alone.

**Risks.** The repository staying public after an error: the watchdog and its tests stay as they are, and closing is still confirmed by reading the visibility back.

## P4.1 design, 23 December 2026

Written from the source at `6651d5584`. The experiment ran on 23 December, with the user's yes; its result and the chosen rule are at the end.

### What the first real ships show

| Fact | Where it was read |
| --- | --- |
| The pins were on `main` 97 s before `ship.py` went on: `cleanup` took 94 s | jobs of run 51213855266 |
| Checks (174 s) and publish up to the pins (100 s) ran one after the other, with 20 s between them | the same ship, `20261223T010809Z` |
| `cleanup` got its machine 3 s after `pins` ended | the same run |
| A web build took 4.7 s in the one timed deploy that needed it, and under 0.2 s when nothing changed | `web_build` in the deploy receipts of 22 and 23 December |
| None of the 55 runs since 19 December was part refused and part run, so no past run answers the question below | every run's jobs, asked on 23 December |
| GitHub's visibility and billing pages do not say what happens to running or queued jobs | read on 23 December |

### The job graph

It is the same whatever the experiment shows; only the closing rule depends on it.

- `gate` (exact commit, plan) and `checks` (`uses: ./.github/workflows/foundation.yml`, with only `CHECKOUT_TOKEN`) start at once.
- `build`, `gateway` and `mirror` need `gate`; `join` needs `gate` and `build`, as today.
- `pins` needs all six. Its condition gains `needs.checks.result == 'success'`. Adding `checks` to `needs` alone is **not enough**: a skipped `checks` would then
  still let the pins be written. Checked with `runs()` over all 4,096 combinations of six results: the new condition is right in each.
- `cleanup` needs `pins`, as today.
- The workflow takes a required `commit` input. `gate` refuses when it is not the commit of the run, or the branch is not `main`. The API lookup and the `actions: read`
  permission go away.

### `ship.py`

- `gh workflow run` (2.94 here) prints the URL of the run it started. The ship follows that run ID, so there is no search by commit and no second run to confuse it with.
- It reads the run's jobs. First job that failed, was cancelled or timed out: name it, cancel the run, stop. `pins` succeeded: go on. The deadline also cancels the run.
- `--skip-publish` today looks for a passed `foundation-checks` run of the tested commit. After this phase the checks of a published commit are inside its publish run, so it must
  also accept a publish run of that commit whose `checks` jobs passed. Otherwise a repeated deploy after a publish would be refused as `foundation_missing`.
- The vulnerability scan is on hold and must behave as today: started by the ship, refused by GitHub, blocking nothing. If the window stays open past `pins`, a scan started at
  today's place could really run. So that stage moves to the end of the ship, when the repository has long been private.
  **Changed the same day (user):** the repository is now public until both plans are finished, so GitHub would really run the scan and
  others could read its report. Ships therefore no longer start it. The workflow stays and is started by hand.
- The web build on the Mac can start while GitHub works. It saves about 5 s, only when web files changed. It needs an entry point in `stack.py`, which phase 5 owns.

### The experiment

One window with one `foundation-checks` run and no publish: `ship_public.py --user-confirmed --checks 1`, unchanged. When all eight group jobs run their checks, the command
is interrupted, and its own tested path makes the repository private. Then the run is only read.

- **Running jobs:** the eight groups. Do they end normally?
- **A job queued after the switch:** `verify`, which GitHub starts when the groups end. Does it get a machine, or is it refused for billing?

Expected window: 2 to 3 minutes, and at most 20 (the command's own limit).

### The closing rule for each answer

| Running jobs survive | Later jobs start | `ship_public.py` closes the window |
| --- | --- | --- |
| yes | yes | when the ship has fetched the pins |
| yes | no | when `cleanup` has started, about 3 s after `pins` |
| no | either | when the run has ended; the deploy goes on meanwhile |

In every case it also closes on any failure, when the ship's output ends, at the 40-minute limit, and by the watchdog, as today. Closing after the pins are fetched, not before,
also keeps that `git fetch` away from the moment of the change, when GitHub may answer that the repository is disabled.

### Result and decision

Run 51232475305 on `4ea463614`; the record is [window-experiment.json](window-experiment.json). Public from 02:54:01 to 02:55:13 UTC, then read back as private.

- **Running jobs survive.** Seven group jobs were running at the switch (the eighth, `web`, had just passed). All seven ended with success, the last 99 s after it.
- **A job that starts later is refused.** `verify` was created 99 s after the switch, got no machine, and failed with GitHub's billing message.
- Not tested: a job already queued, but without a machine, at the switch. The rule treats it as refused.

**Decision, the second row of the table:** `ship_public.py` closes the window when `cleanup` runs and its checkout has finished, or the run has ended. The checkout is part
of the rule because GitHub may answer that a repository is disabled just after a change of visibility. The deploy does not wait for this. No job may ever be added after
`cleanup`, or beside it without joining the rule: it would be refused.
