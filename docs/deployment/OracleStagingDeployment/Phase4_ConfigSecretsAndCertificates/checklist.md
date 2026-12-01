# Phase 4 checklist

- [x] Read the compose wiring: secrets come from `${MAPS_RUNTIME_DIR}/private`, the installer from `${MAPS_REPO_ROOT}/deploy`,
      and identity settings from `MAPS_LOCAL_IDENTITY_SETTINGS`. The Phase 2 layout was corrected (`host_setup.py`
      converge: `layout_repo`, `layout_private`, `removed_unused_private`; all host checks pass).
- [x] `stack.py configure | configure --check | configure --expect-noop | rotate-certificates`.
- [x] Unit tests `tests/deploy/test_stack_configure.py` (10): one-time generation with byte-identical reuse, owner-only
      files, the chain to the CA, 365-day validity, SANs, the sent set equal to what `install-secrets.sh` places, compose
      variable coverage with no unknown names, the tunnel origin, HTTPS refused before H5, and drift naming. Suite: 34 OK.
      Mutations seen red: a file dropped from the sent set; secrets regenerated on every run.
- [x] First configure (`evidence/deploy/oracle-staging/config/20261201T081526Z-configure.json`): secrets generated,
      web built, 31 paths placed (2.4 MB), 11/11 checks.
- [x] Second configure (`20261201T081545Z-configure.json`): no secrets generated, no web rebuild, 0 paths, 0 bytes.
      `--expect-noop` exit 0.
- [x] `database_password` readability, tested in a PostGIS container with compose's bind mount: uid 999 reads it, uid
      1000 is refused. The first host-side `setpriv` test was not representative (the parent directory is 0700; compose
      mounts the file itself).
- [x] Guard: appended a byte to the server's `relay-aes-key` and added a stray file. `--check` named both paths and
      failed `server_matches`; configure repaired them (2 paths); `--expect-noop` exit 0.
- [x] No CA key, CSR or state file on the server (`ca_key_not_sent`); every local file is ignored by Git.
