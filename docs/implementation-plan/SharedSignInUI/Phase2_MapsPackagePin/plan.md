# Phase 2: Maps pins, fetches and verifies `@labouffe/ui`

Depends on Phase 1 being pushed. A pin must name a commit that GitHub serves (CP-086).

## Pin

`apps/web/labouffe-ui.pin.json` is committed:

```json
{"repository": "parthu-reddy/FoodDeliveryAppUI", "package_dir": "packages/labouffe-ui",
 "commit": "<40-hex>", "version": "1.0.0", "tree_sha256": "<sha256 of the assembled package tree>"}
```

`tree_sha256` covers every installed path and its content:

- the package's declared `files`: `dist`, `src/theme.css`
- its `package.json`, with `labouffeUiCommit` stamped in and `scripts` and `devDependencies` removed

It does not depend on timestamps or tar metadata. A rebuild on any machine must reproduce it, and a
mismatch refuses the install.

## Tool: `scripts/dev/labouffe_ui.py`

- `build`:
  1. Reuse `apps/web/.labouffe-ui` if its digest already matches the pin. Never redo finished work.
  2. Otherwise get a clean tree at the pinned commit: a sparse, shallow fetch into
     `.tools/labouffe-ui/<commit>` locally, or `--source DIR` in CI.
  3. In the package directory, run `npm ci --ignore-scripts` (its own lockfile, exact toolchain),
     then `npm run build`.
  4. Assemble the result in a scratch directory and verify version and digest. Only then replace
     `apps/web/.labouffe-ui`.
- `check`: verify the installed tree against the pin.
- `pin --commit SHA`: build that commit and record its version and digest. This is the only way the
  pin changes.
- Failures emit one structured JSON record each, with operation, stage, run ID, elapsed time and a
  fixed error class. They never include command text, URLs or file contents.

## Install wiring

- `apps/web/package.json`: `"@labouffe/ui": "file:.labouffe-ui"`. `apps/web/.npmrc`:
  `install-links=true`, so npm copies the package into `node_modules`, which is not a symlink. The
  package's peers (`react`, `react-dom`, `motion`, `lucide-react`) resolve from Maps' own pinned
  dependencies. `motion` and `lucide-react` are added to Maps at exact versions.
- `.gitignore`: `/apps/web/.labouffe-ui/`.
- `.github/workflows/foundation.yml`:
  1. read the pin's commit
  2. check out `parthu-reddy/FoodDeliveryAppUI` at that commit into `.deps/FoodDeliveryAppUI` with
     `secrets.CHECKOUT_TOKEN`, sparse to `packages/labouffe-ui`, with `persist-credentials: false`
  3. `python3 scripts/dev/labouffe_ui.py build --source .deps/FoodDeliveryAppUI`
  4. the existing `npm --prefix apps/web ci`
- `scripts/e2e/foundation.py` (the only other `npm ci` of `apps/web`) runs `labouffe_ui.py build`
  first. `local_identity_stack.py`'s missing-dependency message names both commands.
- `scripts/security/ci_scan.py` already scans `apps/web/package-lock.json`. The package is a `file:`
  entry with no third-party code of its own, and its peers are scanned as Maps dependencies.

## Not changed

- Docker images: none builds the web bundle.
- `stack.py`: `web_inputs` digests the committed `apps/web` tree, which includes the pin. A new pin
  therefore rebuilds the web bundle, and an unchanged pin reuses it.

## Open external precondition

`CHECKOUT_TOKEN` is known to read ApiGateway and Deployment. Whether it can read FoodDeliveryAppUI
can only be seen on the first foundation run that has the new step. If that run refuses the
checkout, the token's repository list needs FoodDeliveryAppUI added, which only the user can do.
Record the run either way.
