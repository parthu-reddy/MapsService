---
name: deploy-staging
description: Deploy the already-published pinned images to the Oracle staging host with stack.py, or roll one image back.
---

# Deploy staging

Use when `deploy/pins/*.env` on `origin/main` already names the images to run. It builds nothing. Run it only when the
user asked for a deploy in this conversation.

```bash
git fetch -q origin && git status -sb | head -1     # local main must equal origin/main: the pins live there
python3 scripts/deploy/stack.py deploy              # every stage; only services whose inputs changed are restarted
```

Exit codes: 0 ok, 2 a named check failed, 1 error. The receipt path is printed last
(`evidence/deploy/oracle-staging/stack/<UTC>-deploy.json`); `DEPLOY_LOG.md` gets a line automatically.

- Roll back one image to its previous pin: `python3 scripts/deploy/stack.py deploy --rollback <pin>` (pin names: `app`,
  `release`, `nominatim`, `valhalla`, `martin`, `postgis`, `gateway`, `caddy`, ...; see `scripts/deploy/pins.py`). It
  rewrites `deploy/pins/<name>.env` in the working tree. `rollback_unavailable` means the earlier pin is refused (on 23
  December 2026 only `app`, `tools`, `public` and `release` could be rolled back).
- `python3 scripts/deploy/stack.py deploy --expect-noop` is **a real deploy**, not a read-only check: it applies any
  difference and then fails because something changed. To look without changing, use `python3 scripts/deploy/ship.py --plan`
  (for `origin/main`).
- Never delete VM volumes, prune, or `reconcile --apply` from this skill: those need the user's explicit go-ahead.

After it passes, run the `check-staging` skill. On failure, use `diagnose-staging`.
