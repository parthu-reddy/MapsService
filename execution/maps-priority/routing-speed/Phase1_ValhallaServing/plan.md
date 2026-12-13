# Phase 1 — Valhalla serving configuration

## Problem
The served config is the graph's build config plus fixed overrides. The build config's `max_cache_size` is 64 MiB
(build-time policy caps it, `nationaltiles.ValidateRoutingRecipe`), and serving inherits it. Measured on the VM, the
route working set does not fit: every short route costs ~100 ms instead of ~23 ms. Valhalla also runs one worker thread
on 1 CPU, so the engine serves one request at a time.

## Design
- Serving overrides (added to the existing ones: `service_limits.status.allow_verbose`, `thor.clear_reserved_memory`,
  four `max_reserved_labels_count_*`):
  - `mjolnir.max_cache_size` = 1 GiB (1073741824).
  - `mjolnir.global_synchronized_cache` = true, so worker threads share one cache instead of one each.
  The build recipe and its 64 MiB cap stay unchanged; only the derived serving file differs.
- One derivation, two languages, one fixture:
  - Go: `countryrouting` derives the expected serving document from the pinned build recipe and refuses any other
    serving file (existing behaviour); the two new overrides join that derivation, and the original must carry
    `max_cache_size` and `global_synchronized_cache: false`.
  - Python: the derivation moves out of `scripts/national/serve_routing.py` into `scripts/national/valhalla_serving.py`
    (`derive(native) -> dict`, `write` command producing `.tools/national/india-routing/runtime/valhalla-serving.json`
    without starting any container). `serve_routing.py` imports it.
  - Shared fixture `internal/countryrouting/testdata/valhalla-native.json` and expected
    `internal/countryrouting/testdata/valhalla-serving.json`: the Go test and the Python test both derive from the
    first and must equal the second byte-for-byte after canonical JSON.
- Engine threads: `deploy/compose.production.json` valhalla `command` thread argument 1 → 2, `cpus` 1 → 2,
  `mem_limit` 1536m → 2048m (1 GiB shared cache + two threads' reserved labels; measured RSS 257 MiB warm).
  `routinggraph.CountryEngineSlots` (Phase 2) must equal the thread argument; a deploy test asserts it.
- Pins: `config/deploy/national-services.json` `serving_sha256` is updated to the regenerated file; `national_services.py
  prepare/push` ships it; `stack.py configure/deploy` restarts valhalla and release with the new file.

## Out of scope
Rebuilding the graph, changing the build recipe, or a tar extract (`tile_extract`): the cache change alone measured 4×.
