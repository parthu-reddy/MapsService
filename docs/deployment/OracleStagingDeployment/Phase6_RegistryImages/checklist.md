# Phase 6 checklist

- [x] Read the OCIR login, buildx and digest steps of the FoodDeliveryAppUI and ApiGateway workflows (1 Dec). Found that
      the ApiGateway workflow must not be used for Maps (it repins and prunes labouffe's gateway); Maps uses `maps/`.
- [x] Validation written before implementation (`validation.md`).
- [x] `publish-images.yml` (1 Dec): dispatch only, main only, foundation checks must have passed for the commit, every
      action pinned to a SHA, `maps/` paths only, Java built at the `java-integration.json` commits, bounded push with one
      retry, and pins committed by the one job that may write.
- [x] `deploy/Dockerfile.tools` (maps-db) and `deploy/Dockerfile.postgis`. The pinned PostGIS 3.6.4 is no longer in the
      main pgdg suite (only 3.7.0 on 1 Dec), so both packages are fetched from `trixie-pgdg-archive` by URL with the
      SHA-256 from that suite's index. Not yet built: the first CI run is the proof.
- [x] `scripts/deploy/pins.py` with tests in `tests/deploy/test_registry.py` (16 tests). Pins themselves appear after the
      first publish.
- [x] `stack.py` takes images only from pins; `up` runs `compose pull` and copies `maps-db` out of the tools image;
      `stack.py images` checks the running digest and platform per container.
- [x] Guard proofs watched failing, then reverted: a `food-delivery/` tag, an unpinned action, a `push` trigger, a removed
      digest check in `pins.py`, and a removed platform check.
- [x] Phase 3 build and transfer code deleted (`build`, `push`, `bundle`, `upload`, `load`, `missing`, `check`,
      `maps_db_tool`, `send_tool`, `tests/deploy/test_stack_images.py`). An AST scan found no remaining reference.
      Until the first pinned rollout, the server keeps running the Phase 5 images.
- [x] Registry moved to the Maps tenancy, `hyd.ocir.io/axboggo7hxqm/maps` (decision 2 revised, 1 Dec): workflow, config,
      pins guard (refuses `axekmbadoczl` and `food-delivery`), tests and docs. Guard watched failing with the labouffe
      registry planted in the workflow and in the config, then restored; `make deploy-test` 53/53.
- [x] H6a GitHub secrets present (names verified with `gh secret list`, 1 Dec).
- [x] H6a pull-only token placed on the VM by the user (`registry_login.py`, 1 Dec). Pull of a published image worked
      (linux/arm64); a push was refused "not authorized".
- [x] Publish: run 46638055649 failed in both Java jobs and run 46641773611 failed in the gateway job (failures kept;
      CP-085). Fixes: IdentityService pinned to main `4754998` (stale `openapi.json` at `60793156`); ApiGateway
      `438e3df`, a test-only fixture fix, proven 3/3 on ubuntu-24.04-arm (run 46647834894). Run 46649497318 passed every
      job and committed the pins (`e27e7a55f`); `pins.py --check` exit 0.
- [x] First pinned rollout (1 Dec, 12:52 UTC): `configure` and `up` passed with 11/11 service checks, and
      `images --check` exited 0 with all 10 containers on their pinned digest and linux/arm64
      (`evidence/deploy/oracle-staging/images/20261201T125432Z-images.json`). `verify` passed 13/13 through the tunnel
      (`.../stack/20261201T125319Z-verify.json`).
- [x] After the rollout: removed `.tools/deploy/oracle-staging/outbox` (empty) and `images.json` on the Mac. On the server,
      removed by ID the 8 images no container used: the 3 Phase 3 `maps-staging/*`, `mapsservice/postgis`, the
      Docker Hub `redis` and `caddy`, and two pull-test tags. No prune. Status 11/11 and images 10/10 again afterwards.
- [x] Merged Java `main` rebuild (1 Dec): re-pinned ApiGateway to `7a127e66cc76fb6fe7c75e4e171d197996c73c1a`,
      kept IdentityService at its unchanged current `main` `475499843ed90e827d714919bce6c383e320026f`, and left
      Deployment unchanged. MapsService commit `cd7c7bbf2` passed `make deploy-test` (54 tests plus plan validation;
      Homebrew OpenSSL 3 supplied the required `x509 -ext`) and foundation-checks run `46678550331`.
- [x] Publish run `46680882266` (1 Dec): gate, app, postgis, gateway, identity, mirrors and pins all passed. Both Java
      jobs ran their full test suites on `ubuntu-24.04-arm`. The pins job committed `3e86f9d3c`; `git pull` then
      `python3 scripts/deploy/pins.py --check` exited 0 for all seven pins.
- [x] Second pinned rollout (1 Dec, 16:07 UTC): the initial combined configure/up command hit the local tool timeout;
      the retained image check `20261201T160457Z-images.json` failed 8/10 because the interrupted configure had left
      the old image references on the server. A separate configure completed with all checks passing, then up passed
      11/11 (`.../stack/20261201T160911Z-up.json`). Images passed 10/10 on the pinned digests and linux/arm64
      (`.../images/20261201T160923Z-images.json`), and verify passed 13/13
      (`.../stack/20261201T161020Z-verify.json`).
- [x] Cleanup after the Java rebuild: resolved image IDs directly from every container, refused used IDs, and removed
      six unused images by ID (old app/postgis/gateway/identity/tools plus the unused newly pulled tools image).
      No prune. The retained first cleanup attempt made no deletion because tag-only references could not resolve;
      resolving container `.Image` IDs fixed the safety check. Status 11/11 and images 10/10 again afterwards
      (`.../images/20261201T161209Z-images.json`).
