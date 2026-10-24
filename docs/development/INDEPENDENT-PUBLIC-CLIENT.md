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
origin. Runtime credentials are omitted. The fixture HTML sets a harmless HttpOnly
canary cookie through normal navigation; the tests verify it reaches client
assets but never accompanies public map requests. Raw owned HTTPS ingress logs
are the independent header oracle: WebKit hides cookies from browser request
instrumentation even through the complete-header API. Public CORS does not grant
private access; no private endpoint is mounted or called by the example.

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

Eight tests per browser project cover the independent asset chain and filters,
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

Local stress has explicit execution ceilings: 30 seconds, 256 requests and 32
simultaneously outstanding page requests. Raw requestAnimationFrame scheduling
intervals/p95, cancellation, duration and optional JS heap observations are
retained for each browser, including initialization samples. These are not GPU
frame-time measurements. A browser can finish superseded work without reporting
a cancelled request; its observed cancellation count remains zero in that cell.
These ceilings bound the automation; they are not the adopted mobile target.
The original physical mid-tier mobile p95 ≤33 ms and viewport/network workloads
remain required. Missing memory APIs are reported as unavailable. Software
rendering/emulation cannot pass physical-device, GPU memory, national capacity,
source rights/coverage/admission, private overlay or production gates.

Full P06-W06 and OG27 scenarios remain open until deferred private actors,
protected overlays, source/release integration and actual device workloads pass.
Their original assertions and scenario statuses must be preserved. No whole-unit
lessons file is due for this public slice.
