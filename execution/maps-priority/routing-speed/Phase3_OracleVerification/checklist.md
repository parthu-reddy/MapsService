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
- [x] Committed 08318eb58 (+ CI input fix d0607bcdb after foundation-checks 49066294902 failed on an ignored input, CP-110);
      `prepare` + `push` (serving file); shipped: foundation 49067049331, publish-images 49067877223, pins 58853f92f,
      deploy receipt 20261213T050314Z (70/70).
- [x] `national_services_check.py` passes on Oracle (20261213T051004Z): route_latency paced p95 147.0 / p99 152.7 ms,
      sequential p95 128.2 ms, 120/120 answers 200, no changed answers (before: p95 1119 ms, 39×429).
      First attempt 20261213T050714Z kept: one place search 504 (release_headers failed with it, no header on a 504);
      cause unknown, same pair once on 2026-12-06 right after a deploy. Receipt `receipts/20261213-after-fix.json`.
- [x] Staging E2E passes after the ship (20261213T050418Z, 2/2 projects).
- [x] mistakes_and_improvements.md written; handed back to P13-T011 (execution/maps-priority/p13-t011-oracle).
