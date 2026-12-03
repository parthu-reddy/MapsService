# Phase 11 checklist

- [x] `stack.py deploy` with per-stage reuse. Live, 3 Dec 2026: `20261203T043524Z-deploy` (64/64), then
      `20261203T043834Z-deploy --expect-noop` (`expect_noop: true`: configure, pull and up reused, 0 pulled,
      0 recreated). The first live deploy raised at pull and left no receipt. A raising deploy now writes a receipt
      with `failed_stage` and a named error (never exception text), and the log is rewritten from every receipt
      (`operate.write_log`). Two runs were missing from this worktree's appended log because the Phase 9 session ran
      them from the main checkout and appended to that checkout's copy, while both share the evidence folder. 5/5 new guards
      shown red.
- [x] One rollout at a time: `up` holds an exclusive flock on `/opt/maps/runtime/.up.lock` (`8a2e3f9e0`; proven on
      the VM: a second run exits 3 with `rollout_in_progress`). The `034221Z-up-failure` it was written for most likely
      came from two sessions rolling out to this VM at the same time (this one and the Phase 9 session), not from a
      defect inside `stack.py`. The lock is kept because it guards against exactly that.
- [x] Running-digest check, `reconcile` and the deploy log. Live: `image:*` all ok in the deploy receipts;
      `reconcile` reported `undeclared: []`; `DEPLOY_LOG.md` lists all 5 deploy receipts. `deploy --rollback IMAGE`
      is unit-tested (`test_operate.Rollback`). It has not been run live, because there is no earlier pin to roll back to
      without changing production.
- [x] Deploy-time gates: published ports (Food Delivery loopback rule), memory limit per service, TZ per service, plus
      a remote UTC check per running container and the host. Unit tests in `tests/deploy/test_operate.py`. The first gate
      run found `secrets-init` without a memory limit (now `32m`).
- [ ] `backup` / `restore-check` to Object Storage — implemented; the upload is blocked on H11a (bucket, namespace,
      policy). The local drill passed: `backup --local` (`maps-20261203T044249Z.dump`, sha256 `d646a878…`, kept on the
      VM, not uploaded), then `restore-check latest --local` `evidence/deploy/oracle-staging/backup/20261203T045046Z-restore-check.json`
      (checksum verified, restored, schema version and row counts of 127 tables equal, scratch removed).
      The first drill showed only `remote_failed`. The script exited 1, which dropped its `failed:scratch_database`
      line. Failures are now named lines that end 0 and are judged by `restore_checks`.
      Root cause: the published PostGIS image cannot initialise a fresh volume. `Dockerfile.postgis` installed the
      init script as 0755, so `docker-entrypoint.sh` executed it instead of sourcing it, and initdb failed with exit 127.
      Fixed to 0644. Proven on the VM with the pinned image bytes: sourced, PostGIS 3.6.4 loaded. Guarded by
      `test_registry.PostgisInputs`. The scratch database now runs no init scripts.
      Rolled out: after PR #32 merged (`089e08c4c`, user approval), `publish-images` run 47041915954 rebuilt the images
      (pins `9111ef7ff`). `deploy` `20261203T052946Z` passed 64/64; because the pin set changed, every container was
      recreated. `deploy --expect-noop` `20261203T053154Z` then reused every stage, with 0 pulled and 0 recreated. A
      fresh-volume probe of the new pinned PostGIS image found the init script at mode 644; the entrypoint sourced it,
      init completed, and PostGIS 3.6.4 loaded.
- [x] `reboot-check` drill. The first run on 3 Dec 2026 FAILED:
      `evidence/deploy/oracle-staging/host/20261203T050311Z-reboot-check.json`. `host_setup_check`, every public check,
      sign-in and every `map:*` endpoint passed. `service:public`, `service:edge` and `map:profile_health` failed on
      restart counts. After the reboot, Docker restarts containers by restart policy and ignores compose
      `depends_on`. `public` refused to start 5 times ("public snapshot unavailable") until Martin answered, and `edge`
      restarted twice. Both then ran normally.
      Fix: the `maps-stack.service` boot unit (`stack.BOOT_UNIT`), installed and activated by every `up`. On shutdown
      it runs compose `stop`, which marks each container stopped, so the daemon leaves it down at boot. At boot it runs
      compose `up --no-recreate --wait`, which honours every `depends_on` condition. It uses `Wants=docker.service`, not
      `Requires=`: with `live-restore`, a daemon restart must not stop the stack. Its start takes the rollout lock with
      `flock -n -E 0`, so a deploy can activate it while holding the lock. That lock behaviour was proven on the VM:
      with the lock held the start returns 0 without running compose; with it free it runs compose; without `-E 0`
      the held case returns 1. `deploy` checks `boot_unit` (enabled and active), and `reboot-check` refuses to reboot
      without it. 7/7 mutations killed (`evidence/deploy/oracle-staging/mutations/phase11-boot`). Merged as PR #34 (`db295d0bf`).
      `stack.py up` installed the unit, which was enabled and active; its start returned at once because `up` held the
      lock. Re-run: `evidence/deploy/oracle-staging/host/20261203T064628Z-reboot-check.json` passed 40/40, including
      `boot_unit`. The VM journal shows the unit's compose `stop` at shutdown (06:43:50) and its compose start at boot
      (06:44:06, under `flock`). All 12 services report `restarts=0`.
      Correction: PR #34 said CI runs the two `flock` tests. CI (`foundation-checks`, `scripts/dev/ci.py`) does not run
      `tests/deploy` at all. The lock behaviour rests on the VM probe of the rendered command.
- [ ] Monitoring rules. Read Food Delivery `Deployment` `b066ead` `prometheus/`: Prometheus v3.13.4 with listed rule files,
      Alertmanager emailing over Brevo SMTP. Maps has no Prometheus or Alertmanager yet, and alert delivery needs a
      destination and credentials. Not implemented in this pass.
- [x] `prune` by pin reference. The first live dry run listed nothing, because Docker 29's containerd store prints no
      Digest column. The parser now reads the observed two-field shape and refuses unknown shapes (guard shown red).
      `prune --apply` removed exactly the 5 stale Maps images (`3691e26f`, `40b0b502`, `8365fb2e`, `965b66c5`,
      `d874e572`), and `verify` `20261203T044220Z` stayed green.
- [ ] H7 recorded; if a block volume is attached, re-run Phase 2 with `data_root` and redeploy.
- [x] Unit guards: 16/16 mutations killed (`tests/deploy/mutations/phase11.json`, receipt
      `evidence/deploy/oracle-staging/mutations/phase11/mutations.json`); `make deploy-test` (109) passes.
- [ ] Write `mistakes_and_improvements.md` for each completed phase from observed events, and add reusable lessons to
      `docs/development/COMMON-PITFALLS.md`.
