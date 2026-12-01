# Phase 4 — mistakes and improvements (observed 1 December 2026)

- **Phase 2 built the wrong layout.** It created `/opt/maps/private`, but compose reads `${MAPS_RUNTIME_DIR}/private`
  and `${MAPS_REPO_ROOT}/deploy`. The plan was written before the compose mounts were read. Fixed in place in
  `host_setup.py`, and the layout check now asserts the exact directory set. Read every consumer's paths before
  creating a layout (CP-063).
- **A permissions test that didn't match the real mount.** The first readability test ran `cat` as uid 999 on the host
  path and was blocked by the 0700 parent directory. Compose bind-mounts the file itself. The faithful test is a
  container with the same mount, which passed. A test has to reproduce the consumer's access path, not an
  approximation of it.
- **A Mac-only assumption caught before boot.** Docker Desktop hides file ownership, so the local stack's 0644
  password file never showed that Linux needs it readable by uid 999. It is now owned by 999 with mode 0400; Phase 5's
  boot is the final proof (CP-045).
- **The reusable helper didn't fit the deploy contract** (30-day certificates, byte-pinned). A separate generator with
  the same SANs and extensions was written instead of editing the pinned file. The duplication is accepted and named
  here, so the next receipt rebind of `local_identity_stack.py` can make the local stack use the deploy generator.
- **First drafts had two bugs found by review before running:** the remote script was wrapped with `json.dumps`, which
  would have let the login shell expand `$stage`, and the variable check would have demanded optional variables. Both
  were fixed before the first run.
- **A receipt landed in the wrong folder** (`images/`). Configure receipts now go to `config/`, and the misplaced one
  was moved.
