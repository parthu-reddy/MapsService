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
   principal (H11a), with SHA-256, and keeps the newest 14. `restore-check <backup>` restores into a scratch PostGIS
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
