# Phase 1 validation (programmatic)

All run from the repository root. Each was first seen red with its defect planted.

1. Go derivation against the shared fixture:
   `GOTOOLCHAIN=local .tools/go/go1.27.5-darwin-arm64/go/bin/go test ./internal/countryrouting -run 'TestServingDerivation'`
   — asserts derived == `testdata/valhalla-serving.json`, cache 1 GiB, synchronized cache true, and refusal of a serving
   file with any other value (planted: 64 MiB serving file, missing original key).
2. Python derivation against the same fixture:
   `python3 -m unittest tests.national.test_valhalla_serving`
   — parses both fixtures with `json`, asserts `derive(native) == expected`; asserts the regenerated runtime file equals
   `derive(<pinned graph valhalla.json>)` and its SHA-256 equals `config/deploy/national-services.json` `serving_sha256`.
3. Compose ↔ Go slots:
   `python3 -m unittest tests.deploy.test_national_services`
   — loads `deploy/compose.production.json` with `json`, asserts valhalla `command[1] == str(CountryEngineSlots)` where
   the constant is read from `internal/routinggraph/regional.go` by an exact `const CountryEngineSlots = N` match, and
   `cpus >= slots`, `mem_limit == "2048m"`.
4. Shipment pins: `python3 scripts/deploy/national_services.py prepare` exits 0 (every pin, including the new serving
   hash, verifies).
