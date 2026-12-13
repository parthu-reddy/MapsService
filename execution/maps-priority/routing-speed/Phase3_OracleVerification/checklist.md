# Phase 3 checklist

- [x] `route_latency` in `national_services_check.py`: probe on the VM through Caddy loopback, trusting only the
      installed origin certificate (hostname checked); `evaluate_latency` unit tests (planted: no p99, no identity,
      no sample count — red). Memory limits now read from compose (planted hard-coded limits — red).
- [x] Baseline on current staging (`receipts/20261213-baseline-before-fix.json`): fails — p95 1119 ms, 39/120 answers 429.
- [x] Staging E2E route journey `tests/e2e/staging/route.spec.ts` + `staging.config.ts` + runner `scripts/e2e/staging.py`
      (`tests/foundation/test_staging_e2e.py`); passes on chromium-desktop and chromium-android-emulated against current
      staging; 3 s answer ceiling seen red at 500 ms (2152 ms received).
- [ ] Observed once in five staging E2E runs: map stuck on "Checking public map resources…" then "signal timed out".
      Cause unknown; the spec now records unfinished and > 2 s requests so a recurrence names the resource.
- [ ] User go-ahead, commit, push; `national_services.py prepare` + `push`; ship-to-staging (images + deploy).
- [ ] `national_services_check.py` passes on Oracle with `route_latency`; receipt kept.
- [ ] Staging E2E passes after the ship.
- [ ] mistakes_and_improvements.md per phase; hand back to P13-T011.
