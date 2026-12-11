# Phase 2 checklist

- [x] `scripts/dev/labouffe_ui.py`: build, check and pin, with structured refusal records. Reworked for the root toolchain: full shallow fetch, `npm ci --ignore-scripts` at the repository root, then `npm --prefix packages/labouffe-ui run build`. `--source` requires a clean tree at the pinned commit.
- [x] Pinned `fee3743c8db024053da13a53c839f2d8ca570814` (version 1.0.0, tree digest `beaaaf58…`) by the fetch path in about 10 s. After PR #7 merged, re-pinned to merge commit `dadcace` (digest `37b82f8d…`); see Phase 4.
- [x] Reproducibility: `pin --source` from a fresh local clone at the same commit wrote a byte-identical pin file. `npm ci` installed a copy whose digest equals the pin, identical to `.labouffe-ui` by `diff -r`.
- [x] Refusals seen: a mistyped commit refused at `fetch` (`exit_128`, no pin written); a source at `09512b1` refused with `commit_differs_from_pin`; a dirty source refused with `tree_modified`; a file planted in `node_modules/@labouffe/ui` makes `check` refuse with `installed_differs_from_pin`. The pin was unchanged after every refusal.
- [x] `apps/web/package.json`: `@labouffe/ui` (`file:.labouffe-ui`), `motion` 12.42.2 and `lucide-react` 0.546.0, exact. `apps/web/.npmrc`: `install-links=true`. Lock regenerated with npm 11.13.0 (+96 lines). Note: Maps resolves `framer-motion`/`motion-dom` 12.43.0, while labouffe's lock has 12.42.2.
- [x] `.gitignore`: `/apps/web/.labouffe-ui/`.
- [x] `foundation.yml`: reads the pin, checks out FoodDeliveryAppUI at it with `CHECKOUT_TOKEN` (`persist-credentials: false`) into `.tools/labouffe-ui-source`, runs `labouffe_ui.py build --source`, then `npm ci`. Its lock is part of the npm cache key.
- [x] `scripts/e2e/foundation.py` builds the package before its locked install, and hashes the pin and `.npmrc` as inputs. `local_identity_stack.web()` runs `labouffe_ui.py check` before vite. When that call was removed, `test_local_feature_composition` went red. The missing-dependencies message now names the build step.
- [x] `tests/foundation/test_labouffe_ui.py`: 11 tests (digest, pin validation, assembly, check), with no network. Five planted defects each fail their own test.
- [x] `shared_signin_ui.py phase2` passes all 9 checks. `repository_guard.py` passes. The full `tests/foundation` suite passes (100 tests).
- [x] Verified by foundation run 48522191188 on `8540b3ba8` (10 December 2026): `CHECKOUT_TOKEN` reads FoodDeliveryAppUI, and the Linux build gives the same digest as macOS, `37b82f8d…`.
