# Phase 1 — signed-in areas, notes and relations on staging

Goal: on maps.labouffe.in, an approved signed-in user can create, read, update and annotate saved areas anywhere in the
admitted India coverage, and run `POST /api/v1/spatial/relations` over them. Saved routes stay off (D2).

## Coverage (the validator's product coverage)
- Source: the admitted postal boundaries (Kaggle `All_India_pincode_Boundary-19312.geojson`, sha256 `fda259ea…`).
  The user decided on 3 Nov 2026 that this source is valid, and on 3 Dec 2026 that it is served on this host.
  The retained national postal build (`config/deploy/national-services.json` `postal`) is the input; nothing is
  downloaded.
- Product coverage is the exact union of those boundaries. The rows are cut into grid cells, and a cell over the
  10,000-point schema limit (`spatial.postal_coverage` CHECK) is split in four until every cell fits. Vertices are
  snapped to 1e-9° so neighbouring cells meet exactly. Nothing is simplified.
- A new release of `source_kind='admitted'` gets rows in `spatial.postal_releases`, `spatial.postal_sources`
  (`role='coverage'`) and `spatial.postal_coverage` (`purpose='product_supported'`). The owner role loads them on the VM
  with `scripts/deploy/area_coverage.py`, from the retained build, inside one transaction.

## Code (`internal/areas`, `internal/privateareas`)
- The validator stops holding the union in memory. It checks `ST_Covers` against the union of the cells the geometry
  intersects, using the GiST index. Its snapshot identity is the release, the coverage release, the source pins and
  the ordered cell hashes, computed once at startup.
- The 64-region and 10,000-point caps on the whole coverage are replaced by one bound: at most 4,096 cells, each within
  the schema's limit.
- The config's `mode` names the coverage release's `source_kind` (`synthetic` or `admitted`), and the validator refuses
  a mismatch. The only-synthetic rule is deleted, not kept beside the new one.

## Deploy
- `stack.py` creates `areas_runtime` (LOGIN NOINHERIT, granted `maps_spatial`, CONNECT on `maps`) the same way as
  `relay_runtime`, with a generated password. The DSN uses `verify-full` and the database CA.
- `vault_secrets.sh` writes `areas-dsn` and `areas-config.json` to the edge's protected run directory (UID 65532,
  mode 0400).
- The compose file sets `MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json` on the edge.

## Automated live check
`scripts/deploy/private_features_check.py`, run by `stack.py verify` on every deploy. It checks:
- the edge has the areas config;
- the coverage release and its cell count match what was loaded;
- an anonymous `GET /api/v1/areas` gets 401, not 404;
- the edge's startup log has no `private_area_startup_refused`.

Every value it prints passes a redactor that removes passwords in DSNs.
