# Local map styles and assets — P06-W03

`cmd/maps-assets` is a separate bounded Go public asset process. It snapshots
verified bytes before listening; there are no upload, private, catalogue,
activation or arbitrary filesystem/proxy endpoints. The existing public tile
process and application/identity services are unchanged.

Build an inactive bundle with no network access:

```sh
python3 scripts/mapassets/build.py /absolute/new/output/directory
```

The output directory must not exist. The source-engineering builder reuses the
unmodified Noto fonts pinned at commit
`ffebf8c1ee449e544955a7e813c54f9b73848eac` and their exact OFL/copyright notice.
It checks every font hash, copies the glyph ranges that
`scripts/mapassets/glyphs.py` made and locked in `glyph-lock.json`, draws the original 1x/2x place icons and writes
streets/dark styles for all seven layers of `maps-basemap-v1`. No font or map
vendor is contacted at build or runtime. Upstream links in `font-lock.json`
record provenance only. Retain `fonts/OFL.txt`, `fonts/font-lock.json` and
`ATTRIBUTION.txt` when distributing a bundle.

The place icons are original artwork, drawn by `scripts/mapassets/icons.py` from shapes
written there; no icon set or other map's artwork is used. To see the palette, roads,
labels and icons on real tiles, and to check them:

```sh
node scripts/mapassets/samples.mjs --tiles FILE.mbtiles --out DIR
python3 scripts/testing/map_style.py
```

The candidate has 53 files plus a manifest, at most 4 MiB in total and 1 MiB per
file. Measured on 23 December 2026: 4,123,558 bytes of 4,194,304, with the Latin
font the largest at 569,208. **Only about 70 KB is left**, so another font needs a
smaller file or a higher limit. Glyph ranges are the 32 in `glyph-lock.json`.
Latin letters are served as PBF. Nine scripts also have a font-face file:
Devanagari, Kannada, Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi and
Odia. The pinned MapLibre 6.15.0 renderer draws whole letter groups from it; PBF
codepoint coverage by itself is not proof of correct conjuncts or shaping. Other
ranges return 404. Urdu (`name:ur`) has no pinned font and is not shown.

`SCRIPTS` in `scripts/mapassets/glyphs.py` is where the build starts from. A new
script also needs `internal/mapassets/assets.go`, `apps/web/src/map-assets/load.ts`
and `MapsRoutes.java` in ApiGateway.

From zoom 14 a label has a second line in the local script (`TWO_LINES` in
`build.py`): the one regional name the tile carries, otherwise the Hindi name,
otherwise `name` where it differs from the first line. A place with several
regional names, such as a large city, gets no second line, because the tile does
not say which one is local. Roads with a sharp bend get no label there, because the
second line would pile up on the inside of the bend.

Browsers split Kannada, Gurmukhi and some Tamil letter groups after the joining mark,
so MapLibre drew their parts side by side. `joinConjuncts` in
`scripts/dev/maplibre-assets.mjs` repairs the pinned worker and refuses any other
worker bytes. The worker is cached for good under its address, so the repaired one
has its own: `?v=6.15.0-joined`.

A missing script font only logs a warning, and a Mac hides it by using its own
fonts. `samples.mjs` therefore fails unless the script's own file was served.
An absent feature name has the explicit `Unnamed POI` fallback. No terrain,
hillshade, satellite or hybrid source is fabricated; the bundle's capabilities
record that these lack admitted DEM/imagery.

Supply a private local configuration file (no secrets are needed):

```json
{
  "directory": "/absolute/verified/bundle",
  "public_url": "https://operator.example/maps/",
  "tilejson": "https://tiles.operator.example/maps/public/EXACT_64_HEX_REVISION/basemap.json"
}
```

Run the built Go binary with `MAPS_ASSETS_CONFIG` pointing to this file and
`MAPS_LISTEN_ADDR` set to the owned listener. Put it behind the operator's HTTPS
ingress. The public URL includes a trailing slash and an optional path prefix.
TileJSON must have the versioned W02 public route. Configuration never derives
external URLs from Host or forwarded headers. No default public deployment is
activated by the command.

The public revision hashes exact bundle manifest bytes **and** the configured
TileJSON and asset URL. It is logged at startup. URLs take the form
`/maps/assets/{revision}/release.json`, `styles/streets.json`, `styles/dark.json`,
`fonts/...`, `glyphs/{fontstack}/{range}.pbf` and `sprites/poi[ @2x ].json/png`
(without spaces in actual sprite filenames). The Go process validates the
complete style URL chain and seven source-layer names before listening.
`release.json` lists exact served-byte hashes, including the URL-expanded
styles. Assets have explicit MIME types, ETags, GET/HEAD/304, public immutable
no-transform caching and credentialless public CORS. Unknown paths, aliases,
queries, symlinks, changed hashes and writes fail closed. Candidate corruption
cannot replace a previously loaded in-memory snapshot.

The reusable browser helper `apps/web/src/map-assets/load.ts` verifies every
declared file before rendering. Reads are serial, capped at 1 MiB each and
bounded by a 20-second deadline. Redirects and credentials are disabled. A
missing or corrupt glyph/font/sprite reports the exact failed resource; the
caller can restore it and retry. The renderer's own fallback is not allowed to
hide an incomplete release. `scripts/dev/maplibre-assets.mjs` is the Vite
plugin that preserves the pinned local ESM worker and its shared module beside
the emitted main bundle. W04 can reuse both helpers in the product map shell.

Repeatable native and rendered validation:

```sh
python3 scripts/mapassets/probe.py
python3 scripts/mapassets/probe.py --base /maps-service/
```

Run the browser inventories serially. `--project chromium-desktop` and `--grep`
are selective runs and never reported as a fresh complete inventory. The runner
owns ephemeral ports, a capped and labelled Martin container, native Go
processes and a separate-origin HTTPS client/proxy. It verifies the W01 archive
and inputs, creates fresh inactive copies, validates served styles against the
locked spec and checks HTTPS/MIME/hash/CORS/cache/304 plus denied requests.
Browser cases use rendered Streets/Dark/Retry controls, actual MVT labels/icons
and retained screenshots; denial fixtures cover glyphs, sprites and a font.
External origins are blocked and recorded. Browser versions/revisions, build
and input hashes, command exits, console/network diagnostics and failure
screenshots/traces/video are retained under `evidence/P06/assets-runs/`.

The TLS certificate is an isolated one-day localhost fixture. The browser's
certificate exception applies only to this fixture; W02's separate trusted TLS
proof remains its own evidence. Viewport/touch emulation does not establish
physical-device acceptance. The validation page is an independent engineering
fixture, not the W04 product map shell or the full private-overlay scenarios.
No actual India coverage/source admission/rights, national builds, production
deployment or whole OG08 acceptance follows from it.
