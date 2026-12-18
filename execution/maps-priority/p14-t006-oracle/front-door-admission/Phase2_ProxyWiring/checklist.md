# Phase 2 checklist

- [x] Write `validation.md`'s script (`tests/deploy/test_proxy_admission.py`) first, and watch it fail on the current Caddyfiles.
- [x] Add the `order` line and both class blocks to `Caddyfile.cloudflare` and `Caddyfile.production.example`.
- [x] Extend `test_caddyfile_ingress_invariants`: every `@gateway` request is in exactly one class, and admission comes before `reverse_proxy`.
- [x] Run `caddy validate` on the rendered Caddyfile inside the Phase 1 image.
- [x] Add the bounds test: active is at least 1.6× each measured 1x peak, and the queue bound gives a tile wait under 1 s at the measured capacity.
- [x] Update TELEMETRY.md, COMMON-PITFALLS (new CP), and DECISIONS T21.
- [x] Run the affected suites: `tests.deploy.test_public_ingress`, `test_operate`, `test_registry`, `test_stack_configure`; repository_guard; `scripts/dev/ci.py`. 142 tests OK (1 explicit skip: the in-image check without an image named; run separately and passed). Local ci.py exit 0, 20 stages.

Notes on the implementation (18 Dec 2026):
- Admission sits in a `route` block inside `handle @gateway` instead of a global `order` line. The global options
  stay unchanged, so the client-ip contract fixture, which runs the pinned image on the options block, is unaffected.
- The in-image check uses `caddy adapt` and asserts two `maps_admission` handlers. It fails on stock Caddy.
