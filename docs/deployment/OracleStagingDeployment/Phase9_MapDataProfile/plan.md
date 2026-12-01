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
3. **Release binding.** `stack.py up --map-data` prepares and sends the fixtures to `/opt/maps/runtime/public-maps` and
   `map-assets` (skipped when the hash is already present), builds the web app with `VITE_PUBLIC_MAP_RELEASE` for the
   target origin, and starts the profile.
