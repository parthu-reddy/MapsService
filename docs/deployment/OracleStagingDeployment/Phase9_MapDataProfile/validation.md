# Phase 9 validation

```bash
python3 -m unittest discover -s tests/deploy -v
python3 scripts/deploy/stack.py verify --map-data
```
Named assertions, through the production chain (CP-077):
- `basemap_tilejson`: `GET /public/<sha256 of snapshot manifest>/basemap.json` returns 200 `application/json` whose tile
  URL is under the deployment origin;
- `tile`: one tile it advertises returns 200 with the vector tile MIME type and the encoding the manifest declares;
  a range request returns 206; a conditional request returns 304;
- `release`: `GET /assets/<release>/release.json` returns 200, and its hash equals the one the web build embedded;
- `admission`: every served data manifest has `synthetic: true` and `production_admitted: false`, unless an H6 record
  names that manifest hash;
- `profile_health`: public, assets and martin are running with no restarts.

Guard proof: prepare a fixture copy with `production_admitted: true` in a scratch directory; `stack.py up --map-data
--fixtures <scratch>` must refuse before sending anything.

Visual check of the rendered map is the user's (tracked in the checklist as a user observation). No end-to-end
browser suite is written.
