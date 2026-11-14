# Current local feature composition

7 November2026. These are isolated synthetic engineering checks. The existing
source admission and stronger-authentication gates remain separate.

The owned local stack serves public map assets, native directions/search/POIs,
synthetic postal boundaries and terrain, bounded routing analyses, and Java-backed private areas/resources,
saved routes, road sections and metadata. Private routes use a fresh current Java
decision and independent Maps grants. Ordinary OTP cannot publish or act as a
machine. A Maps sign-in retains shared session slots and explicit replacement.

## Repeatable operator setup

Use JAVA_HOME=/opt/homebrew/opt/openjdk@21 and the pinned Go environment from the
integration instructions. The base command is scripts/dev/local_identity_stack.py
up. This creates only disposable owned local dependencies. Prepare public map
artifacts with the existing public-map fixture workflow before expecting a map.
The optional commands reuse retained, independently verified artifacts:

- scripts/dev/local_routing_fixture.py --retained-runtime PATH: PATH contains
  g4/ and corpus.json. Later calls reuse the verified local copy. This creates
  absent scoped roles, never drops a database or rotates an existing credential.
- scripts/dev/local_postal_fixture.py: bounded synthetic intake and exact graph.
- scripts/dev/local_discovery_fixture.py --retained-runtime PATH: PATH contains
  candidate/ and acquired/. Later calls reuse the verified local index copy.
- scripts/dev/local_terrain_fixture.py: bounded owned analytic grid and the
  existing renderer. It rebuilds the configured web app using prepared map pins.

Normal compose commands retain enabled routing/postal/discovery configurations.
The standard down command verifies owned optional volume labels. No global prune.
The normal web rebuild reuses exact synthetic map manifests and matching origin;
terrain is selected only by the explicit local runtime flag.

## Private saved-area analysis

POST /api/v1/spatial/relations uses the existing private Java/Origin/CSRF guard.
The new private_selection is exclusive with explicit target/candidates or postal
selection. Its body is crs=EPSG:4326, private_selection={target:{id,revision},
candidates:[{id,revision},...]}, limit=1..32, optional cursor and include_geometry.
Target and candidates have distinct canonical area UUIDs and positive revisions;
there are1..48candidates. Approval, current read grants, exact current revisions,
active validated areas and final identity expiry are checked under one locked
transaction. Unknown/hidden/stale/archived selections all return404 without data.
Cursors bind issuer/subject, references and actual target/candidate bytes.

## Person exports

POST /api/v1/resources/{uuid}/export-jobs accepts an empty body and returns202
{id,state:queued}. POST /api/v1/resource-jobs/{uuid}/execute accepts an empty body
and returns200 {state:complete}. GET /api/v1/resource-jobs returns up to 50
unexpired, currently authorized summaries for the active creator. It returns
only job ID, resource ID and current state in resource/job ID order and fails
the response if the authority database is unavailable. GET the job returns
{id,state}; GET its download
returns the canonical export JSON with private,no-store. Each request uses fresh
Java authority. Enqueue/execute require exact Origin/CSRF. The stored15-minute
expiry is retention, never delegated authority. A different user cannot execute
or fetch the job. Every download checks current export permission and resource
epoch, including the browser's Download action. Machine execution remains closed.

## Terrain

MAPS_TERRAIN_CONFIG selects version1/mode synthetic and a manifest_sha256. Its
adjacent manifest.json/raster.f32 are read-only, bounded and hash-verified. The
public gateway admits GET/HEAD /terrain/capabilities.json and immutable
/terrain/{hash}/{dem|hillshade}/{12..14}/{x}/{y}.png only. Public requests omit
account credentials and do not validate a human session. The handler checks
configuration/manifest and descriptor identity before/after serving. Small grids
retain at most4MiB of verified bytes; larger sources stream. Existing two-second,
two-renderer/sixteen-waiter limits, void/footprint/pixel and source fences remain.

Final browser evidence is recorded in the integration packet decisions. It uses
the actual Java/Redis/DB/gateway/Go/native engines and rendered controls, with
ordinary temporary HTTPS and certificate checks enabled. Root Chromium is
verified; this does not certify other browsers/devices, real data, recovery,
rated load or Oracle. The absent historical session ledger was not reconstructed.


## Bounded routing analyses

Add --analyses to local_routing_fixture.py. This explicitly upgrades only the
known owned directions configuration, retains it in normal local lifecycle
commands and starts four physically separate capped workers. Existing custom
configuration, real sources, mismatched pins and unowned volumes are refused.
No database reset or credential rotation is needed. The default compose profile
keeps these workers and routes absent. No host ports or database credentials are
added to the workers.

Public GET routes/analyses/capabilities and POST routes/{matrix,optimise,
isochrones,match,elevation} reach the same routing coordinator. Gateway response
budgets are22/22/12/10/3seconds respectively; the domain retains20/20/10/8/2seconds.
Input is1MiB and output2MiB. Per-feature slots, quotas, source/profile/coverage
proof and exact release pins remain in the existing adapter. All browser calls
omit account credentials even while signed in. The UI reuses Directions inputs
and exposes results, clearing/cancellation and source limits explicitly.

Elevation is a separate129×129 owned analytic point grid,450m resolution and
synthetic vertical datum, pinned independently from rendered terrain. Unknown
heights remain unknown; no road grade, real DEM admission or survey claim.
