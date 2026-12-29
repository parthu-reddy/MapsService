---
name: ship-to-staging
description: Publish main's images and deploy them to the Oracle staging host (maps.labouffe.in) in one bounded command, then confirm search, postal and routing are live.
---

# Ship to staging

Use when a commit on `origin/main` must reach staging. Run it only when the user asked for a publish or deploy in this
conversation: it dispatches a workflow and changes the live host.

```bash
python3 scripts/deploy/ship.py
```

It resolves the full commit sha, dispatches `publish-images` for exactly that commit, and follows that one run by its ID.
The checks run inside the run, beside the builds, and `stack.py web` builds the web app on the Mac meanwhile. It goes on as soon
as the `pins` job succeeds (deadline 30 min), fast-forwards local `main` to the pins commit, runs `stack.py deploy`, and fails
unless `features.postal/routing/search` are `available` in `https://maps.labouffe.in/api/v1/capabilities`. The first failed
job cancels the run and ends the ship. A ship that would change nothing ends early (`--plan` says beforehand what one would
build, restart and carry; it reads the server and changes nothing). Every stage logs one JSON line (`operation=ship`, `stage`, `elapsed_ms`, `error_kind`).

- Before anything starts on GitHub, `scripts/deploy/preflight.py` runs the guard, the foundation and deploy tests,
  contracts-check and the address scan on a clean copy of the commit (about 1 to 2 minutes). A pass is reused for the same
  commit; `ship_public.py` runs it before it opens the repository. There is no flag to skip it.
  It also refuses, on every run, when the `@labouffe/ui` installed in the checkout is not the one the commit pins; the message names the command.
- Never run `national_services.py push` before a ship: the deploy sends changed national files itself, right before the restart. After a change
  of `config/deploy/national-services.json`, run `python3 scripts/deploy/national_services.py prepare` in this checkout first.
- A deploy that restarts search waits until its files are in memory (about 2 minutes, 5 at most) before it restarts the services behind it; `search_loaded` says how it ended.
- One ship runs on this Mac at a time, from any checkout, and none while a staging measurement runs (asked before anything
  starts and again before the deploy). `python3 scripts/deploy/ship.py --status` says what the running ship is doing, or
  how the last one ended; it and `--plan` change nothing and work during a ship.
- Browser measurements (`scripts/testing/ux_baseline.mjs`) hold no lock, so ship.py does not see them: do not ship while one runs.
- `publish-images` builds only the images whose inputs changed, or whose 7-day refresh is due; its `gate` job prints why for each. A publish
  that builds nothing is a success and leaves `main` where it was. A failed `cleanup` job after the pins does not stop the ship.
- Pins already current on `origin/main` (no new images needed): `python3 scripts/deploy/ship.py --skip-publish`. It needs proof that the
  checks passed on the newest commit that is not a publish-images pins commit: a `publish-images` run of it whose `pins` job
  succeeded, else a passed `foundation-checks` run, which it starts and waits for (deadline 25 min) when that commit is the tip.
- Runs refused for billing ("recent account payments have failed"): ask the user for this one public window, then
  `python3 scripts/deploy/ship_public.py --user-confirmed`. It makes the repository private again once the pins are fetched and the
  run's `cleanup` job has finished its checkout, when ship.py ends for any reason, or after 40 minutes. The deploy does not wait for this.
- Ships do not start the vulnerability scan: it runs once a month by its own schedule (user, 29 December 2026). Do not start it by hand without the user's yes.
- Run it in the background. Do not hand-chain `gh run list`/`gh run watch` (CP-099).
- At the end it prints `over budget: ...` for each stage over `config/deploy/pipeline-budgets.json` (checks 4 min, on
  `--skip-publish` only; dispatch to pins 5 min; app-only deploy 2.5 min; whole ship 8 min). A warning only: the exit code
  does not change. Report the lines. `budgets not checked: ...` means the file is missing or malformed.

## After a ship that passed

```bash
node scripts/testing/staging_main_checks.mjs <new output folder>
```

Checks the main journeys on the live site once, with pictures and `report.json`; exit 1 on any failure. It only reads public
pages and signs nobody in. It needs the Playwright packages in `tests/e2e/node_modules`.

## On failure

| `error_kind` | Meaning | Next |
|---|---|---|
| `ship_running` | Another ship, or the deploy a stopped ship left behind, holds the lock | `ship.py --status`; wait for it. Do not delete `ship.lock` |
| `ship_lock_unreadable` | The lock file in the main checkout cannot be opened | Report the named error |
| `measurement_running` | A staging measurement runs (`mac`: a p14 controller; `server`: a p13, p14 or national build container) | Wait for it to end; do not stop it |
| `measurement_unknown` | That could not be read for the named side, so nothing was started or deployed | Fix what the message names (target, ssh, run folder) and ship again |
| `local_ahead_of_origin` | Unpushed local commits | Report; pushing is the user's call |
| `command_failed` | A local `git` or `gh` command failed | Read the private stderr file the log line names |
| `preflight_failed` | A local check failed on the exact commit; nothing was started | Read the named tests and the private log it prints; fix, push, ship again |
| `pins_not_committed` | The publish passed but a pin on `main` is not of this commit | Read the publish run's `gate` and `pins` jobs; report the named images |
| `publish_images_failed` | A job of the publish run failed, was cancelled, or the run ended without `pins`; the message names the job | `gh run view <id> --log-failed`; report the failing job and test |
| `publish_images_timeout` | No `pins` within 30 min; the run was cancelled | `gh run view <id>`; report |
| `publish_images_not_started` | GitHub accepted two runs in a row and gave neither a job within 3 minutes (one lost run is replaced by itself) | Look at githubstatus.com; ship again later |
| `publish_images_missing` | The dispatch printed no run | `gh run list -w publish-images.yml -L 5`; report, and cancel a run it did start |
| `publish_images_unobservable` | The run could not be read; it was left running | `gh run view <id>`; report before shipping again |
| `foundation_failed` / `foundation_missing` / `foundation_timeout` / `foundation_unobservable` | `--skip-publish` only: the checks of the commit are not proven | `gh run list -w foundation.yml -L 5`; report |
| `deploy_failed` | `stack.py deploy` failed | Use the `diagnose-staging` skill |
| `capability_unavailable` | Deployed, but a feature is down | Use the `diagnose-staging` skill |
| `capabilities_http` / `capabilities_unreachable` | The capabilities request itself failed | `curl -s https://maps.labouffe.in/api/v1/capabilities`; the deploy may still be fine |

Do not rerun a failed CI job more than once without a cause: a test that fails twice is a defect, not a flake.
