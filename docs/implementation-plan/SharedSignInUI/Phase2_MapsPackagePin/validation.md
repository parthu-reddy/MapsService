# Phase 2 validation

```bash
python3 scripts/testing/shared_signin_ui.py phase2
```

The validator asserts:

- The pin names `parthu-reddy/FoodDeliveryAppUI`, `packages/labouffe-ui`, a 40-hex commit, a semver
  version and a 64-hex digest.
- `apps/web/package.json` depends on `@labouffe/ui` as `file:.labouffe-ui`. The lockfile entry
  resolves there at the pinned version and is not a link.
- `apps/web/.npmrc` sets `install-links=true`, and `/apps/web/.labouffe-ui/` is gitignored.
- `apps/web/.labouffe-ui` hashes to the pinned `tree_sha256`.
- `node_modules/@labouffe/ui` is a real directory, not a symlink. It has the pinned version and
  `labouffeUiCommit` equals the pinned commit.
- `foundation.yml` runs `labouffe_ui.py` before `npm --prefix apps/web ci`.

Unit tests (`python3 -m unittest tests.foundation.test_labouffe_ui -v`) need no network access. They
build a fake package tree to cover:

- the digest is the same whatever the file order or timestamps, and changes with content or path
- `assemble` copies only the declared `files`, stamps the commit and drops `scripts` and
  `devDependencies`
- `build` refuses a digest mismatch and leaves the previous install in place
- `--source` at another commit is refused
- a matching install is reused without running npm

Each refusal test must fail when its guard is removed, then pass again with the guard restored
(CP-066).

Reproducibility: build the pinned commit twice from empty caches, and also in the FoodDeliveryAppUI
clone's own `packages/labouffe-ui`. All three digests must be equal.
