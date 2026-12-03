# Phase 9 — Map data profile

**Goal:** the deployed app shows a map. This means starting the `map-data` profile (public, assets, martin) with data
whose recorded decision allows it on this host, and building the web app against that release.

## What exists (read 1 December 2026)

- `scripts/dev/local_identity_stack.py` starts no `map-data` service; it sets their images to `unused`.
- The full composition (public snapshot, Martin, assets bundle, routing fixture, release administration, publisher
  seeding) exists only in execution harnesses: `execution/maps-priority/p15-t005-derivatives/harness/stack.py`, patched
  by `execution/maps-priority/release-admin/harness/stack.py`. They work by monkey-patching `local_identity_stack`, and
  their receipts pin those bytes.
- `web()` already binds the build to a prepared public snapshot and assets bundle, and accepts only fixtures marked
  `synthetic: true, production_admitted: false`.

## Design

1. **Promote rather than patch.** Write the reusable steps as plain functions in `scripts/deploy/stack_build.py`:
   preparing the public snapshot and assets bundle, building the public and assets images, the Martin DSN, the routing
   fixture load, enabling release admin, and seeding the publisher. Write them from the harness logic; the harness
   files stay byte-identical because receipts pin them. The local stack and this deploy then call the same functions.
2. **Data scope.**
   - Default: the owned **synthetic** public fixtures and routing corpus, which every recorded decision allows.
   - Real Bengaluru DEM, postal or coverage data only after H6 records a decision that covers this host. The existing
     DEM decision is for *local* use and excludes public activation, and `G-DATA-RIGHTS` is open.
   - The deploy refuses any data manifest without the expected admission fields, the same check `web()` makes.
3. **Release binding.** `stack.py configure [--fixtures DIR]` prepares the fixtures for the public origin, sends them to
   `/opt/maps/runtime/public-maps` and `map-assets` (a path whose SHA-256 is already on the server is not sent), and
   builds the web app with `VITE_PUBLIC_MAP_RELEASE` for that origin. `stack.py up` starts the profile.

## As implemented (3 December 2026)

- **The profile is always on in production** (`--profile map-data` in `stack.COMPOSE`). There is no `--map-data`
  switch: a deployment without a map is not a supported shape, and a toggle would be an old-versus-new flag.
- **Images:** `publish-images.yml` builds `maps/public` and `maps/assets` (`deploy/publicmaps/Dockerfile*`, the same
  bytes as the harness Dockerfiles) and mirrors Martin `1.16.1` linux/arm64 from `config/technology/P02-candidates.json`
  into `maps/martin`; `pins.py` requires all three.
- **Martin role:** a new Vault secret `maps-martin-password` (`vault_secrets.sh`); `stack.py up` creates or updates
  `martin_runtime` with only `maps_martin`, `USAGE` on `tiles_public` and `EXECUTE` on `public_fixture`, exactly the
  harness grants. Its DSN (`sslmode=require`) lives only in the VM's `secrets.env`.
- **Martin reads the snapshot** through a read-only bind of `runtime/public-maps/snapshot`, now in
  `compose.production.json` instead of a harness override; both map-data trees are in the recreate generation (CP-088).
- **Data source:** the retained owned synthetic set (`config/deploy/oracle-staging.json` `map_data`), accepted only
  when its two manifest SHA-256s match the pinned values. `--fixtures DIR` names another set; admission still applies.

