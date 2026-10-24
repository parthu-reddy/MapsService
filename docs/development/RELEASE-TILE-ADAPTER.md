# Bounded public tile release adapter

`internal/releasetiles` connects the existing `publicmaps` and `mapassets`
decoders to a `releasepool.Backend`. It is additive and unmounted by product
services. The existing decoders accept bounded synthetic engineering snapshots;
this adapter does not admit real sources or enable production serving.

The trusted host supplies a complete `releases.Manifest`, the six canonical
artifact descriptor byte strings, map/asset directories, an explicit Martin
URL and an absolute public origin/base. Descriptor references and dependency
edges must match the release manifest exactly. Payload hashes have this format:

| Kind | Exact payload pinned by the descriptor |
| --- | --- |
| `tiles` | Public snapshot `manifest.json`, which pins the archive, schema and every native tile |
| `tile_schema` | Public snapshot `schema.json`, also required to equal the asset schema |
| `style`, `glyphs`, `sprite_json`, `sprite_png` | Complete asset `manifest.json`; each kind pins this same bundle inventory, whose leaf hashes the existing asset decoder checks |

This is an explicit bounded adapter format. Descriptors for a different native
format need their own decoder. The host must register/admit the exact descriptors
and full set through the existing release registry; construction changes no
admission, publication, database or active pointer.

```go
adapter, err := releasetiles.New(ctx, releasetiles.Config{
    Manifest: manifest, Descriptors: descriptors,
    MapDirectory: snapshotDirectory, AssetsDirectory: assetDirectory,
    MartinURL: "http://127.0.0.1:3000", PublicURL: "https://maps.example/maps-service/",
})
if err != nil { return err }
backends["tiles"] = adapter.Backend() // host supplies verified graph/search backends
if err := manager.Warm(ctx, adapter.Release(), backends); err != nil {
    adapter.Backend().Close()
    return err
}
handler, err := manager.Handler("/maps-service/") // same base as PublicURL
```

TileJSON and generated style/font/glyph/sprite URLs stay under
`{base}v1/sets/{release}/tiles/`. Use `TileJSONURL()` and
`AssetsURL()+"styles/streets.json"` (or `dark.json`). Request Host and forwarded
headers never choose the origin. Snapshots copy verified bytes before warm;
later source-file writes do not alter a serving release. A fresh backend map is
returned on each `Backend()` call. Close is idempotent and permanently fences
that adapter instance. Give each warmed set its own instance and let the manager
own its retirement; a shared instance requires host reference counting.

The constructor has a 30-second ceiling and rejects archives above the pool's
2 MiB buffered-response limit. Existing per-tile/asset/bundle limits remain.
Serve only through the manager so current admission, release generation,
retention, cancellation, credentials and conditional projection checks apply.
The backend handler itself is an internal dispatch callback, not an admitted
public endpoint.

The pool currently projects bounded identity GET/HEAD responses. Its HTTP
boundary does not support PMTiles byte ranges, gzip negotiation, independent
CORS/preflight or streaming; those remain separate integration work. No new
browser, main-product client, search adapter, distributed retention/reconstruction,
physical-device, actual-source/India or full original scenario acceptance is
established by this backend slice.

Run the scoped native inventory:

```sh
python3 scripts/releasetiles/probe.py
```

It reuses the existing tiny archive packer and hash-locked asset builder, starts
one capped pinned local Martin container, and retains every tile comparison,
exact fixture/source/command hashes, race results and ownership-checked cleanup
under `evidence/P13/tile-adapter-runs/`. Graph/search/registry composition fixtures
are synthetic. No database, graph build, browser or national import runs.

`--reuse-regressions <previous report.json>` verifies unchanged inputs, the exact
four-package ordinary race command and every retained artifact before reusing
that result. Only this new runner and its integration-test source may differ;
all runtime and ordinary regression sources must match. The native adapter suite
always runs fresh. Reuse is labelled and never counted as another execution.

Each passed run emits an independently auditable `manifest.json` with ID
`P13-W03-tile-adapter`. It does not replace the canonical P13-W03 manifest or
advance original work/scenario states. See the
[owner record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-tile-adapter--23-october-2026)
for current evidence and concurrent-proof limitations.
