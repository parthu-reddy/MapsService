# Phase 3 validation (programmatic)

1. `python3 -m unittest tests.deploy.test_national_services_check tests.foundation.test_staging_e2e` — `route_latency` evaluation over recorded samples:
   passes on in-budget samples; fails on p95 > 300 ms, p99 > 800 ms, any 429/5xx, or an answer differing from the first
   (each planted).
2. On Oracle: `python3 scripts/deploy/national_services_check.py` exits 0 and its receipt has `route_latency: true` with
   per-phase p95/p99 and 120 samples; the JSON receipt is parsed, not grepped.
3. Against staging: `python3 scripts/e2e/staging.py` exits 0; `report.json` passes only with Playwright's own counts
   (expected > 0, no unexpected/flaky/skipped) — `tests.foundation.test_staging_e2e`.
4. Release logs after the check: every `country_directions` line has `error_kind` none and `attempts` ≤ 4.
