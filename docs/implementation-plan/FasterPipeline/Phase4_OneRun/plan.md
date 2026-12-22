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
