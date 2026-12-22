# Bounded release pools and public client pins

## Configured public startup

`cmd/maps-release` is the normal configured serving entry point for the existing
bounded engineering adapters. Build it with the pinned Go toolchain and provide
`MAPS_RELEASE_CONFIG` pointing to an absolute, non-symlink JSON file shaped like
`config/public-release.example.json`. `deploy/Dockerfile.release` packages this
binary independently from the unchanged foundation image. The listener opens
only after the durable active set and every native adapter are verified.

The configuration selects existing read-only graph/map/assets/search bundles,
the graph engine's actual protocol endpoint, native Martin, the profile corpus,
and exact coverage, postal and discovery release IDs. `descriptors_directory` contains one
canonical `<component-kind>.json` for every manifest component. Each file must
match the active registry manifest's SHA-256. The database connection string and
raw 32-byte cursor key are read from separate regular files; do not put their
contents in this configuration or documentation. The database principal must
already have the existing serving/read and row-lock capabilities. Startup never
bootstraps, migrates, imports, registers, reviews or switches publication.

Build the ordinary `apps/web` client with `MAPS_PUBLIC_BASE` set to the hosting
path (`/` or `/maps-service/`) and no public-release Vite override. Serve that
build from `web_directory`. The browser discovers only its same-origin
`<base>api/v1/release/bootstrap`, then connects to the existing public pool under
`<base>api/v1/release/v1/`. Discovery is capped at 1 KiB/five seconds, rejects
redirects and foreign/different bases, and omits credentials. An unconfigured
foundation retains its existing unavailable-release/retry UI.

One active set is reconstructed per process. Admission remains live in
`releases.Store`; later revocation denies every service, and an unwarmed changed
active pointer cannot select a fallback. A process restart rebuilds from the
same durable publication. Graceful shutdown drains HTTP before closing native
adapters and the four-connection database pool. `/healthz` reports liveness and
`/readyz` rechecks the existing complete public-context readiness contract.
The public host has no identity, publishing, resource-editing or fixture routes.

The existing `"mode":"engineering"` configuration retains its bounded synthetic
adapters. The separate loopback-only `"mode":"regional_development"` configuration
now composes a sealed real-source Bengaluru development bundle through the same
Go entry point and ordinary workspace. See [the functional regional guide](REGIONAL-FUNCTIONAL-BATCH.md)
and `config/regional-release.example.json`. It uses a read-only local registry,
not production source admission/publication tables. Production mode refuses.
Distributed reconstruction/retention and production deployment remain separate
work. The original opt-in examples below retain their historical scope.

Reusable native/process/browser verification:

```sh
python3 scripts/releasecomposition/probe.py --startup
python3 scripts/releasecomposition/probe.py --startup --base /maps-service/
```

These extend the existing owned native fixture and live browser journey, with
no automatic retry. Missing active publication and descriptor mismatch must
exit without a listener; a fresh process recovers the same publication. The
ordinary browser build exercises real map/search/directions, postal exploration and source-feature detail and current durable
admission through Chromium and Firefox at each hosting path. Fixture controls
exist only in the outer integration-test listener, not in `maps-release`.

`internal/releasepool` coordinates public graph, tile and search adapters, plus a separately verified optional public postal adapter.
The configured host above mounts it explicitly; the foundation remains unconfigured. `examples/release-pinned-client` is a standalone TypeScript
consumer and rendered MapLibre engineering example. Both it and the opt-in main
workspace share `apps/web/src/map/release.ts`. Default product services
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
all configured services for a request chain. Snapshots copy mutable maps. Admission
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

New browser contexts re-probe graph, tiles, search and configured postal in that order under the
single acquired chain deadline. A post-warm backend outage returns no-store 503;
there is no partial context or automatic fallback to a different set. After the
probes, current admission/review generation and the complete active publication
are checked again. A switch during probing refuses that attempt; a later explicit
context request can select the current set. Probes execute without the manager
lock, remain counted during cancellation/drain, and must honor their context.
This is point-in-time readiness, not a guarantee that later requests cannot fail.
Existing explicit pins retain their own release/admission/window contract.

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
- `{base}v1/sets/{64-lowercase-hex-release}/{graph|tiles|search|postal}/{public-path}`:
  GET/HEAD; graph/search adapters may also accept POST. Adapter paths are public
  and bounded; no private service alias is provided.

Successful responses name `X-Maps-Release` and `X-Maps-Contract: 1`. Public tile
responses use an ETag derived from the set hash and exact body, with mandatory
revalidation (`public, max-age=0, must-revalidate`). Current admission is checked
before conditional 304 responses. Search and graph responses are no-store.
Caller cookies, authorization and forwarded headers are stripped; backend
Set-Cookie, redirects and arbitrary headers are not projected. Public tile adapters
retain gzip negotiation and `Vary: Accept-Encoding`; validators bind the release
and exact encoded body. HEAD and 304 retain representation metadata. Native
public wildcard CORS and GET/HEAD OPTIONS preflight pass through a finite header
allowlist with no credential allowance. Only tile adapters can receive OPTIONS.

For a verified identity archive advertising byte ranges, the coordinator buffers
the complete bounded representation, validates one requested range and applies
Range/If-Range against its own full-release ETag. Partial responses retain that
validator; stale or weak If-Range returns the complete representation. Multipart,
duplicate, malformed, overflowing and unsatisfiable ranges return 416 with the
complete size and no-store. Admission/cancellation and response-size checks run
before either conditions or range projection. Streaming and archives above the
existing 2 MiB budget remain unsupported.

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
main application adapters remain separate integration work. Safe public transport
failures log operation, code-owned stage/cause, elapsed time and response request
correlation, without paths, resource IDs, headers or arbitrary exception strings. No renderer state
injection is called a user journey.

## Reusable proof

```sh
python3 scripts/releasepool/registry.py
python3 scripts/releasepool/native.py
python3 scripts/releasepool/browser.py
python3 scripts/releasepool/browser.py --base /maps-service/
python3 scripts/releasepool/regress.py
```

The native runner also executes the context-readiness fault/race inventory and
actual G1/G2 probes/routes through a disposable transport outage and recovery.
The engines remain real; publication authority and tile/search callbacks remain
synthetic. The existing recorder/finalizer accept `--readiness` for this scoped
continuation, preserving historical manifests instead of counting them as fresh
executions. Main public-client composition remains separate work.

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

## Opt-in main public workspace

Set `VITE_PUBLIC_RELEASE_BASE` at build time to the trusted coordinator base,
such as `/maps-service/`. The default build leaves this unset. This entry mounts
`ReleaseWorkspace` without session/account/private components. It reads the one
`bootstrap` document below that base (context, route capabilities, search options,
notices, assets and features) and pins a single client from it before the existing
workspace, search and directions panels mount. Style
changes and Retry map recreate the renderer with that same client and pin. A
backend error never automatically fetches a new context. Reload current map is
explicit navigation, recreates all panels and can select a new complete set.

The tile adapter's `map.json` returns version 1, `assets` (the exact asset-release
index URL) and `tilejson`, both beneath the chosen set's tile service. The client
bounds `map.json` to 4 KiB, the startup document to 16 KiB and contexts to 64 KiB. The existing 17-file asset
SHA-256/MIME verification, 1 MiB display limits, exact routing/search validation
and map resource allowlist remain. Public graph POST and encoded search queries
use the same credential-omitting transport; successful and domain-error replies
must carry the expected release/contract headers. Service transport has a 20 s
ceiling; existing panel and asset deadlines still apply. Safe failure logs contain
operation, stage, duration, code-owned cause and bounded request correlation.

Postal exploration, saved routes, metadata, road/area authoring and session
integration have separate release/authority contracts and remain unmounted in
this opt-in entry. Its browser fixture uses synthetic hash-checked renderer
resources and immutable native search/directions replay. The native tile decoder
and bootstrap proof are separate; this is not a complete live native product stack.

```sh
python3 scripts/releasepool/browser.py --workspace --project chromium-desktop --project firefox-desktop
python3 scripts/releasepool/browser.py --workspace --project chromium-desktop --project firefox-desktop --base /maps-service/
```

The existing runner owns unique builds/listeners and retains every attempt. The
workspace recorder observes actual outgoing browser headers, then forwards exact
responses through an isolated API cookie jar before delivery so empty error bodies
remain auditable. Raw server ingress independently checks credential absence.
Test publisher/expiry/outage controls remain synthetic faults. Default activation,
combined live native graph/tile/search, real source/India, distributed recovery,
operator/device/full-original/production and whole-unit acceptance stay open.

## Public graph adapter review correction

`releasegraph.Config.Probe` returns `routinggraph.Proof` from the pinned pool.
Construction and every successful projection compare graph, immutable pool
smoke-profile, ready status and finite positive canary; routing retains separate
per-mode calculated profile identity. The owning handler validates once. At most
2 MiB is buffered before successful data passes the full live check; invalid
requests retain the owning status/body/Allow header without extra native I/O.
Readiness output is capped at 64 KiB. Final cancel/close, overflow and redirect
checks withhold all bytes. Nested diagnostics reuse the coordinator response ID.

```sh
python3 scripts/releasegraph/verify.py --native --shared
```

Scoped race/compile/vet, the actual three-adapter native fixture and current
CI/lifecycle/packaging retain immutable snapshots and failures. No browser proof
is added. Live workspace rendering, historical canonical-integrity and original/
source/India/device/operator/distributed/production acceptance remain open.

Live opt-in workspace verification reuses that same owned native composition:

```sh
python3 scripts/releasecomposition/probe.py --workspace --project chromium-desktop --project firefox-desktop
python3 scripts/releasecomposition/probe.py --workspace --base /maps-service/ --project chromium-desktop --project firefox-desktop
```

Each command retains fresh evidence under `evidence/P13/release-composition-runs/`,
one 90-case profile certificate, the unchanged native composition assertions and
two rendered journeys through actual Martin/assets, restored Nominatim/PostGIS
and Valhalla. Browser requests stay on the owned loopback origin, omit credentials
and share one immutable release pin. A separately labelled ingress network exposes
only the workspace listener; native engines stay on the internal network. Failure
traces/screenshots and all first attempts remain separate, automatic retries are
off, and label-checked cleanup removes only that run's containers/networks.
All source/descriptors are synthetic bounded fixtures; default product activation,
source/India, postal/private/identity/distributed/operator/device/production and
whole-unit acceptance remain open. This extends the existing fixture rather than
adding another routing/search implementation.


## Postal and canonical features in the configured workspace

`postal_release` is now an explicit required startup configuration field. The normal host supplies `internal/releasepostal` and advertises the same-pin `postal/` service. Retained standalone three-service clients remain valid and never fall back to an unpinned postal endpoint. Constructor payloads for coverage/postal/adjacency bind the complete bounded postal read model, binary-exact geometries and exact graph/boundary context. Each readiness/request/projection rechecks that model; current release admission gates all four services. Bounded readiness refuses over 1,000 rows per table or 1 MiB total read-model data. Country-size sealing remains offline future work.

PIN/explicit-coordinate search reuses the same verified postal store and binding. The rendered explorer supports boundary/neighbour geometry, corners, current release metadata and style/retry restoration. The source inspector reuses the existing checked search-feature endpoint; a selected tile display reference can resolve its available source detail, and missing source detail is not invented. Lookup is explicit, canceled/fenced when selection changes, bounded and credential-free. Private area/road/saved-path operations remain unmounted in this host.

Public UI proof uses separately authored synthetic postal geometry and the existing actual native engines. The original exact postal graph builder computes the fixture relations; no rounded shared-edge value is used as a canonical oracle. Actual Bengaluru pipeline evidence remains separately inactive and does not become source admission or a public release.

Postal cursor signatures use a purpose-derived HMAC key from the configured private root key. The same release's opaque neighbour continuation survives an actual process restart; discovery and postal signing purposes remain distinct. The existing startup fixture captures page one before restart and requests the remaining corner page afterward. No private key bytes are logged or placed in configuration JSON.
## Durable serving windows and named bundles — 26 October 2026

Configured engineering hosts now derive serving eligibility from the existing
durable publish/revert journal under the publication singleton lock. The active
pointer, unique ordered publication revisions, exact candidate review generation
and database clock determine the remaining window. Warm alone cannot publish a
candidate. Expiry, rejection/readmission and process restart cannot renew an old
publication; a fresh explicit publication is required. Corrupt/unavailable journal
reads fail closed with safe correlated `release_retention` diagnostics.

`retained` is an optional map from complete release SHA-256 to a complete
engineering startup configuration. Each child uses the same listener/public URL,
web directory, database credential file and cursor-key file; nested maps refuse.
At most three named entries plus an unnamed active fallback can warm. List the
current and prepared/previous bundles by hash to support a live switch followed
by restart without rewriting the configuration. Startup selects the active hash's
named bundle before loading descriptors, and independently verifies every other
configured bundle against its own durable manifest and actual native adapters.
An admitted prepared bundle stays unservable until an explicit publication.

The primary fields remain the active fallback for existing configurations.
Retained bundles must stay present/healthy while configured; the host never
substitutes current artifacts for missing old ones. Remove an expired bundle from
configuration at the operator's controlled drain/restart boundary to release its
resources. The pool's explicit Retire also checks the durable window and local
in-flight drain before closing its own adapters. Neither operation deletes source
artifacts, registry history or user data. Physical artifact GC, production storage
reservation, deployment routing and full operator acceptance remain separate.

The existing startup composition now verifies prewarm-before-publication refusal,
a live switch, named active selection despite an unusable fallback path, four
old-service pins after actual process restart, expiry across repeated restarts,
corrupt journal rejection, readmission fencing and explicit revert. The two sets
share real native component bytes and have different complete manifest hashes;
the earlier independent G1/G2 test retains changed-graph path evidence.


## Prior/current application compatibility

`python3 scripts/releasecomposition/probe.py --startup --analyses` now mounts the
retained prior compiled host and its exact prior browser bundle read-only, with a
separately hash-verified prior bundle for `/maps-service/`. Current and prior
processes check graph, tiles, search, postal geometry/neighbours and private-path
refusal on one durable registry. The owned fixture switches the browser-facing
proxy explicitly between the two processes; the identical existing live journey
then checks rendering, search/detail/directions, postal style/retry, revocation
and credential omission against each actual web build. The fixture retains the
prior process until all browser cells finish. Public/native/runtime endpoints
are unchanged; this selector is compiled only into the test fixture.

This is bounded compatibility on the shared engineering schema/artifacts. It does
not establish all deployed product versions, destructive backfills, private
identity flows, operator deployment, physical devices or production admission.


Retirement also holds the durable publication singleton through its local
in-flight check and adapter close (`Store.WhileRetirable`). This prevents a
concurrent publisher changing eligibility between expiry lookup and close. A
real SQL barrier in the native fixture verifies that serialization and cancelled
publication has no effect. A durable registry that cannot supply this fence
refuses retirement. Callbacks are trusted bounded local resource cleanup; they
must not publish or delete user/source data.
