# Bounded local search index candidates

Run the reusable native lifecycle inventory with:

```sh
python3 scripts/searchindex/probe.py
```

The first-party release validator is Go (`internal/searchindex` and
`cmd/maps-search-index`). Python collects immutable run evidence and controls
owned Docker fixtures; it is not an application search service. The native
engine is Nominatim 5.3.2, pinned to the arm64 image digest in
`config/searchindex/candidate-v1.json`. This is a local engineering candidate,
not the final stack/version or production deployment decision.

The runner needs that exact image locally. The recorded resolution and first
pull are under `evidence/P11/image-inspection/`. It uses `--pull never` during
tests. A missing image fails setup; it does not select a floating tag. The amd64
image is not exercised or claimed by this inventory.

Each run owns unique containers and `.tools/P11/<UTC>/` candidate directories.
Containers have no network, published ports, application database mounts,
credentials or replication feed. The Nominatim API binds only their loopback
interface; PostgreSQL uses a Unix socket and a fresh, separate database cluster.
The upstream image's download/startup scripts are not run. Optional external
Wikipedia/TIGER/postcode data is absent; native QA reports this limitation.
`nominatim serve` is the upstream development server, used only in these isolated
fixtures. Product search routes remain unmounted.

The operator CLI is intentionally limited to inactive candidates:

```sh
maps-search-index prepare --root OWNED_EMPTY_CANDIDATE --acquired-root OWNED_INPUTS
maps-search-index seal --root /candidate
maps-search-index verify --root OWNED_CANDIDATE
maps-search-index probe --root /candidate --expected-release sha256:EXPECTED_HASH
```

Preparation reads `source-manifest.json`, `osm-config.json` and `config.json`
from the acquisition root, then reuses P04's acquired-object hash and complete
OSM-reference validation. The adapter currently requires synthetic XML, with
the existing 1 MiB / 1,000-element / 10,000-reference bounds. It does not admit
received real sources. Configurations require the pinned image, full import,
ICU tokenizer, no replication or advanced prefix, and a small declared fixture
bbox. Each canary must match an exact source-backed node identity, name and
coordinate. The bbox is fixture metadata, not official product coverage.

The immutable plan identifies exact source, acquisition manifest, OSM projection
config and search config bytes. Changes to any input get a distinct release;
repeat preparations have identical bytes. Import/restore commands and the
native shell recipe are independently hashed in the run evidence. Native
PostgreSQL dumps need not be byte-reproducible between separate imports; their
actual bytes receive a separate snapshot hash.

Sealing requires the actual native status, both forward/reverse canaries and
database identity. It adds a source/release marker only to that private index,
then produces a real bounded `pg_dump` and exclusive manifest. Probe verifies
all input and dump hashes, marker, native version and actual canaries. Its DB
and HTTP endpoints are fixed local endpoints, with HTTP proxy/redirect fallback
disabled. The tested `www-data` query role cannot modify either the marker or
native `placex` table. Import/seal uses an isolated native import administrator;
this is not a proposed production privilege configuration.

Limits are 256 MiB per snapshot, 64 KiB metadata/HTTP responses, four canaries,
two seconds per native HTTP call, eight seconds per probe and 45 seconds per
seal. Native containers have two GiB RAM, one CPU and 256 PIDs; import waiting
is bounded at 150 seconds. Real 64 KiB snapshot scratch exhaustion is tested
inside only the failing candidate. Database and image storage are measured in
the retained logs; these are not India-scale capacity estimates or host-disk
exhaustion tests.

Partial output remains an unsealed failed attempt. Retry uses an empty snapshot
directory, rechecks native QA and reconciles only an exactly matching marker.
Previous candidate files and the last-good database are preserved. Restoring a
dump into a fresh cluster retains the release/snapshot identity while reporting
the new PostgreSQL system identifier. Restart of the same container skips import
and schema refresh, preserving its original cluster and index. No command can
change an application's active release pointer.

The run retains first failures separately from later complete inventories,
commands, tool/binary/config/source/dump hashes, native logs, measured resource
observations and owned-resource cleanup. No browser code or rendered journey
changes in W01; browser integration belongs to W02–W05. Existing browser evidence
keeps its original scope. Source admission, reviewed relevance corpus, official
coverage, POI completeness, privacy/product integration and production acceptance
remain open. Source follow-up stays parked under OG02; this work requests no new
human input.

Upstream references consulted: [installation](https://nominatim.org/release-docs/5.3/admin/Installation/),
[import/freeze](https://nominatim.org/release-docs/5.3/admin/Import/) and
[image source](https://github.com/mediagis/nominatim-docker). The exact tested
commands and observed versions, rather than a documentation page's current patch
heading, define this candidate's evidence.
