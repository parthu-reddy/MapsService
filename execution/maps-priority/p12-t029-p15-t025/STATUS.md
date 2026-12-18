# P12-T029 and P15-T025: local browser run, 18 December 2026

Neither row advanced. No browser cell ran. No product code, test or ledger file changed. maps.labouffe.in was not contacted.

## Attempts (first failures; reports stay in this worktree, evidence/ is not tracked)

| Attempt | Report | Stopped at |
| --- | --- | --- |
| compatibility matrix 1 | evidence/P12/compatibility-matrix/20261218T002250.297748Z | retained replay-source evidence absent from a fresh worktree |
| compatibility matrix 2 | evidence/P12/compatibility-matrix/20261218T002429.413567Z (run evidence/P12/compatibility-runs/20261218T002429.548432Z) | pull of the pinned PostGIS image from hyd.ocir.io refused: user not authorized |
| independentmaps probe, mapexperience probe | evidence/P06/independent-runs/, evidence/P06/map-runs/ (20261218T0025*-0026*) | first untracked glyphs, then archive evidence, then "stale W01 archive" |

"Stale W01 archive": no retained P06 basemap archive matches current inputs (config/technology/P02-candidates.json and
scripts/basemap/build.py differ in all three retained runs). Rebuilding it has not been tried.

## What unblocks

1. Docker on this Mac must be able to pull the pinned images in config/toolchain/stack-images.json (registry access is
   the user's to grant).
2. Rebuild the P06 W01 basemap archive with scripts/basemap/probe.py, then run scripts/compatibility/matrix.py
   (five projects, both base paths) and scripts/independentmaps/probe.py.
3. A fresh worktree also needs: scripts/dev/labouffe_ui.py build, npm ci in apps/web and tests/e2e, links to
   .tools/{go,go-path,go-cache,npm-cache,playwright-browsers}, copies of .tools/mapassets and of the files named in
   tests/fixtures/workflows/replay.json.

## Remaining on the rows even after that

- Composed product workflows with real identities (private overlays, ACL, downloads, copy link) on Firefox and WebKit:
  tests/e2e/maps-live runs Chromium only, and the kept maps-local-identity stack is weeks old with spatial and routing
  crash-looping. It was not modified. A current review stack has to be provisioned.
- P15-T025 only: weak-network variants, native-script glyph readability and screen-reader checks have no evidence
  I found. Screen-reader and readability judgements need a human review.
- Physical devices stay parked under the current scope amendment.
