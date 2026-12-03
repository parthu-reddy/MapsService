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
      refused") with no remote call. Repeated as a script on 3 Dec 2026 (`scripts/deploy/guard_proof.py`, receipt
      `evidence/deploy/oracle-staging/stack/20261203T072347Z-guard-proof.json`): both manifests flipped, exit 1,
      `map data refused: snapshot: only synthetic, not production-admitted fixtures may be served`, and the prepared
      fixtures and `config` receipts byte-identical before and after. The script was not itself mutated; the unit guard
      (`tests/deploy/mutations/phase9.json`) is the mutation proof.
- [ ] Visual check of the rendered map (user observation).
- [x] H6 recorded (3 Dec 2026, "Yes, OSM India"): `HumanResponsibility/human-responsibility.md`, `docs/development/INPUT-DECISIONS.md`.

## National OSM basemap (H6) — 3 December 2026 session

Pitfall IDs applied: CP-093 (new), CP-045, CP-088, CP-026 (transport through the composed boundary), CP-066 (a kill counts only on its
intended assertion).

- [x] Reuse, not rebuild. The national build of 28 Oct 2026 exists: `.tools/national/india-basemap/20261028T143938.192467Z/`
      (`basemap.mbtiles`, 3,347,718,144 B, SHA-256 `a9c3c21cc20082ce0fbcf3de91004bfc197bbe8de6859d06edd55e3363d3935a`, source
      `ac4a79b5…6c06`, profile `5dbd3909…c76`, policy `443f4b51…b31c`, 869,854 tiles, 1,816 recorded omitted polygons). Its hash was
      recomputed this session (matches `build.json`); the QA receipt is
      `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-country-archive-qa.json`.
      The VM was measured (4 arm64 CPUs, 24 GB RAM, 36.6 GB free of 48 GB; receipt below) and a rebuild there is sized to fit
      (`national_rebuild.py check`: needs 26.7 GB free, has 36.6 GB), but was not needed.
- [x] Admission extended in place (`stack_build.admit/is_real`, `internal/mapsource`, `internal/publicmaps`, `internal/mapassets`):
      exactly two shapes pass, in Python and Go. Unit guards: `tests/deploy/test_map_data.py::Admission` (13 refusals),
      `internal/mapsource`, `internal/publicmaps/national_test.go`, `internal/mapassets` `TestAdmittedBundleIsServedAndFlaggedAsReal`.
      Seen failing (mutations, `tests/deploy/mutations/phase9.json`; reports `evidence/deploy/oracle-staging/mutations/phase9-national-go`
      and `…/phase9-admission`): 9/9 killed on the intended assertion. First attempt: 3 of the 6 Go mutations did not compile
      (`declared and not used`), so they were `killed_elsewhere`; I rewrote them to compile and re-ran (the first logs were overwritten
      by the re-run, this line is the record). One Go mutation was first reported as not killed because its `expect` named a different
      test; the surviving condition is covered by `TestSyntheticFixtureMustNameNoSource`.
- [x] `internal/publicmaps`: admitted snapshots carry no PMTiles file, hold no tiles (only ≤64 sampled tiles are verified against
      Martin at start-up), read every other tile from Martin per request (limit 16 MiB; the largest decoded tile measured is 7.5 MiB),
      answer a missing tile with 204, never read Martin for an OPTIONS preflight, and serve the ODbL attribution instead of the fixture
      notice. `internal/mapassets`: the style may have 9–32 layers (the national display has 17); `release.json` carries the real flags.
- [x] `scripts/mapassets/build.py --osm-india-source-sha256`: the OSM display bundle (country-scale road/boundary classes ported from
      `apps/web/src/countryStyle.ts`, ODbL attribution in the style, `ATTRIBUTION.txt` and the source). Without the flag its output is
      byte-identical to the retained fixture (`test_the_synthetic_bundle_is_unchanged`).
- [x] `scripts/deploy/national_basemap.py prepare` (snapshot manifest with 48 sampled tiles, schema, bundle, receipt;
      `push` sends the archive to `/opt/maps/data/basemap/` by rsync and verifies its SHA-256 there). Prepared set:
      `.tools/deploy/oracle-staging/national/` — snapshot manifest SHA-256 `e866f81f3e51c43ccf315b0adcdd0e84a6a4172ce6b0e0b5b5189c5c73be7deb`,
      bundle manifest `c76d06e32d9c64694c7fd618ca39b7477f62337a02235fb29ae300b4bb6d6661`, receipt
      `evidence/deploy/oracle-staging/national/20261203T083007Z-prepare.json`. `national_rebuild.py check` is the preflight for a newer
      extract (admission by hash, sizing from Planetiler's 1 GB + 10x guidance and the measured ratios, free disk of the host).
- [x] Deployment shape: Martin mounts `/opt/maps/data/basemap` read-only (`compose.production.json`, `martin.national.yaml`, variable
      `MAPS_BASEMAP_DIR`); the archive is outside every managed tree and the rollout generation (it is identified there by size and
      mtime; `up` exits 4 `basemap_archive_missing` without it); `map_verify` gained `attribution` and `coverage` checks, pins each
      sampled tile's bytes, and expects 404 for a PMTiles archive the national build does not have. `tests/deploy` 132 pass (2 skipped).
- [x] Local proof through the same chain with the real pinned Martin, `maps-public`, `maps-assets` (`national_local_check.py`):
      start-up verification of the 48 sampled tiles passed; `basemap.json` named the OSM attribution; Bengaluru z12 tile 913 KB gzip in
      0.057 s, an empty tile 204; MapLibre in the Browser pane drew India (11,035 rendered features at z4), Bengaluru z13 (107,448),
      Guwahati z11 (2,069) with the attribution "© OpenStreetMap contributors · ODbL 1.0" and zero map errors. This page is a check of
      tiles, style and attribution, not of `apps/web`.
- [x] **Cutover done, 3 Dec 2026.** PR 38 merged (`f2d75f0d7`; CI failed first on two real defects, the archive guard inside the
      flock tests' script head and two tests needing untracked glyph evidence, fixed in the same PR; the post-merge foundation run
      failed once on an npm network timeout and passed on re-run). `publish-images` run 47074648497 built `public`/`assets` (pins
      commit `90a4d9aa5`). The archive went to `/opt/maps/data/basemap/basemap.mbtiles` over ssh (the VM has no rsync; resumable
      tail append, about 1 MB/s) and its SHA-256 matched `a9c3c21c…3935a` on the VM. `stack.py deploy` (one rollout; oracle-ops idle)
      = `20261203T100157Z-deploy.json`: 67/67 checks, including `map:admission`, `map:attribution`, `map:coverage` (every pinned
      sample from zoom 8 up returns its exact bytes through Cloudflare) and `map:profile_health`.
- [x] Visual check on `https://maps.labouffe.in`: the Browser pane showed real OSM Bengaluru streets (z13–14) with
      "© OpenStreetMap contributors · ODbL 1.0" and no console errors.
- [ ] The web workspace defaults to a Bengaluru view; first load shows Bengaluru in OSM detail, not India. Not changed (out of scope).
