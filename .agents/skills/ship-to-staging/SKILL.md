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

It resolves the full commit sha, waits for `foundation-checks` (deadline 25 min), dispatches `publish-images`
(deadline 30 min), fast-forwards local `main` to the pins commit the workflow writes, runs `stack.py deploy`, and fails
unless `features.postal/routing/search` are `available` in `https://maps.labouffe.in/api/v1/capabilities`. Every stage
logs one JSON line (`operation=ship`, `stage`, `elapsed_ms`, `error_kind`).

- Before anything starts on GitHub, `scripts/deploy/preflight.py` runs the guard, the foundation and deploy tests,
  contracts-check and the address scan on a clean copy of the commit (about 1 to 2 minutes). A pass is reused for the same
  commit; `ship_public.py` runs it before it opens the repository. There is no flag to skip it.
- `publish-images` builds only the images whose inputs changed, or whose 7-day refresh is due; its `gate` job prints why for each. A publish
  that builds nothing is a success and leaves `main` where it was.
- Pins already current on `origin/main` (no new images needed): `python3 scripts/deploy/ship.py --skip-publish`. It still waits for
  foundation-checks to pass on the newest commit that is not a publish-images pins commit, and refuses to deploy otherwise.
- **The repository is public until the CI/CD and UI/UX plans are finished** (user, 23 December 2026; see `AGENTS.md`). Use `ship.py` as above.
  Do not make it private, and do not use `ship_public.py`. The next point applies only after it is private again.
- Runs refused for billing ("recent account payments have failed"): ask the user for this one public window, then
  `python3 scripts/deploy/ship_public.py --user-confirmed`. It makes the repository private again when publishing ends, on any
  failure, or after 40 minutes. The vulnerability scan ship.py starts afterwards is then refused; it does not block the deploy.
- Run it in the background; it takes 15–20 minutes. Do not hand-chain `gh run list`/`gh run watch` (CP-099).

## On failure

| `error_kind` | Meaning | Next |
|---|---|---|
| `local_ahead_of_origin` | Unpushed local commits | Report; pushing is the user's call |
| `preflight_failed` | A local check failed on the exact commit; nothing was started | Read the named tests and the private log it prints; fix, push, ship again |
| `pins_not_committed` | The publish passed but a pin on `main` is not of this commit | Read the publish run's `gate` and `pins` jobs; report the named images |
| `foundation_failed` / `publish_images_failed` | CI job failed | `gh run view <id> --log-failed`; report the failing job and test |
| `*_missing` / `*_timeout` | Run never appeared / never finished | `gh run list -w <workflow> -L 5`; report |
| `deploy_failed` | `stack.py deploy` failed | Use the `diagnose-staging` skill |
| `capability_unavailable` | Deployed, but a feature is down | Use the `diagnose-staging` skill |
| `capabilities_http` / `capabilities_unreachable` | The capabilities request itself failed | `curl -s https://maps.labouffe.in/api/v1/capabilities`; the deploy may still be fine |

Do not rerun a failed CI job more than once without a cause: a test that fails twice is a defect, not a flake.
