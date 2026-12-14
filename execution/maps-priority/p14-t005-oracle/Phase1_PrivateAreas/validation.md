# Phase 1 validation

All of these are programmatic. Each one is seen red with a planted defect before it counts.

1. `go test ./internal/areas ./internal/privateareas` passes. The new tests are:
   - `TestAdmittedCoverageCoversAcrossCellSeams`
   - `TestCoverageKindMustMatchConfig`
   - `TestCoverageCellBound`
2. `python3 -m unittest tests.deploy.test_area_coverage tests.deploy.test_private_features_check` passes.
3. `area_coverage.py check` on the VM proves three things:
   - the loaded cell hashes equal the build manifest;
   - the union of the cells equals the union of the source boundaries (`ST_SymDifference` area 0 at 1e-9° snap);
   - every PIN centroid in `national_services_check.py`'s 36-PIN sample is covered.
4. `stack.py verify` passes and includes the `private_features` checks. A deploy with the env removed makes it fail.
