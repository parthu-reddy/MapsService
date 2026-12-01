# Phase 1 — mistakes and improvements (observed 1 December 2026)

- **The key was world-readable (0644), so SSH ignored it.** The first probe failed with "bad permissions" for both login
  users. Fixed with `chmod 600`. `remote.load_target` now refuses a key with group/other bits (`key_permissions_open`),
  and that guard was seen failing.
- **The login user was guessed.** `ubuntu` and `opc` were both tried, and the image told `opc` to use `ubuntu`. The
  target file now records `user`, so no later step guesses.
- **The first inventory receipt was replaced.** After the firewall's FORWARD chain turned out to matter, the probe was
  extended and the minutes-old receipt was deleted instead of kept beside the new one. Improvement: keep superseded
  receipts; the new probe hash already tells them apart.
- **A `cd` into `deploy/` silently changed the session's working directory** for the next commands. Use absolute
  paths or `git -C` in plan work.
