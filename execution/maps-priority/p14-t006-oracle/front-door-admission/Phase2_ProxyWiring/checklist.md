# Phase 2 checklist

- [ ] Write `validation.md`'s script (`tests/deploy/test_proxy_admission.py`) first, and watch it fail on the current Caddyfiles.
- [ ] Add the `order` line and both class blocks to `Caddyfile.cloudflare` and `Caddyfile.production.example`.
- [ ] Extend `test_caddyfile_ingress_invariants`: every `@gateway` request is in exactly one class, and admission comes before `reverse_proxy`.
- [ ] Run `caddy validate` on the rendered Caddyfile inside the Phase 1 image.
- [ ] Add the bounds test: active is at least 1.6× each measured 1x peak, and the queue bound gives a tile wait under 1 s at the measured capacity.
- [ ] Update TELEMETRY.md, COMMON-PITFALLS (new CP), and DECISIONS T21.
- [ ] Run the affected suites: `tests.deploy.test_public_ingress`, `test_operate`, `test_registry`, `test_stack_configure`; repository_guard; `scripts/dev/ci.py`.
