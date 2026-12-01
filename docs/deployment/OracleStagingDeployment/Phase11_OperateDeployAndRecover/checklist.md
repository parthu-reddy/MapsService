# Phase 11 checklist

- [ ] `stack.py deploy` with per-stage reuse; a second run reports every stage `reused`.
- [ ] Running-digest check, rollback from pin history, `reconcile`, and the deploy-log line.
- [ ] Deploy-time gates: published ports, memory limit per service, UTC per image; unit tests for each.
- [ ] `backup` / `restore-check` to Object Storage (after H11a); first backup and restore drill.
- [ ] `reboot-check` drill.
- [ ] Monitoring rules chosen after reading the Food Delivery `prometheus/` layout; one alert proven to fire.
- [ ] `prune` by pin reference.
- [ ] H7 recorded; if a block volume is attached, re-run Phase 2 with `data_root` and redeploy.
- [ ] Write `mistakes_and_improvements.md` for each completed phase from observed events, and add reusable lessons to
      `docs/development/COMMON-PITFALLS.md`.
