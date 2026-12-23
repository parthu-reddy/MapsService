# Phase 3 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
make contracts-test
make contracts-check
# Go packages touched (bootstrap handler, release startup), pinned toolchain:
python3 scripts/testing/run.py --suite unit --package ./internal/nationalrelease --package ./internal/regionalmap --package ./internal/releasestartup --package ./internal/mapassets
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build
python3 -m unittest tests.deploy.test_proxy_admission
# after the staging deploy; budgets are never judged on the Mac:
node scripts/testing/ux_baseline.mjs --origin https://maps.labouffe.in --out evidence/ux/liquid-glass/phase3/<ts>/
python3 scripts/testing/liquid_glass_ux.py phase3 --report evidence/ux/liquid-glass/phase3/<ts>/report.json
```

`liquid_glass_ux.py phase3` asserts:

- **single_round_trip:** in the Playwright HAR from `ux_baseline.mjs`, exactly one same-origin API request
  (`release/bootstrap`) starts before the first `verified://` style fetch. Nothing else is serial before
  `new Map`. This is computed from request `startedDateTime` and `time`, not from logs.
  One path is allowed by name: the account check `/api/v1/maps-session/session`, and only when it starts before the
  bootstrap response has ended. The budget is on serial requests; this check runs beside startup, nothing on the map
  path waits for it, and a request that overlaps the bootstrap cannot be waiting on it. Started after the bootstrap
  has ended, it fails like any other API request before the style.
- **no_double_download:** no asset path in the manifest appears more than once in the cold HAR, and in the warm HAR no
  immutable asset is fetched over the network.
- **compressed:** every JS, CSS, JSON, PBF and font response over 1 KiB has a `Content-Encoding`, or a recorded reason.
- **budgets:** each metric in `budgets.json` is within budget for the cold and warm runs on both browsers. The
  output prints metric, measured value, budget and run.
- **bundle_budget:** two sizes, each gzip-compressed by the script, both checked and both printed, with every counted
  file named:
  1. `initial_js_compressed` ≤ 300 KiB: the Vite `manifest.json` entry chunk plus its static imports.
  2. `startup_js_compressed` ≤ 410 KiB: that closure plus every chunk the built `index.html` preloads
     (`rel=modulepreload`, which is how the workspace chunk with MapLibre arrives) with its static imports, each file
     once. The MapLibre worker file is listed and not counted, as in the baseline. **This is the like-for-like figure
     against the 468 KiB (479,235 bytes) baseline**, which was `index-*.js` alone with MapLibre in it. 300 KiB is out
     of reach for it, because MapLibre alone is about 316 kB gzip before React; 410 KiB is a ratchet just above the
     401 KiB measured with the lazy split, and it may only be lowered.

  Studio and private modules may not be in either set.
- **contract_in_place:** `contracts/openapi/maps-v1.json` has no `/v2` path and no duplicate bootstrap shape.
  `v1/context` and `v1/sets/` still answer. All three servers' bootstrap documents validate against one schema.

Seen failing first: an `await` reintroduced before map construction (fails `single_round_trip`), an asset fetched
by both paths (fails `no_double_download`), and a static import of `AreaStudio` from the entry (fails
`bundle_budget`).
