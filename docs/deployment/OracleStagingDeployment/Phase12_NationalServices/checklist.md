# Phase 12 checklist

- [x] Deep-dive of browser path, release service, gateway routes, capabilities, retained national builds and VM/Mac
      resources (3 Dec 2026; facts and sources in `plan.md`).
- [x] User decision recorded: real all-India search, postal and routing on staging (`docs/development/INPUT-DECISIONS.md`).
- [x] Validation script `scripts/deploy/national_services_check.py` written and seen red against the current site
      before any change: all 13 checks false (`evidence/deploy/oracle-staging/national/20261203T124323Z-check.json`).
- [x] 1 Production release mode in `internal/releasestartup` + `internal/nationalrelease`; regional_development national
      path deleted; `scripts/regional/run.py --national-config`; Go tests (commit `a718d28c3`). Guards seen red: nationalrelease
      adjacency symmetry, production-mode WebDirectory check.
- [x] 2 `maps/release` and Valhalla images published and pinned (publish-images run 47114204580, pin commit `b781625e1`:
      release `a718d28c3`, Valhalla 3.9.1 arm64 mirror).
- [x] 3 `national_services.py prepare|push|check`; admission list extended (`POSTAL_ADMITTED_SOURCES`; non-admitted
      source refusal seen red). Prepare `20261203T125955Z-services-prepare.json` (5,606 files, 5.51 GB); push
      `20261203T131014Z` sent 5,507,640,938 B in 2,669 s and re-verified every hash on the VM. The first two pushes failed
      (stdin ran as the script, then `df` on a missing directory), CP-094.
- [x] 4 Compose `valhalla` (1536m, 1 CPU, measured 29 Oct) and `release` (1024m, 1 CPU; re-measure after deploy);
      generation covers `__RUNTIME__/release` and the national manifest; `tests/deploy` green.
- [x] 5 ApiGateway `/api/v1/release/**` policies: https://github.com/parthu-reddy/ApiGateway/pull/7 (commit `0e5461b6`,
      `mvn -o test` 162/0; admitting `/offices` seen red). Merged 3 Dec 2026 at the user's request after a clean
      `mvn -B clean package -Pci-tests` (162/0) on the head; main `8fce0d0b` has the head's exact tree, and
      `deploy/java-integration.json` now pins it.
- [x] 6 Edge capabilities from the release `/status` (`internal/edge/national.go`); unit tests, mapping guard seen red.
- [x] 7 Search panel honours capabilities; attribution notices validated (`tests/map` 75/75, guard red); over-budget routes show a TOO_COMPLEX message.
- [x] 8 Deploy; `stack.py verify` and `national_services_check.py` green; memory under budget.
      - Deploy `20261203T140135Z` was green. Its check `20261203T140412Z` failed only `limits`: a 3,946 km route
        (50,133 vertices, above the 32,000 budget) answered 503. Fixed in `b27aac219` (422 TOO_COMPLEX).
      - Redeploy `20261203T142928Z`: verify failed 3 map checks after a timeout, and verify `20261203T143056Z` timed
        out. Cause unknown (no slow or error lines in the public/proxy logs). Tiles timed at ~1 s right after, and
        verify `20261203T143330Z` was all green.
      - Check `20261203T143504Z` stopped on a ConnectionResetError after bootstrap. Check `20261203T143747Z`: all 13
        green. Release peak 244–270 MiB of 1024m, Valhalla 578 MiB of 1536m, 0 restarts, host 21.9 GiB available.
      - Guards seen red, then restored: tampered graph hash → `artifacts` false
        (`20261203T143854Z-guard-artifacts.json`); release-discovery policy removed →
        `MapsGatewayConfigurationTest.nationalReleaseAdmitsOnlyTheSetsExactAnonymousPaths` fails ("bootstrap").
        The red baseline `20261203T124323Z` had `bootstrap` false while the gateway lacked the policy.
      - After the PR #7 merge (gateway `8fce0d0b`, pins `aed646f08`): deploy `20261203T160747Z` stopped at the secrets
        fetch with a bare `remote_failed`. Vault and CA steps both exited 0 when rerun; the cause is unknown. The step
        now reports its own name and exit code (`fdffc6766`). Redeploy `20261203T161541Z` and check
        `20261203T161759Z` were green.
- [x] Browser check on maps.labouffe.in (agent, 3 Dec 2026, in-app browser). PIN 560016 found and its boundary and
      neighbours drawn in east Bengaluru. "Mysuru" search found the city and moved the map there. Two routing
      failures that the 13/13 API check had missed were fixed and redeployed:
      - A stop more than 50 m from a road (the Mysuru settlement point) answered 503 "temporarily unavailable"
        (Valhalla 171). It is now 422 NO_NEARBY_ROAD with a "move it next to a road" message (`2303c7441`, deploy
        `20261203T164730Z`).
      - Every successful route was refused as "inconsistent": the coverage release id was not UUIDv4 (`a2c941b46`,
        deploy `20261203T171634Z`).
      - The check now runs the browser's own validator (`browser_accepts_route`) and an off-road stop (`limits`).
        Each was seen red on the previous deploy. Check `20261203T171840Z`: 14/14 green.
      - After the fix, Bengaluru (77.5946, 12.9716) → Mysuru (76.6528, 12.3110) drew via Ramanagara and Mandya in the
        browser. Lesson: CP-095.
- [x] National Nominatim (address/POI search). Build host decided 3 Dec 2026: the Oracle VM (H12a option 2,
      `docs/development/INPUT-DECISIONS.md`). VM at decision: 4 CPU, 20 GiB RAM available, 80 GB free on
      `/opt/maps/data`. Built, measured and served 4 Dec 2026 (agent). Receipts are in
      `evidence/deploy/oracle-staging/national-search/`.
      - Build: `scripts/deploy/national_search.py send|start|status|seal|corpus` runs `national_search_build.sh` in
        Nominatim 5.3.2 (`mediagis/nominatim@sha256:71ffe5c5…`) as owned container `maps-search-build`. No network,
        `--no-updates`, resumable, with a free-space watchdog at 8 GiB reserve + 2 GiB. Watchdog, full build and
        resume were proved on a tiny fixture on the VM first (`20261204T002130Z-guard-disk-reserve-tiny.json`).
      - Measured:
        - Source upload: 1,711,013,503 B in 697 s, SHA verified.
        - OSM file import: 87.5 min (nodes 16 min, ways 51 min, disk-bound; relations 3.5 min).
        - Lowest free space: 45.6 GB, about 35.4 GB above the start.
        - Load: 30 min. Postcodes: 2.5 min.
        - Indexing: CPU-bound. At 2 CPUs about 635 rows/s, then 1,930 rows/s after the user raised the build to 4
          CPUs / 4 threads at low CPU weight (4 Dec, clean stop and `--continue indexing`). Finished 05:23 UTC.
        - Post-process and checks: 22 min. Build total: 5 h 14 min, exit 0, `check-database` OK.
        - Real memory about 1 GB (`memory.stat` anon); `memory.peak` reads the 4 GiB cap from page cache.
      - Sealed (`20261204T054738Z-seal.json`, manifest `9cef3635…32cf`): 10,725,982 placex rows (0 pending),
        1,965,733 search names, 16.18 GB database (17.28 GB directory). 63.7 GB free afterwards.
      - Served: compose `nominatim` (3 GiB, 2 CPU, read-only, uid 100, app network only). It refuses a database whose
        marker differs from the manifest. The release service answers search, `features/{id}`, reverse and the new
        `pois` (radius ≤ 10 km) from it. Capabilities `search_kind` is `osm_addresses_places_and_pois`, and the ODbL
        notice covers address and POI search. Commits `b051012f0` (pins `cad234541`, publish-images run 47281513313),
        `12206b501` and `0d52d535a`.
      - Checks:
        - New `address_search`, `poi_search` and `browser_accepts_search` were seen red on the previous site
          (`20261204T061921Z`).
        - Go: seven geocoder mutations each seen failing.
        - Browser validator: refuses a tampered live page (bad id, coordinates) and a changed detail.
        - Final deploy `20261204T071951Z`: 76/76.
        - National check `20261204T072640Z`: 17/17. 20/20 addresses; POIs 10, 10, 8, 1, 2, 7 within 1 km; 30/30
          places. 26 pages and 3 details accepted by the browser's validator.
        - Memory peaks: nominatim 587.6 MiB, release 83.3 MiB, Valhalla 642.1 MiB. Host available 20,921 MiB.
      - First failures kept:
        - Deploy `20261204T063936Z`/`064210Z` (bare remote_failed) named by a new trap at `070507Z`: the CA-key
          scan's `find` exits 1 under pipefail. Fixed in `0d52d535a`.
        - `071443Z` `vault_fetch_rc_1` (cause not recorded; the retry passed).
        - Check `072234Z`: one dropped HTTPS connection; the rerun passed.
      - Browser (4 Dec, in-app): "MG Road, Bengaluru" lists five Mahatma Gandhi Road results in Bengaluru. Choosing
        the first moves the map there. Nearby cafés at 77.5946, 12.9716 list 10 cafés within 1 km. The national
        intro sentence was corrected (it said addresses and POIs were not available). Lesson: CP-097.
- [x] `mistakes_and_improvements.md` after the phase completes.
