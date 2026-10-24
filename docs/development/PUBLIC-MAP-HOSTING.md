# Bounded public map hosting

`python3 scripts/publicmaps/probe.py` runs the reusable P06-W02 native inventory
with zero automatic retries. It owns a disposable PostGIS database, explicitly
configured Martin, Go public server and local HTTPS ingress. Existing previews,
uploads and releases are preserved. It records commands, response bytes/headers,
build/input/image hashes, actual failures and cleanup in a new directory under
`evidence/P06/hosting-runs/`. This is API/dependency integration evidence;
rendered journeys belong to W03/W04 and OG27.

The first implementation is deliberately bounded to a self-authored synthetic
release: at most 256 native z0–14 tiles, 256 KiB per decoded tile, 8 MiB total
decoded tile snapshot and 8 MiB archive. Actual sources, large archives and
production use need their separate admitted adapter and resource/operator gates.
No new source follow-up or human action is requested.

`cmd/maps-public` loads the absolute configuration file named by
`MAPS_PUBLIC_CONFIG`. Its `directory` contains `manifest.json`, `schema.json`
and `basemap.pmtiles`; `public_url` is the operator-owned HTTP(S) base ending in
`/`; `martin_url` is an internal origin without a path or credentials.
`live_fixtures` enables only the reviewed synthetic SQL exercise; leave it false
when that fixture is not needed. `MAPS_LISTEN_ADDR` defaults to loopback 8792.
The separate `deploy/publicmaps/Dockerfile` packages the statically built Go
binary as a non-root scratch image. The source-engineering inventory uses the
existing pinned native client image with the Go entrypoint; it does not alter the
foundation application image or imply a production deployment.

The SHA-256 of exact manifest bytes is the revision. The manifest pins the
schema/archive/MBTiles lineage and each decoded tile hash. Before opening its
listener, Go verifies the bounded files, schema/property agreement and every
XYZ tile fetched from the explicitly named Martin `basemap` source. It takes an
in-memory copy of verified representations; partial/corrupt input aborts startup.
HTTP cannot activate, replace or write a release. A later filesystem change or
Martin outage cannot mutate bytes already pinned by this process. A new manifest
has a distinct URL; deployment/restart and production release orchestration remain
separate operations.

Public routes under `{base}/public/{manifest_sha256}/` are:

| Path | Behavior |
|---|---|
| `basemap.json` | TileJSON 3, explicit XYZ, native z0–14, bounds, public layer fields, string `promoteId=feature_ref`, operator URL and synthetic attribution |
| `tiles/{z}/{x}/{y}.mvt` | Identity or one gzip representation; missing native address is valid 200 empty MVT; out-of-range/malformed address rejects |
| `basemap.pmtiles` | Exact archive bytes, `application/vnd.pmtiles`, identity only, GET/HEAD and single HTTP byte ranges |
| `schema.json` | Hash-pinned public tile schema |

Immutable responses have strong byte-specific ETags, one-year public immutable
`no-transform` caching and matching `If-None-Match`/304. Gzip and identity tile
ETags differ and `Vary: Accept-Encoding` fences their cache identities. A client
that disallows every available encoding receives 406. Archive range offsets are
never transformed; bounded/open/suffix ranges and matching `If-Range` use 206,
nonmatching `If-Range` uses 200. Malformed, unsatisfiable, zero suffix and multiple
ranges use 416 with the total byte length. Multipart ranges are unsupported.

Public CORS is credentialless `*`, with byte-range/ETag headers exposed. Preflight
allows GET/HEAD and Range/If-None-Match/If-Range only. No credentialed CORS route,
private source, arbitrary query/filter, catalogue proxy or general reverse proxy
exists. Unknown routes and query parameters reject. Host/Forwarded fields never
construct published URLs. Public credentials/cookies are not forwarded to Martin.
Existing protected resource routes and identity behavior are unchanged.

`deploy/publicmaps/martin.yaml` disables PostgreSQL auto-publication and names
only `basemap`, `packed` and `public_fixture`. Its `MAPS_MARTIN_DSN` comes from a
private environment file and is never saved with resolved configuration. The
login inherits only `maps_martin`: SELECT on the synthetic public projection and
EXECUTE on the reviewed invoker function; no private schema, writes or owner role.
Migration 0008 installs `tiles_public.public_fixture` as STABLE, since it reads
tables. Prepared calls see newly committed revisions. It requires one positive
revision parameter, rejects over 128 features rather than truncating, and caps
output. Optional `/public/live/fixtures/{revision}/{z}/{x}/{y}.mvt` uses that sole
function and `no-store`, never immutable archive cache semantics.

The bounded `scripts/publicmaps/pack.py` source-engineering helper writes PMTiles
v3 from the verified W01 gzip MBTiles. Its one-root Hilbert directory has at most
256 entries, no leaves or deduplication. The actual pinned Martin reader compares
every packed tile to its original MBTiles hash, independently testing addressing
and byte identity. Format reference: [PMTiles v3 specification](https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md).
The exact Martin image's `--version`, `--help`, parsed explicit config and observed
catalogue are retained; no changeable online config is treated as a version lock.

The dedicated Caddy example preserves `/maps/public/`, enforces TLS SNI/Host and
exposes only the public server. The inventory uses an isolated local CA and
verifies both trusted success and untrusted rejection. Database and Martin have
no host-published ports; only the loopback HTTPS fixture ingress is published.
The general development stack is not implicitly switched to a map release.

Styles, local fonts/glyphs/sprites, rendered empty/seam/overzoom behavior,
second-origin browser integration, private overlay integration, real sources,
physical devices, national capacity and full scenario/production acceptance
remain with their owning work. No full P06 scenario is closed by native-only
assertions and no whole-owner lessons file is due.
