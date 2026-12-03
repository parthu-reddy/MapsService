# Phase 9 validation

```bash
python3 -m unittest discover -s tests/deploy -v
python3 scripts/deploy/stack.py verify      # the map:* checks below run on every verify
```
Named assertions, through the production chain (CP-077):
- `basemap_tilejson`: `GET /public/<sha256 of snapshot manifest>/basemap.json` returns 200 `application/json` whose tile
  URL is under the deployment origin;
- `tile`: one tile it advertises returns 200 with the vector tile MIME type and a declared encoding;
  `tile_range`: a range request for the snapshot archive returns 206 with its `PMTiles` magic (fixture), or 404 for the national
  build, which has no PMTiles archive;
  `tile_conditional`: the tile's ETag returns 304;
- `release`: `GET /assets/<release>/release.json` returns 200, and its hash equals the one the web build embedded;
- `admission`: every served data manifest is a synthetic fixture or names the H6-admitted source hash (`synthetic: false`,
  `production_admitted: true`), and `release.json` carries the matching flags;
- `attribution`: the TileJSON carries the ODbL/OpenStreetMap notice (the fixture notice for fixtures);
- `coverage`: every pinned sample tile from zoom 8 up returns its exact bytes through the public hostname;
- `profile_health`: public, assets and martin are running with no restarts.

Guard proof: prepare a fixture copy with `production_admitted: true` in a scratch directory; `stack.py configure
--fixtures <scratch>` must refuse before building or sending anything (exit 1, `map data refused`). Automated: `python3 scripts/deploy/guard_proof.py`
(exit 0 only if exit code 1, the message and unchanged runtime fixtures are all observed; writes a receipt). Unit guards:
`tests/deploy/mutations/phase9.json`, run with `python3 scripts/testing/mutate.py`.

Visual check of the rendered map is the user's (tracked in the checklist as a user observation). No end-to-end
browser suite is written.

National basemap (before cutover, repeatable): `python3 -m unittest discover -s tests/deploy`, `go test ./internal/mapsource
./internal/publicmaps ./internal/mapassets`, `python3 scripts/testing/mutate.py tests/deploy/mutations/phase9.json --out <dir>`
(every mutation `killed`), `python3 scripts/deploy/national_basemap.py prepare --build <dir>` and
`python3 scripts/deploy/national_local_check.py` for the local chain and browser check.
