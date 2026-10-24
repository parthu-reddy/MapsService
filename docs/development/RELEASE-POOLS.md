# Bounded release pools and public client pins

`internal/releasepool` is an unmounted Go coordinator for public graph, tile and
search adapters. `examples/release-pinned-client` is a standalone TypeScript
consumer and rendered MapLibre engineering example. Default product services
retain their existing routes and release state. Product identity remains deferred.

The host supplies a `releases.Store` registry and one verified adapter for each
service. `Warm` independently resolves the admitted set, checks every declared
service component against that set and probes all adapters before registration.
The host must bind those component references to the actual decoded native
artifacts/processes; descriptors alone do not prove native compatibility or source
admission. Each Close callback releases a set-owned resource lease; shared native
processes require host reference counting. The host owns failed-warm cleanup.

`Acquire` observes the durable complete active CAS pointer. An unwarmed active
set returns unavailable; requests never fall back to another set. One lease pins
all three services for a request chain. Snapshots copy mutable maps. Admission
and candidate review generation are rechecked before buffered response projection;
rejection then readmission cannot revive an old warmed generation. Only public
adapters are allowed. Release pins confer no private authority, and no private
projection, cache or credentials pass through this interface.

The host explicitly sets a one-second to 24-hour supported client window and a
one-millisecond to 30-second request deadline. There are at most four sets and
32 chains per set. Adapter responses are capped at 2 MiB and buffered. Adapters
must honor cancellation and their own request/output budgets; these are local
engineering limits, not a capacity SLA. Close cancels a chain and waits for active
adapter operations before releasing its drain count. Retirement never closes an
active set or one with live chains; a previously active set also waits for the
session window, including its exact cutoff. Candidate retirement is explicit.
No GC, deletion or user-state rollback is performed.

Manager state is process-local. After restart the host must rewarm actual adapters
and reconcile durable publication, support-window and reference state before
serving older clients. An unknown/retired explicit pin receives a reload response;
there is no guessed reconstruction or silent release substitution. Distributed
retention/GC and full restart/recovery admission remain later operator work.

## Public engineering HTTP contract

The trusted host supplies the absolute base, either `/` or a proxy subpath such
as `/maps-service/`. The following routes exist only when that host mounts them:

- `GET {base}v1/context`: no-store current release hash, contract 1, conservative
  session expiry and exact same-origin service base URLs.
- `{base}v1/sets/{64-lowercase-hex-release}/{graph|tiles|search}/{public-path}`:
  GET/HEAD; graph/search adapters may also accept POST. Adapter paths are public
  and bounded; no private service alias is provided.

Successful responses name `X-Maps-Release` and `X-Maps-Contract: 1`. Public tile
responses use an ETag derived from the set hash and exact body, with mandatory
revalidation (`public, max-age=0, must-revalidate`). Current admission is checked
before conditional 304 responses. Search and graph responses are no-store.
Caller cookies, authorization and forwarded headers are stripped; backend
Set-Cookie, redirects and arbitrary headers are not projected. This interface
does not yet implement range/encoding/CORS contracts of actual native map hosting.

Expired/retired/unpublished explicit pins return 409 `RELEASE_RELOAD_REQUIRED`;
unsupported API majors return 426 `CLIENT_UPGRADE_REQUIRED`; unavailable adapters
or admission return 503 `RELEASE_UNAVAILABLE`; chain/set quotas return 429
`RELEASE_BUSY`. Errors are no-store with explicit reload guidance. A handler must
not return private data just because its release context is valid.

The TypeScript client pins its first validated context, including concurrent
connects, validates exact service origins/paths, and omits runtime credentials.
It never replaces an existing pin on an automatic retry. After expiry or upgrade,
the user explicitly reloads/recreates the renderer. The example's style includes
only versioned synthetic GeoJSON; actual MVT/TileJSON/glyph/sprite/search and
main application adapters remain separate integration work. No renderer state
injection is called a user journey.

## Reusable proof

```sh
python3 scripts/releasepool/registry.py
python3 scripts/releasepool/native.py
python3 scripts/releasepool/browser.py
python3 scripts/releasepool/browser.py --base /maps-service/
python3 scripts/releasepool/regress.py
```

Use the documented permitted host context for browser/regression commands on
this Mac. `--project`/`--grep` create labelled selective browser attempts; regression
`--resume <report>` reuses only passed children with exact input/artifact hashes.
Each attempt retains commands, source snapshots, dependency/browser revisions,
build/input/artifact hashes and failures separately. Go snapshots are inert.

Registry evidence runs actual least-privilege PostGIS transactions and database/
process restart with admitted-set lookup, review-generation and byte-integrity
faults. The native graph proof reuses hash-checked immutable tiny G1/G2 files and
runs actual pinned Valhalla services through request chains across a switch.
Their registry/tile/search adapters are explicitly synthetic. The browser proof
uses a real Go coordinator and rendered controls in five pinned projects at root
and subpath; mobile projects are emulated. Normal navigation supplies a harmless
HttpOnly canary; raw ingress independently verifies public credential omission.

The fixture's publisher switches/clock are isolated test controls. Neither those
controls nor a fixed-principal database test establish authenticated product
publication. These checks do not close original scenarios, real source rights,
India coverage, actual cross-service artifact admission, distributed retention,
physical devices, rated capacity or production acceptance.
