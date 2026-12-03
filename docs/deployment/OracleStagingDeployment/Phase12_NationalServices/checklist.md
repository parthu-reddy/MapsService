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
- [ ] National Nominatim (address/POI search): build host decided 3 Dec 2026, the Oracle VM (H12a option 2,
      `docs/development/INPUT-DECISIONS.md`); build, measurement and serving pending. VM at decision: 4 CPU, 20 GiB
      RAM available, 80 GB free on `/opt/maps/data` (~72 GB above the 8 GiB reserve).
- [ ] `mistakes_and_improvements.md` after the phase completes.
