# Phase 11 — Operate, deploy and recover

**Goal:** every later change is one command that does only what changed, with the Food Delivery deploy guarantees.
Data survives reboots and can be restored from off the VM.

## Design

1. **`stack.py deploy`** = `pins --check` → `configure` → `pull` → `up` → `images --check` → `verify` (through
   https://maps.labouffe.in). Each stage reuses its exact-current result by input hash. The receipt lists every stage as
   `done` or `reused`, and an unchanged rerun pulls nothing and recreates no container.
2. **Healthy is not deployed** (Food Delivery `deploy.sh`): after `up`, every container must run its pinned digest.
3. **Rollback:** `stack.py deploy --rollback <image>` returns to the previous pin from `deploy/pins/` git history
   (tag + digest), then the same checks.
4. **Reconcile:** `stack.py reconcile` compares declared and running services and image drift. It removes nothing
   without `--apply`.
5. **Deploy log:** each deploy appends one line (UTC time, pins, result, receipt path) to
   `docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md`, as the Food Delivery Deployment repository does.
6. **Exposure gate at deploy time:** refuse a compose file that publishes any port other than the proxy's 80/443
   (the equivalent of `Deployment/check_published_ports.py`). Also assert that every service has a memory limit and
   that every image runs in UTC.
7. **Backups off the VM:** `stack.py backup` runs `pg_dump -Fc` of the Maps database (no identity database in
   production, see Phase 10). It uploads to an OCI Object Storage bucket in the Maps account through the instance
   principal (H11a), with SHA-256, together with the security journal. It keeps the newest 48 and the newest of each of
   the last 14 days, and runs hourly once `config/deploy/backup.json` is switched on (off since 20 December 2026). `restore-check <backup>` restores into a scratch PostGIS
   container (its own project, removed afterwards) and compares schema version and per-table row counts. The Caddy
   `/data` volume is no longer needed for certificates: the origin certificate is a placed file.
8. **Reboot survival:** `stack.py reboot-check`: reboot, then `host_setup.py --check`, `status --check` and `verify`
   must pass.
9. **Monitoring:** container health and restart counts, certificate days left (origin certificate) and disk use, as
   Prometheus-style alerts. Reuse the Food Delivery `prometheus/rules` layout if it fits; this is read and decided at
   phase start.
10. **Cleanup:** `stack.py prune` removes only images that no pin references any more. Never a global prune.
11. **Disk and staging (H7):** with a block volume, Phase 2 moves Docker's `data-root` onto it. A fresh host has
    nothing to preserve, so it is recreated rather than migrated.

## As implemented (3 December 2026)

- `scripts/deploy/operate.py` holds the pure parts (gates, no-op rule, pin history, reconcile, deploy log, prune
  selection, backup and restore scripts and their result checks); `stack.py` runs them against the VM.
- **Stage reuse.** A changing stage (`configure`, `pull`, `up`) reports `reused` when it changed nothing: no managed
  path differs, no new image ID appeared, and the recreate generation equals the applied one with every container on
  its pinned digest and healthy. Checks (`pins`, `gates`, `images`, `utc`, `verify`) always run and report `checked`:
  a verification reused from an earlier run would prove nothing about now. Vault values are refreshed on every deploy
  (idempotent); a rotated value changes the generation, so `up` runs.
- **Published ports** follow Food Delivery `check_published_ports.py`: beyond loopback only the proxy's 80/443. Loopback
  binds are allowed (the stand-in identity publishes `127.0.0.1:8446` until Phase 10 removes it). The first gate run
  found `secrets-init` without a memory limit; it now has `32m`.
- **Backups** need H11a: `target.json` keys `maps_backup_bucket` and `maps_backup_namespace`. `backup` refuses with a
  named H11a failure until they exist. `backup --local` writes a dump and checksum on the VM only, and
  `restore-check latest --local` restores the newest one into a scratch database that runs no init scripts. That drills
  the restore path; it does not meet the off-VM requirement. Every drill failure is a named `failed:<stage>` line.
- **Boot order**: Docker restarts `unless-stopped` containers at boot without honouring `depends_on`. The systemd
  unit `maps-stack.service`, installed by `up`, stops the stack with compose at shutdown and starts it with compose
  `up --no-recreate --wait` at boot. Restart policies still recover a crash at runtime.
- **Deploy log** is rewritten from every deploy receipt (`operate.write_log`), not appended. A deploy that raises
  writes a receipt with the stages it reached, `failed_stage` and a named error.
- **Monitoring** (item 9) is not implemented in this pass; see the checklist.
