# Phase 1 — Target access and inventory

**Goal:** reach the server non-interactively without the key or address ever entering Git, and measure the host instead
of assuming it.

## Design

- `.tools/deploy/oracle-staging/target.json` (gitignored, 0600) holds `host`, `user` (`ubuntu`; the image refuses `opc`)
  and `ssh_key_path`. `MAPS_DEPLOY_TARGET` can point at another target file.
- `scripts/deploy/remote.py` is the only way the deploy scripts reach the host. It:
  - refuses a target file that Git tracks, a key inside the repository, or a key readable by group/other;
  - runs SSH with `BatchMode`, `IdentitiesOnly` and `StrictHostKeyChecking=yes` (the host key was pinned in
    `~/.ssh/known_hosts` on first contact);
  - logs one JSON line per call (operation, stage, run_id, elapsed_ms, finite error_kind), never the command, output or
    key path.
- `scripts/deploy/inventory.py` runs a read-only `key=value` probe, writes
  `evidence/deploy/oracle-staging/inventory/<UTC>.json` with the probe hash, and checks these needs: arch aarch64, 4 or
  more CPUs, 22 GiB or more memory, 30 GiB or more free root, non-interactive sudo, SSH password auth off. `--check FILE`
  re-checks a receipt offline.
- `scripts/deploy/validate_plan.py` guards the plan itself: the phase structure, and that no tracked file holds a private
  key block or the target address.

## Observed results

Receipt `20261201T054053Z.json`: every need holds. Docker is absent, there is no swap, and FORWARD ends in REJECT (see
the README for what each fact means for later phases).
