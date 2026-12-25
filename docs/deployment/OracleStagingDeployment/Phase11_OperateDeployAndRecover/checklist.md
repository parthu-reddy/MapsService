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
      is unit-tested (`test_operate.Rollback`). Live drill 3 Dec 2026 on `assets` (earlier pin from git history `51c6469c1`,
      a different digest, no data): `deploy --rollback assets` `20261203T073013Z-deploy` passed all checks (`pull: reused`,
      the older image was still on the VM); the pin file was restored with `git checkout`; `deploy` `20261203T073449Z`
      rolled forward and passed; `deploy --expect-noop` `20261203T073706Z` reused every changing stage, 0 pulled, 0 recreated.
      Observed: one image's pin changes `compose.env`, whose content is in the recreate generation, so both deploys
      recreated 12 of 13 containers (all but `secrets-init`), the database included. A one-image rollback is a stack-wide
      restart; a per-service generation is a possible improvement, not implemented. Also: `images --check` 13/13,
      `reconcile` `undeclared: []`; `prune` dry run listed 7 unreferenced digests (the rolled-back assets image among
      them), `prune --apply` removed exactly those 7, a second dry run listed none, and `verify` passed.
- [x] Deploy-time gates: published ports (Food Delivery loopback rule), memory limit per service, TZ per service, plus
      a remote UTC check per running container and the host. Unit tests in `tests/deploy/test_operate.py`. The first gate
      run found `secrets-init` without a memory limit (now `32m`).
- [x] `backup` / `restore-check` to Object Storage — 25 December 2026: `maps-20261225T031436Z.dump` (5.1 MB, sha256 `6832bdeb…`)
      and its journal uploaded in 9 s; `restore-check latest` from the bucket passed (checksum verified, restored, schema version
      and row counts of 92 tables equal, scratch removed): `evidence/deploy/oracle-staging/backup/20261225T031504Z-restore-check.json`.
      `backup-schedule` then installed the hourly timer: `backup_timer` and `backup_recent` pass.
      Before the bucket existed (3 December): the local drill passed: `backup --local` (`maps-20261203T044249Z.dump`, sha256 `d646a878…`, kept on the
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
      destination and credentials. Not implemented (re-read 3 Dec 2026). From source: the Go services answer an internal
      `GET /metrics` (`internal/platform/server/server.go`, request counts and elapsed sums only), but container restart
      counts, origin-certificate days left and disk use have no exporter in the stack (no node_exporter, cAdvisor or
      textfile collector; no promtool or PyYAML on the Mac to validate rules). A rule file over metrics nothing emits
      would never fire, so none was written. User decisions needed: whether to run Prometheus and Alertmanager on the
      VM, which exporters, and the alert destination and credentials (Brevo SMTP in Food Delivery). To port once decided:
      `prometheus.yml` with explicit `rule_files`, and a validator that every alert carries a `runbook_url` and the set
      cannot silently empty (`validate_prometheus_rules.py`).
- [x] `prune` by pin reference. The first live dry run listed nothing, because Docker 29's containerd store prints no
      Digest column. The parser now reads the observed two-field shape and refuses unknown shapes (guard shown red).
      `prune --apply` removed exactly the 5 stale Maps images (`3691e26f`, `40b0b502`, `8365fb2e`, `965b66c5`,
      `d874e572`), and `verify` `20261203T044220Z` stayed green.
- [x] H7 recorded; block volume attached, Phase 2 re-run with the volume and redeployed. Staging designation provided
      3 Dec 2026 (`docs/development/INPUT-DECISIONS.md`, item 1). Volume: 100 GB iSCSI, WWN `0x60eb6d9362094c1a8af7c90f208bc1fe`
      (`/dev/sdb`, verified empty first), ext4 label `maps-data`, UUID `1d144b0b-cfcf-419d-9336-f5248e47723a`, fstab by UUID
      (`defaults,noatime,nofail,_netdev`), mounted at `/opt/maps/data`; Docker `data-root` `/opt/maps/data/docker`, containerd
      `root` `/opt/maps/data/containerd`. Receipts: `evidence/deploy/oracle-staging/host/20261203T102456Z-converge.json`,
      `20261203T102517Z-check.json` (19/19), deploy `evidence/deploy/oracle-staging/stack/20261203T103203Z-deploy.json` (67/67).
      Mount at boot proven 3 Dec 2026: `stack.py reboot-check` `evidence/deploy/oracle-staging/host/20261203T112712Z-reboot-check.json` (42/42; boot id `a9a32d7c…` → `73d5723f…`, up 11:24:23 UTC); after it `/dev/sdb` ext4 was mounted on `/opt/maps/data`, DockerRootDir `/opt/maps/data/docker`, host check `20261203T112447Z-check.json` 19/19 including `data_volume` and `data_roots`, all 12 containers up and healthy, the site answering 200. First failure kept: deploy
      `20261203T102656Z-deploy.json` (database unhealthy: containers had kept running through the Docker stop under
      `live-restore`, so the copied volumes were not clean). Repaired by stopping all containers and re-copying
      `volumes/` from the untouched originals before the deploy that passed. The converge step now stops every container
      and refuses to copy while any container or `containerd-shim` still runs (test
      `test_data_volume_move_stops_every_container_before_copying`, seen red without the fix). Left on the boot disk
      after the move: `/var/lib/docker.premove` (60 KB, read 3 Dec 2026); both databases healthy.
- [x] Unit guards: 16/16 mutations killed (`tests/deploy/mutations/phase11.json`, receipt
      `evidence/deploy/oracle-staging/mutations/phase11/mutations.json`); `make deploy-test` (109) passes.
- [ ] Write `mistakes_and_improvements.md` for each completed phase from observed events, and add reusable lessons to
      `docs/development/COMMON-PITFALLS.md`.
      Status 3 Dec 2026: Phases 1-8 have theirs; Phases 9, 10 and 11 still have open items (user observation, H10a, H7,
      H11a, monitoring), so by the rule they get theirs when each is finished. Lessons from Phases 9 and 11 are CP-089,
      CP-090 and CP-091 in the index.
