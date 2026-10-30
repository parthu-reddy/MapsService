# Terrain transport and workspace integration

30 October 2026. The reusable Go terrain renderer now has an optional HTTP
adapter and a Maps workspace control. Default application configuration does
not mount a terrain source or enable an elevation URL. Actual source admission,
release compatibility and protected original procedures remain separate.

## Serving boundary

`terrain.NewHTTP(source, HTTPConfig)` takes an owning source, exact public URL,
coverage rectangle, minimum native zoom and mandatory current-admission callback.
It never infers admission from raster metadata, a URL, synthetic flag or query.
The owning host must supply an authoritative, context-aware callback and close
the source only after its own requests have drained. No default Go startup or
regional configuration is changed to serve the existing Copernicus candidate.

The HTTP namespace contains:

- `capabilities.json`: exact source/release, bounds, native zoom range, encoding,
  source date/model/datum/spacing, attribution and resource templates.
- `<release-sha>/dem/<z>/<x>/<y>.png`: actual elevation encoded as Terrain-RGB.
- `<release-sha>/hillshade/<z>/<x>/<y>.png`: fixed-light height-derived shading.

Only GET/HEAD and narrowly defined public OPTIONS are accepted. Queries,
credential-bearing preflights, non-canonical/encoded paths, unknown releases,
out-of-range XYZ and native overzoom fail. Unknown or void samples never become
zero elevation or partial PNGs. The footprint applies to interpolation/halo
samples too; a source edge cannot invent neighbouring coverage.

Each operation checks current admission and immutable metadata before and after
work. Conditional and HEAD requests must pass those checks too. Responses use
`no-store` so a cached prior success cannot establish current authority. ETags
still identify exact bytes. Public CORS grants no credentialed access. A denied
or unavailable source emits only a typed safe error, operation/stage, generated
request correlation and elapsed duration; raw paths, coordinates, credentials
and arbitrary source exceptions are excluded from logs.

Rendering is bounded to two active operations and sixteen total active/queued
operations. Excess returns 429 with Retry-After; queued work shares the two-second
request deadline and rechecks admission before sampling. No automatic mutation
retry or unbounded rendered-tile cache is added.

## Browser behavior

The optional build configuration `VITE_TERRAIN_CAPABILITIES` names one explicit
same-origin capabilities endpoint. It is not read from view links or browser
storage. No value is enabled in the default build. A release host must mount
only a source that has passed its applicable review before setting this value.

The client bounds the capabilities call at three seconds/16 KiB, omits
credentials, forbids redirects, validates every declared field and binds the
complete footprint/metadata/templates as well as the release label. A changed
contract withdraws elevation until the user explicitly checks it again. A
five-second availability poll withdraws failed/unadmitted content; this is a
responsive-document bound, not a promise for suspended browser processes.

Terrain and Hillshade controls are disabled without valid capabilities. MapLibre
uses separate DEM source managers for hillshade and 3D terrain, as recommended
by the pinned renderer; both consume the same exact source URL/encoding. Style
recreation restores selected elevation overlays without duplicate source/layer
listeners. Source errors clear elevation while ordinary map styles remain usable.
Attribution is escaped as literal text. Native maximum zoom is retained while
the ordinary map can overzoom to z22. A 0.1 m encoding step never claims 0.1 m
source accuracy or a surveyed road-deck height.

## Reusable verification

The existing `internal/terrain` tests cover independent encoding literals,
raster integrity, seam/halo sampling, voids, cancellation and source drift.
The HTTP tests extend that same package with current admission/response fences,
footprint/path/zoom refusal, conditional/HEAD reads, safe logs, capacity and
recovery. `tests/map/terrain.test.mjs` covers the browser wire/source contract.

The browser command reuses existing map assets, HTTPS ingress, native Martin
and inventory enforcement. It uses actual Go-generated analytic synthetic
heights, a fixture-only admission control and ordinary rendered controls. It
does not mount the actual DEM candidate, inject map state or authenticate Java
actors.

```sh
python3 scripts/mapexperience/probe.py --terrain --project firefox-desktop \
  --archive-report evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json
python3 scripts/mapexperience/probe.py --terrain --base /maps-service/ \
  --project chromium-desktop \
  --archive-report evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json
```

Use the required macOS host browser launch path. The runner hashes all current
declared inputs, freezes selected browser cases, preserves first failures,
cleans only owned processes/containers and retires its successful terrain test
executable after input/identity validation. Failed outputs and all proof remain.
The pinned current archive is an explicit reuse input; a stale default archive
must be refused rather than silently relabelled current.

P06-T017/P12-T002 and P12-W02 remain unfinished where they require actual source
admission, protected actors, complete release composition or other original
variants. These engineering tests cannot grant source rights or production
readiness.
