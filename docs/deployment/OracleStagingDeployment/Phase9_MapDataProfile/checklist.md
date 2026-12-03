# Phase 9 checklist

- [x] Enumerate every function the two harness stacks contribute (AST walk of both files, 3 Dec 2026) and map each one:
      | Harness function | Where it went |
      |---|---|
      | p15 `prepare_public` | `stack_build.prepare` (admission before copy, origin binding, public/assets documents) |
      | p15 `build_public_images` | `publish-images.yml` `public`/`assets` steps (images are built only by the workflow) |
      | p15 `write_environment` (public/assets/martin images, Martin DSN) | `pins.IMAGES` + `stack.environment`; DSN in VM `secrets.env` (`vault_secrets.sh`) |
      | p15 `relay_database` (Martin role and grants) | `stack.UP_SCRIPT` `martin_runtime`, Vault password |
      | p15 `compose_command` (`--profile map-data`, Martin snapshot mount) | `stack.COMPOSE`, `compose.production.json` |
      | p15 `prepare_review_credentials`, `write_config` (`reviewed_machine_exports`), release-admin `enable_release_admin` | test-only: publisher seeding and release administration drive acceptance procedures against the stand-in identity, which production does not run (Phase 10) |
      | p15 `up` routing-fixture load (`local_routing_fixture`) | test-only: Phase 9's goal is the map; routing graph admission is a separate gate |
      | `run`, `docker`, `owned_containers`, `down`, release-admin `containers`, `up`, `down` | harness process plumbing; `stack.py`/`remote.py` already own these |
- [x] Implement the promoted functions (`scripts/deploy/stack_build.py`); `local_identity_stack.web()` now calls
      `stack_build.check_prepared`. The harness files are byte-identical (`git diff` empty).
- [x] Unit tests (`tests/deploy/test_map_data.py`, 14): admission refusal (admitted, absent, non-synthetic, string
      flags, non-object, non-JSON), refused fixture never copied, `configure` refuses before build/listing/place, pinned
      fixture hashes, symlinks refused, release hash equals the `internal/mapassets/assets.go` formula, transfer reuse by
      hash, Martin role and mount, `map:*` checks named False offline. 8/8 mutations killed
      (`tests/deploy/mutations/phase9.json`, receipt `evidence/deploy/oracle-staging/mutations/phase9/mutations.json`).
      `make deploy-test` (91), `repository_guard.py`, `make contracts-check` pass.
- [x] Publish `maps/public`, `maps/assets`, `maps/martin`. The workflow and pin-list change merged to `main` as PR #31
      (`51c6469c`, user approval 3 Dec 2026); `publish-images` run 47026394944 built and pinned them (pins commit
      `2789e3463`). A second dispatch on `2789e3463` stopped at the gate (no `foundation.yml` run for a pins-only commit);
      harmless, since 47026394944 had already published.
- [x] Deploy with synthetic data, 3 Dec 2026, in order (`DEPLOY_LOG.md` lists every receipt). Two sessions rolled
      out to the VM during this window, and the receipts below come from both:
      1. The first `deploy` (03:28 UTC) raised at pull with `MAPS_MARTIN_DSN: required` and left no receipt, because
         `secrets.env` was refreshed after pull. Fixed: `maintain_secrets` runs before pull (`90135daea`,
         `test_operate.Order`), and a
         raising deploy now writes a receipt naming the stage it stopped in (`test_operate.DeployLog`).
      2. `20261203T033356Z-deploy` FAILED. Every service was recreated, and `public` restarted once because it started
         before Martin was ready. `sign_in`, `revoked_like_unknown`, `origin_closed` and the `map:*` checks failed
         right after the recreate.
      3. `20261203T033556Z-deploy` FAILED on `service:public` and `map:profile_health`, from the restart count kept
         from step 2. Added the Martin `/health` healthcheck and the `public` → `service_healthy` dependency (`93be5c4d5`).
      4. Three `up` runs failed (`20261203T033904Z`, `034221Z`, `034304Z-up-failure`). Compose reported "dependency
         martin failed to start … No such container" and left services Created. Isolated VM probes did not reproduce
         it. Two sessions were rolling out to this VM at the same time, and the `034221Z` diagnostics show containers
         created before that run's own database step, so the overlap is the most likely cause (not proven). `up` now holds
         an exclusive VM lock (`8a2e3f9e0`): a second rollout exits 3 with `rollout_in_progress`. A plain `up --no-deps` of the rest recovered the stack.
         `20261203T034629Z-deploy` then passed with `up` reused.
      5. Martin now starts in its own step (`STARTED_FIRST`), and compose `up` stderr goes to `up-compose.log`.
         `20261203T042801Z-up`, then the forced recreate `20261203T043101Z-up`.
      6. Passing: `20261203T043524Z-deploy` (64/64 checks, every `map:*` ok), then `20261203T043834Z-deploy
         --expect-noop` (configure, pull and up reused; 0 pulled; 0 recreated), then `verify` `20261203T044220Z`
         after `prune --apply`.

      Guard proof live: `configure --fixtures` on a copy marked `production_admitted: true` exited 1 ("map data
      refused") with no remote call.
- [ ] Visual check of the rendered map (user observation).
- [ ] H6 recorded before any non-synthetic data is prepared for this host (optional; none requested).
