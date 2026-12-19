# Phase 1 checklist

- [x] Generator profile `p14-t017`, `drillInstants()`, `validDrills()`, burst loop with immediate retries; burst rows
      apart from the rated tallies.
- [x] `oracle_load.side_argument()` with `{label}` and `{at}`.
- [x] `p14_oracle.py` procedure P14-T017, `drill_instants()`, `cache_drill_facts()`, evaluate() drill assertions,
      `cloudflare_check()`, side outputs routed.
- [x] `scripts/performance/cache_drill.py`.
- [x] `record.py` gates 1–9.
- [x] Tests: `tests/performance/test_p14_t017_t018.py` (CacheDrillScript, Recorder17) and the two P14-T017 tests in
      `tests/performance/p14-load.test.mjs`. Passing.
- [x] Planted defects `tests/performance/mutations/p14_t017.json`: every one killed. First run
      `evidence/P14/P14-T017/mutations/20261217T152817Z`: 15 of 17 killed. `generator_accepts_unordered_instants` was a
      syntax break in the spec itself, so the spec was fixed. `record_g7_private_needs_no_no_store` survived because no fixture
      read said `private` without `no-store`, so `break17_g7_storable` was added. Selective retry `20261217T153006Z`: both
      killed.
- [x] Affected suites: `unittest discover tests/performance` 206 OK; `p14-load.test.mjs` 21/21; repository_guard passed.
- [x] K10 (18 Dec 2026): `area_get` 0 in the burst; the retry test now uses tile refusals; Recorder17 checks the
      private-read rule directly. Planted defects rerun: 17/17 killed
      (`evidence/P14/P14-T017/mutations/20261218T112308Z`).
- [ ] Phase 2.
