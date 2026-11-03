# Independent public MapLibre client — P06-W06 maps slice

`examples/public-map-client/` is a standalone TypeScript consumer of documented
public HTTP resources. It imports MapLibre and its own CSS, without application
source, sessions, generated API types or application resource loaders. The local
build resolves the exact existing MapLibre 6.15.0 installation and uses the
existing worker packaging plugin; these are build dependencies only.

An operator supplies `config.json` beside the built HTML:

```json
{
  "styles": {
    "streets": "https://operator.example/maps/assets/ASSET_REVISION/styles/streets.json",
    "dark": "https://operator.example/maps/assets/ASSET_REVISION/styles/dark.json"
  },
  "tilejson": "https://operator.example/maps/public/TILE_REVISION/basemap.json",
  "dense_tilejson": "https://operator.example/maps/public/DENSE_REVISION/basemap.json"
}
```

Each revision is the exact 64-character identifier emitted by the existing Go
server. The example is an engineering consumer with explicit standard/density
fixture controls. It is not a release activation UI. The isolated runner writes
this file to its own output directory and serves the client on a separate HTTPS
origin. Public resource requests omit credentials. The fixture HTML sets a harmless HttpOnly
canary cookie through normal navigation; the tests verify it reaches client
assets but never accompanies public map requests. Raw owned HTTPS ingress logs
are the independent header oracle: WebKit hides cookies from browser request
instrumentation even through the complete-header API. Public CORS does not grant
private access. By default no private endpoint is mounted or called. The explicit
owned viewport fixture described below can enable a same-origin private GeoJSON
read; it supplies no login/session implementation.

The renderer loads the style, TileJSON, MVT, PBF glyphs, font-face files and
sprites directly through the public contract. Presentation controls preserve
roads/POI visibility across style changes. UI zoom is 0–22 with native tile
detail ending at 14. The view readout reports effective camera values, including
the minimum imposed by the Mercator viewport. No detail is invented at z15–22.
Coordinate inputs and the current camera survive Retry; unsupported graphics
and native context loss provide accessible text and recovery guidance.

Run serially:

```sh
python3 scripts/independentmaps/probe.py
python3 scripts/independentmaps/probe.py --base /maps-service/
```

`--project chromium-desktop` and `--grep` select development checks and do not
count as fresh full inventories. The runner reuses the pinned browser package,
owns ephemeral listeners and two labelled, capped Martin fixtures, and removes
only resources with its exact ownership label. It leaves existing previews,
uploads, source archives and release pointers intact. TLS uses a one-day local
fixture certificate and an explicit browser certificate exception; trusted
production ingress is not established by this suite.

The selected tests cover the independent asset chain and filters,
zoom/native overzoom/controls, empty and invalid coordinate views, exact dense
membership, delayed viewport work/convergence, resource outage/Retry,
unsupported WebGL, and native graphics context loss/Retry. Test instrumentation
observes frames and requests; graphics/network faults are platform fixtures,
not app state injection. Console, request headers/results, screenshots and
failure traces/video are retained without retries. Every attempt has exact
input, build, browser and artifact hashes under `evidence/P06/independent-runs/`.

The accepted density archive contains exactly 128 coincident boundary features
with a valid stored extent but only one populated layer declaration. The runner
copies it and declares the six empty schema layers, retaining its original extent.
It verifies every tile byte is unchanged and records source/derivative hashes.
This is a density/correctness fixture, not a representative urban workload.
All 128 type-qualified references must remain rendered; no feature removal is
used to obtain a resource pass. The independent HTTP empty MVT check and the
rendered empty viewport are separate observations.

Local viewport measurement has execution ceilings of 30 seconds, 256 requests
and 32 simultaneously outstanding page requests. It retains eight rapid UI pans,
all 128 mandatory public references, sparse-map recovery, ten JS heap samples,
request cancellation/drain and full requestAnimationFrame distributions. Frames
measure browser scheduling, not GPU render time. Numerical performance reference
misses remain visible; a completed measurement is not target attainment.

For the original P06-T033 two-actor procedure, compose the existing owned native
PostGIS overlay fixture with this independent client:

```sh
python3 scripts/areasaved/probe.py --private-overlays --independent-viewport \
  --archive-report evidence/P06/archive-runs/20261102T105251.030234Z/build-a/report.json \
  --project chromium-desktop --project chromium-android-emulated
# Repeat with --base /maps-service/ for the distinct hosting-path variant.
```

The private fixture supplies trusted actors A/B at setup and actual current Go/
PostGIS authority for overlay reads. Actor setup is not authentication evidence.
The example imports no application code. Its optional same-origin configuration
accepts only `/api/v1/areas/overlay/0/0/0`, bounds bytes/features/deadlines, requires
actual native `private, no-store` headers, clears stale content on refresh, and
promotes the full resource-ID property for rendered identity. It exposes only
rendered private IDs in its fixture readout, excluding private geometry from the
public diagnostic readout. The fixture proxy is enabled only with an explicit
loopback origin; public resource requests still omit all credentials.

The two adopted Chromium profiles record 10 Mbps download, 2 Mbps upload, 80 ms
latency and 4x CPU slowdown from `config/contracts/workloads.v1.json`. Each of the
ten memory samples retains JS heap/DOM observations and RSS for renderer/GPU
processes belonging to that owned browser, using CDP process IDs and PID-scoped
host observations. RSS is not physical GPU VRAM. No standalone memory SLO is
invented: raw distributions and peaks are reported. The 33 ms frame reference
is compared explicitly without changing the target. Physical-device variants
are outside active acceptance under amendment16.

Full P06-W06 and OG27 completion still requires its other original/participating
procedures and applicable protected deployment/source/release gates. Isolated
fixture actors do not close Java identity integration. No whole-unit lessons
file is due until whole-unit acceptance completes.
