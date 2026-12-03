# Phase 11 checklist

- [ ] `stack.py deploy` with per-stage reuse; a second run reports every changing stage `reused`
      (`deploy --expect-noop`). Implemented and unit-tested; the live run waits for the Phase 9 image pins.
- [ ] Running-digest check, rollback from pin history, `reconcile`, and the deploy-log line. Implemented
      (`images --check` existed; `deploy --rollback IMAGE`, `reconcile [--apply]`, `DEPLOY_LOG.md` appended by `deploy`);
      live runs wait for the Phase 9 pins.
- [x] Deploy-time gates: published ports (Food Delivery loopback rule), memory limit per service, TZ per service, plus
      a remote UTC check per running container and the host. Unit tests in `tests/deploy/test_operate.py`. The first gate
      run found `secrets-init` without a memory limit (now `32m`).
- [ ] `backup` / `restore-check` to Object Storage — implemented; blocked on H11a (bucket, namespace, policy).
      `restore-check --local` drill after the next live deploy.
- [ ] `reboot-check` drill — implemented; runs after the Phase 9 rollout so it checks the final stack.
- [ ] Monitoring rules. Read Food Delivery `Deployment` `b066ead` `prometheus/`: Prometheus v3.13.4 with listed rule files,
      Alertmanager emailing over Brevo SMTP. Maps has no Prometheus or Alertmanager yet, and alert delivery needs a
      destination and credentials. Not implemented in this pass.
- [ ] `prune` by pin reference — implemented (dry run by default, `--apply` removes); live run after the rollout.
- [ ] H7 recorded; if a block volume is attached, re-run Phase 2 with `data_root` and redeploy.
- [x] Unit guards: 16/16 mutations killed (`tests/deploy/mutations/phase11.json`, receipt
      `evidence/deploy/oracle-staging/mutations/phase11/mutations.json`); `make deploy-test` (109) passes.
- [ ] Write `mistakes_and_improvements.md` for each completed phase from observed events, and add reusable lessons to
      `docs/development/COMMON-PITFALLS.md`.
