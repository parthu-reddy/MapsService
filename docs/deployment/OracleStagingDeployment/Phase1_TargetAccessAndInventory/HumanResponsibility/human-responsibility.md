# Phase 1 — human responsibility

## H1 — Target access (provided 1 December 2026)

- **Needed:** a server and a private SSH key for it.
- **Provided:** in chat on 1 December 2026. The key is at the user's own path, outside the repository, and must never be
  copied into the repository. The address and path are recorded only in the gitignored
  `.tools/deploy/oracle-staging/target.json`.
- **Blocks:** everything in this plan.
- No further action. If the key is rotated, update `ssh_key_path` in the target file and rerun
  `python3 scripts/deploy/inventory.py`.
