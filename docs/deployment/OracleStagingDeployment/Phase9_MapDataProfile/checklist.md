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
- [ ] Publish `maps/public`, `maps/assets`, `maps/martin` (needs this change on `main`: `publish-images.yml` publishes
      only from `main`; merge approval asked 3 Dec 2026).
- [ ] Deploy with synthetic data; `verify` `map:*` green; guard proof `configure --fixtures <admitted copy>` refused live.
- [ ] Visual check of the rendered map (user observation).
- [ ] H6 recorded before any non-synthetic data is prepared for this host (optional; none requested).
