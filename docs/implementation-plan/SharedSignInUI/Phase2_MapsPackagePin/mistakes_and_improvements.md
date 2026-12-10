# Phase 2: mistakes and improvements

Recorded 10 December 2026.

## Mistakes

1. **A mistyped commit SHA was passed to `pin`.** The tool refused it at `fetch` and wrote nothing, which also
   showed the refusal path working. Copy a SHA from `git rev-parse`; never retype it.
2. **A plain `mv` of the build directory into the scratchpad hung for 10 minutes** (sandbox wait, nothing
   moved). Reproducibility was proved with `pin --source` instead, which builds in its own temporary directory.
   Do not move repository trees out to the scratchpad to compare them.
3. **The stale `tests/e2e/node_modules` was missing declared packages (`pbf`)** and failed typecheck. A locked
   `npm ci` fixed it. Before blaming code, compare `node_modules` with the lockfile.

## Improvements kept

- `check` verifies the installed copy as well as the build, refuses a symlink, and runs before every local or
  deploy web build.
- The fetch path and the CI `--source` path give a byte-identical pin.
