---
name: deploy-staging
description: Deploy the already-published pinned images to the Oracle staging host with stack.py, or roll one image back.
---

# Deploy staging

Use when `deploy/pins/*.env` on `origin/main` already names the images to run. It builds nothing. Run it only when the
user asked for a deploy in this conversation.

```bash
git fetch -q origin && git status -sb | head -1     # local main must equal origin/main: the pins live there
python3 scripts/deploy/stack.py deploy              # every stage; unchanged stages are reused
```

Exit codes: 0 ok, 2 a named check failed, 1 error. The receipt path is printed last
(`evidence/deploy/oracle-staging/stack/<UTC>-deploy.json`); `DEPLOY_LOG.md` gets a line automatically.

- Roll back one image to its previous pin: `python3 scripts/deploy/stack.py deploy --rollback <pin>` (pin names: `app`,
  `release`, `nominatim`, `valhalla`, `martin`, `postgis`, `gateway`, `caddy`, ...; see `scripts/deploy/pins.py`).
- Confirm no drift without changing anything: `python3 scripts/deploy/stack.py deploy --expect-noop`.
- Never delete VM volumes, prune, or `reconcile --apply` from this skill: those need the user's explicit go-ahead.

After it passes, run the `check-staging` skill. On failure, use `diagnose-staging`.
