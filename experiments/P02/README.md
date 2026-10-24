# Technology compatibility experiments

These are isolated P02 engineering experiments. They are not the Go service or
TypeScript application scaffold, a final stack decision, or production data.
The candidates and exact platform digests are in
`config/technology/P02-candidates.json`. W01 remains in progress until its
complete dependency matrix is reviewed; downstream work has no acceptance yet.

## Reproduce

From `/Users/parthureddy/Documents/MapsService.nosync`:

```sh
make technology-go
make technology-tools-test
make technology-go-smoke
make technology-postgis-probe
make technology-converter
make technology-fixture-probe PLATFORM=linux/arm64
make technology-fixture-probe PLATFORM=linux/amd64
npm --prefix experiments/P02 ci --ignore-scripts --no-fund --cache "$PWD/.tools/npm-cache"
make technology-editor-typecheck
make technology-editor-test
make technology-editor-build
make technology-editor-preview
```

The fixture runner requires the engineering converter in `.tools/pyosmium/`.
Its actual wheel and transitive download hashes are retained in
`evidence/P02/pyosmium-installation.json` and
`experiments/P02/requirements-tools-darwin-arm64.lock`. The converter target
recreates that engineering environment with Python 3.15 and hash-required
binary wheels; it is specific to this development platform. Another host needs
its own verified wheel selection. The Python converter is not an application
service. Do not silently upgrade its dependencies.

Each container probe creates a unique UTC evidence directory and a separate
ignored runtime directory. It uses only a local Unix-socket Docker engine,
digest-pinned images, tiny self-authored data and bounded CPU/memory/time.
Builds have networking disabled. The two serving containers communicate on a
new internal network, with no host database or service ports exposed. Cleanup
checks this run's labels before removing its own containers/network. No other
volumes, images or services are reset. Graph/archive files and failed logs stay
available. Generated database credentials are not included in evidence.

Use the printed run directory with the maintained tile decoder:

```sh
node experiments/P02/decode-tile.mjs evidence/P02/postgis-martin/RUN_ID/tile.mvt
node experiments/P02/decode-archive-tile.mjs evidence/P02/fixture-probes/RUN_ID/tile.mvt
```

The PostGIS SQL includes independently listed edge/corner/gap/overlap/equality,
hole and multipart answers. The MVT checks verify named layers, feature counts,
types, fixture IDs, Unicode labels and quantized point location. They do not
substitute for browser rendering or the larger geodesic/performance suites.

## Interpretation

- Local engine: Linux arm64 on Docker Desktop. PostGIS's selected upstream image
  publishes only amd64 and is tested through emulation. It is not a native arm64
  PostGIS pass. Other core tools have separate arm64/amd64 digest candidates.
- amd64 runs on this machine are emulated compatibility runs, not production
  hardware, capacity or performance measurements.
- The fixture contains deliberately overlapping but disconnected roads. A
  plausible route or a high matching score cannot establish the intended road
  section. Ordered graph identity, ambiguity handling and metadata bindings
  still require P02-W04/W05 implementation and all specified adverse fixtures.
- The fixture lacks actual administrative/timezone/elevation sources. Engine
  warnings about these are preserved. No legal driving, time-dependent rule,
  ETA or India-source acceptance follows from these probes.
- The custom Planetiler profile includes roads, water, buildings and labels at
  zoom 14 only. It has no ocean/Natural Earth downloads, broad map style, glyph
  set, sprite set or country coverage. Actual operator-owned runtime asset and
  browser audits remain required.
- Compiler/type checks are recorded separately from runtime/domain assertions.
  No complete P02 scenario, typed routing control, final ADR or UI result is
  inferred from these supporting compatibility probes.

## Editor finding and proposed adapter

The actual pinned PolygonMode accepts the simple polygon positive control and
rejects holes. Its store rejects MultiPolygon. Run
`node experiments/P02/probe-editor-geometry.mjs` to reproduce that capability
gap. Successful execution of this probe confirms a gap; it is not product
acceptance.

`ring-composition.ts` keeps every canonical component/ring role in a separate
revision binding and passes simple ring polygons to the existing library. The
six library-level tests cover actual store loading, reorder/property tampering,
isolated edits, geometry-type preservation, missing/duplicate/unknown rings and
malformed coordinates. They preserve arbitrary canonical properties. Unknown
structural changes fail explicitly. Adding/removing rings, topology validation
and durable revision binding remain open.

The local-only preview at `http://127.0.0.1:8765/` exercises this proposed adapter
with real vendor bundles, coordinate controls, native undo/redo and style
switching. MapLibre 6's ESM/shared/worker files are copied locally; no CDN import
is used. It has no real basemap, account system or backend. A build is not a
browser result. Actual desktop interactions now pass 44 supporting assertions;
physical touch, new-ring drawing and durable part identity remain open. See the
owning phase validation record and the raw `evidence/P02/editor-browser/` run.
Seven original composition/style tests plus six vertex-operation tests now pass.
Labelled insert/remove buttons provide alternatives for pointer, touch-target
and keyboard operation; actual physical touch remains untested. The browser run found and fixed unconfigured history, removed
style sources and the unusable narrow layout. Failed evidence is retained.

Recheck the saved UI observations without driving or mutating the browser:

```sh
python3 scripts/technology/verify_editor_browser.py evidence/P02/editor-browser/20261019T070037508Z
python3 scripts/technology/record_progress.py
```

The verifier retains a new immutable result, checks exact fixture and recovery
answers plus current input/asset hashes, and never accepts a whole scenario.
Screenshots, actual native keyboard/pointer observations and console logs stay
separate from library tests. Repeating this command does not rerun browser
interactions; changed editor inputs need a new real browser run.

The cross-device target is Android, iPhone/iPad and desktop browsers. The current
preview is one responsive web editor; actual Android/iOS and the later browser
matrix remain open. Generated midpoint coordinates match the adapter's nine
decimal places. Tiny unrepresentable splits and minimum triangle deletion fail
explicitly without changing geometry/history. The failed precision run and the
empty-aggregate collector run are preserved. The final run persists each UI
observation immediately; reassigning a REPL collection while a capture closure
retains its earlier binding must not be used for recording.


## Current separate editor and map previews

- `http://127.0.0.1:8785/`: stable revision/component identity, explicit new hole/part and removal, document undo/redo and typed vertex alternatives. The old 8765 browser-tested preview is preserved.
- `http://127.0.0.1:8787/`: actual tiny Planetiler/Martin cartography with matching style and local Noto fonts; tile/font service on loopback 8786. Font source/bytes/OFL notice are pinned under `cartographic/fonts/`.

```sh
python3 scripts/technology/check_editor_document.py
python3 scripts/technology/build_editor_document_preview.py
python3 scripts/technology/verify_preview_http.py editor
python3 scripts/technology/verify_preview_http.py cartography
```

The new editor has 17 document/native-mode tests plus 13 existing editor tests.
`prepare_cartographic_preview.py` creates a uniquely labelled persistent fixture
for a pending browser check; do not repeat it while its port/resource is active.
Its report records exact ownership and raw tile/glyph/404/style results. Remove
only those named owned fixture resources when the preview is no longer needed.
Do not use global Docker cleanup. The initial internal-bridge host failures are
preserved. This loopback ingress fixture is not proof of network egress isolation.
Static HTTP hashes and native glyph coverage do not establish rendered labels,
complex-script shaping, browser network, physical device or production acceptance.
Read the owning OG03 implementation and HumanResponsibility records.
