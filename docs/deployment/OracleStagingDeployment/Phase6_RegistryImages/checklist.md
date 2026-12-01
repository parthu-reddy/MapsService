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
- [ ] H6a pull-only token placed on the VM.
- [ ] First dispatched publish; first pull on the VM; native architecture and digest check green.
- [ ] After the first pinned rollout: delete `.tools/deploy/oracle-staging/outbox` and `images.json` on the Mac, and the
      loaded-but-unpinned images on the server (`docker image prune` is not used; remove by ID).
