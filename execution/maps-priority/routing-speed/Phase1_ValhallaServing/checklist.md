# Phase 1 checklist

- [x] Validation written first (validation.md); Go and Python derivation tests seen red before the serving file and
      constants changed (planted: 64 MiB constant, synchronized cache off, Python 512 MiB constant).
- [x] `internal/countryrouting/testdata/valhalla-native.json` copied from the pinned graph's `valhalla.json`;
      expected `valhalla-serving.json` derived. Diff against the old serving file: only `max_cache_size` and
      `global_synchronized_cache`.
- [x] Go: `countryrouting.DeriveServing` (cache 1 GiB, synchronized cache), used by `Open`; refuses a recipe that lacks
      the keys or already carries an override. `TestServingDerivationMatchesSharedFixtureAndRefusesOtherDocuments`.
- [x] Python: `scripts/national/valhalla_serving.py` (`derive`, `write`); `serve_routing.py` imports it;
      `tests/national/test_valhalla_serving.py` (6 tests, incl. Go/Python constant agreement and the pinned file).
- [x] Regenerated `.tools/national/india-routing/runtime/valhalla-serving.json`; `serving_sha256`
      2118c943… → cd8f1749ed54389fd8b9058adc8d1a88fc0925536d76765071d9d004c8c1f4a0.
- [x] Compose valhalla: threads 2, cpus 2, mem_limit 2048m; `ValhallaEngine` test ties threads to `CountryEngineSlots`
      (planted: slots 3, mem 1536m — both red).
- [x] Affected unit/contract tests pass locally (no timing locally).
- [ ] Shipped and measured on Oracle (Phase 3).
- [ ] mistakes_and_improvements.md after Phase 3 acceptance.
