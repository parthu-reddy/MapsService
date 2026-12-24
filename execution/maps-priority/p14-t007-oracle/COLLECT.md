# Collect and judge the running eight-hour soak

**Done on 24 December 2026: collected, cleaned up and judged as passed (S26). It is also recorded in the ledger.
Nothing here is left to do; see [HANDOVER.md](HANDOVER.md).**

Run id: `20261223T225301Z`. Load: 04:26 to 12:27 IST on 24 December 2026. Read-back of every write then takes about 5 to 20 minutes.

The load, both samplers and the sign-ins run on the Oracle server and do not need the Mac. The Mac is needed only to
collect the result, remove the load users' rows and judge the run. Until it is collected, those rows and the run folder
stay on the server.

Do not restart, deploy, drill or load the server before the load and read-back have ended. A restart fails the run.

Work in this worktree: the run's provisional report is in its `evidence/` folder, which Git ignores.

1. Go to the worktree and name the deploy target file (its content is never printed):

   ```bash
   cd /Users/parthureddy/Documents/MapsService.nosync/.claude/worktrees/load-and-soak-07436b
   ```

   ```bash
   export MAPS_DEPLOY_TARGET=/Users/parthureddy/Documents/MapsService.nosync/.tools/deploy/oracle-staging/target.json
   ```

2. See whether the first controller already finished. If this prints `soak [] removed`, go to step 4:

   ```bash
   python3 -c "import json;r=json.load(open('evidence/P14/P14-T007/generator-runs/20261223T225301Z/report.json'));print(r['stage'],r.get('errors'),r.get('cleanup'),r.get('state',''))"
   ```

3. Otherwise finish the run. It waits for the stage if it is still running, collects about 1 GB, removes the rows and
   checks the release. It answers `controller_still_running` if the first controller is alive: then leave that one to finish.
   Resume once only: the recorder accepts one interruption.

   ```bash
   caffeinate -dims python3 scripts/performance/p14_oracle.py --procedure P14-T007 --resume 20261223T225301Z
   ```

4. Judge it. This writes nothing and prints every gate. It reads 6.3 million rows, so it takes some minutes:

   ```bash
   python3 execution/maps-priority/p14-t007-oracle/record.py 20261223T225301Z --check
   ```

5. Tell the session that owns `CURRENT-LEDGER.json` the verdict. `record.py 20261223T225301Z` without `--check` writes the report,
   the manifest, the ledger row, `execution/STATE.json` and the OG28 checklist and validation status, whether it passed or
   failed. Run it in one checkout only, by that owner. It accepts the earlier failed row and refuses a passed one.

6. Confirm the site is healthy with the `check-staging` skill, and that cleanup left 0 rows (`cleanup_after` in
   `report.json`).

`validation.md` must not change before the run is recorded: the recorder refuses a run whose validation file differs.
