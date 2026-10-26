# Bounded inactive Valhalla jobs

`maps-engine-build` consumes the completed `maps-osm-stream` build-input folder.
It reuses the read-only regional closure verifier, including all source, budget,
manifest and index hashes and reference counts. It does not consume the original
national upload or modify projection/staging/serving data. Build output is an
inactive engineering candidate with `production_admitted: false` and
`published: false`. The original small ingestion adapter limits remain intact.

Run inside an isolated, digest-pinned Valhalla environment with read-only engine
binaries and prepared inputs, no external network, one CPU, 768 MiB memory,
bounded PIDs and a separately capped durable scratch filesystem. The reusable
fixture uses the existing ARM64 Valhalla 3.9.1 pin from
`config/technology/P02-candidates.json`. The Go worker starts only the fixed
`valhalla_build_config` and `valhalla_build_tiles` executables; policy cannot
supply shell commands or additional native arguments.

```sh
maps-engine-build --prepared /prepared/INACTIVE_UUID \
  --output-root /private/engine-jobs --release INACTIVE_UUID \
  --policy /private/reviewed-engine-policy.json
```

The output root must already exist, be operator-private and be disjoint from the
prepared input folder. Keep the same absolute paths across resumes: native
configuration pins its attempt's tile directory. One workspace lock permits a
single native worker, with up to 32 candidate directories. The native process
inherits the lock: death of the Go parent alone does not admit another worker
while the native child still executes. A supervisor must terminate the entire
container/process tree on forced worker death. No job directory is automatically
cleaned, truncated or adopted from unrelated files.

The policy pins `version: valhalla-regional-job-v1`, `engine_image` (full image
reference plus SHA-256 digest), and the exact executable hashes in
`binaries_sha256.valhalla_build_config` and `.valhalla_build_tiles`. The worker
rehashes both binaries before work and completion. The image field records the
operator's declared image; the outer launcher must verify the actual runtime
image digest. Two executable hashes alone cannot attest all dynamic libraries,
the image or a host's execution environment. The native harness records the
Docker image selection and executable pins separately.

Additional required policy fields: `disk_bytes` (1 MiB–1 GiB), `max_files`
(1–4096), `attempts` (1–4), `timeout_seconds` (1–300) and `id_table_size`
(1000–1000000). The fixture selects 128 MiB, 256 files, four attempts,
120 seconds and ID table size 1000 for its tiny network. Input is independently
limited to 64 MiB and 2,000,000 elements. These hard bounds cannot authorize a
national build. Duplicate/unknown policy keys and changed policy bytes refuse.

The disk monitor checks the complete candidate, including retained failed
attempts, every 20 ms and at stage boundaries. One MiB is reserved in accounting
for immutable events/control files; each control document is capped at 64 KiB.
Thus a large file/path inventory can refuse before `max_files`. File count and
directory traversal also have bounds. Accounting is a logical guard with polling
overshoot, not a filesystem reservation; use an outer scratch quota. Actual
filesystem/native failure preserves inactive state. Native exit errors remain
generic; no native error text, paths or source geometry enters worker logs.

Every attempt has a separate `attempt-NNN` directory. An interrupted native
build is retained and restarted in a new attempt; Valhalla's partly mutated
internal pipeline is not resumed. On successful native exit, the worker requires
nonempty graph tiles, fsyncs and hashes all regular output files, and publishes a
checksummed immutable numbered `built` event. Unsupported entries, symlinks and
hard links refuse. Context cancellation, deadline or disk/file quota kills and
waits for the native process group; no automatic retry occurs.

```sh
maps-engine-build --prepared /prepared/INACTIVE_UUID \
  --output-root /private/engine-jobs --release INACTIVE_UUID \
  --policy /private/reviewed-engine-policy.json --resume
```

Resume rechecks the complete prepared input, exact policy and binary identities.
A completed native build is reused only after its entire accepted tree matches.
Completion rechecks input and executable identities, then publishes `build.json`
and a success event. An interruption between those writes reconciles the exact
manifest. A completed retry preserves bytes, modification times and history.
`--pause-after-build` returns after the durable native-build checkpoint and leaves
completion for the next resume. A changed input/policy/engine or corrupt output
refuses rather than replacing accepted work. No publication pointer is written.

Run `make engine-jobs-test` for repeatable verification. It retains first failures,
source/binary/image hashes, native process observation and cgroup kill, distinct
resume/fresh/retry attempts, exact graph comparisons, an independently bounded
native route, resource peaks, actual tmpfs exhaustion, and ownership-checked
cleanup. These are tiny native integration checks, not rendered user journeys,
source rights, regional/national engine capacity, graph legality certification,
India/device/operator/production or complete original scenario acceptance.


## Four-item regional synthetic batch

`make engine-regional-jobs-test` extends the same nine native inventories with
native deadline and disk-accounting failure cases. It prepares one connected
224-by-224 self-authored grid (50,176 nodes, 99,904 road segments, 150,080 elements,
199,808 references and 4,599,325 PBF bytes) for all four items: measured build,
actual native-kill recovery/output integrity, native deadline/quota refusal and
strict immutable-policy retry, and independent east/north/diagonal routing.
The native test never treats a relaxed policy as resuming the original job.

The regional policy selects 256 MiB disk accounting and 1,024 files within the
existing worker bounds; memory/CPU/deadline stay 768 MiB/one CPU/120 seconds.
The current batch passes in 53.452 s; fresh/recovered workers take 10.999/11.558 s,
with maximum observed worker peak 267,878,400 bytes. The completed graph tile is
15,230,960 bytes. Routes return 24,306/24,753/49,059 m within independently derived
spherical grid bounds. These are measurements of one synthetic connected grid,
not estimates for actual regional or national builds or certification of source,
profile legality, publication or production.

The native 8 MiB accounting refusal retains 39,969,528 bytes: 31,580,920 bytes of
observed polling overshoot. Fast native file growth can exceed accounting before
the next poll; this is not a hard filesystem quota. No outer scratch reservation
is claimed. Use separately enforced storage limits for operator workloads. The
separate actual 8 KiB tmpfs-exhaustion inventory keeps its earlier distinct scope.

`--reuse-focused REPORT` verifies each compiled Go/lockfile/fixture prerequisite,
source report hash, command log and executable hash. It follows retained reuse
references to the original passing command; a failed enclosing native run stays
failed. Regional fixture sources are separately hashed and always execute anew.
A combined shared pass may reuse CI/lifecycle/packaging children only when their
entire current input/artifact closure agrees. Savings from batching four separate
full runs have not been measured; no fourfold speedup is claimed.

## Four-item native tile job batch

`make tile-jobs-test` selects the same native harness with `--workload tiles`.
`maps-engine-build` accepts a separate `planetiler-regional-job-v1` policy and
`--engine-root /engine`. The root contains the existing reviewed
`MapsProfile.java`, `schema.v1.json` and the exact `jib-classpath-file` copied from
the pinned Planetiler 0.10.2 runtime. `tile.resources_sha256` must contain exactly
those three hashes; `binaries_sha256` must contain only `java`, and
`id_table_size` must be zero. `tile.bounds` is exactly four finite WGS84 numbers,
within ±180 longitude/±85 latitude, ordered and at most one degree per dimension.
Input/output/resource folders must be disjoint from the output workspace.

The fixed Java source-launch recipe uses a 768 MiB heap, UTC, one thread, z0–14,
explicit source/output/scratch paths, no downloads or Wikidata, and
`--mmap-temp=false`. The last option retains disk-backed sorting without reserving
the large sparse feature chunk used by Planetiler's mmap sorter. The pinned
[Planetiler storage configuration](https://github.com/onthegomap/planetiler/blob/v0.10.2/planetiler-core/src/main/java/com/onthegomap/planetiler/config/PlanetilerConfig.java)
and [sort implementation](https://github.com/onthegomap/planetiler/blob/v0.10.2/planetiler-core/src/main/java/com/onthegomap/planetiler/collection/ExternalMergeSort.java)
were inspected after the retained first run correctly exceeded logical disk
accounting. The worker removes inherited Java option/classpath environment
variables before native launch; policy supplies no extra commands or arguments.

The launcher must attest the selected runtime image, provide read-only prepared
inputs/resources, disable network, cap one CPU/1.5 GiB memory/128 PIDs, provide
128 MiB executable `/tmp` for SQLite's native library, and enforce a separate
scratch filesystem limit. The fixture uses 128 MiB logical candidate accounting,
256 files, four attempts and 120 seconds. Polling accounting is not a reservation.
The worker pins the Java launcher and classpath descriptor; it does not separately
attest every runtime library. The digest-verified image remains the launcher's
responsibility. Actual sources refuse SOURCE_NOT_ADMITTED with this profile.

Tile jobs reuse the same workspace lock, child process-group ownership,
checksummed immutable events, separate attempts, output hashing/fsync and
completed retry reconciliation. Interrupted native internal stages rebuild in a
fresh attempt. A successful native process must produce a SQLite header and
nonempty MBTiles file no larger than 8 MiB. Completion seals the entire native
attempt and remains `production_admitted=false`, `published=false`. It does not
perform full cartographic QA or create a serving/release pointer. A downstream
admission worker still needs every tile/schema/source and quality gate.

The reusable native inventory independently checks SQLite integrity, bounds and
zoom metadata, decodes every tile through the existing locked MVT verifier and
runs the shared existing seven-layer, large string-ID, Unicode, grade/access,
zoom-transition, point, hole and seam assertions. Fresh and recovered decoded
semantics must match; raw archive hashes are recorded separately. Every profile,
schema/classpath, policy/binary, corruption, deadline/quota and actual tmpfs
failure retains its own evidence. A poisoned JAVA_TOOL_OPTIONS fixture verifies
that inherited options cannot change the recipe. This is tiny synthetic native
engineering proof. Search database jobs, measured larger tile jobs, source/India,
cartography/publication/operator/device/production and whole-unit gates remain.

## Combined search jobs and measured larger builds

`make search-scale-jobs-test` owns one serial batch: current tiny tile/routing
regressions, tiny durable search jobs, and bounded larger routing/tile/search
workloads. `scripts/implementation/probe_search_scale.py --resume REPORT` reuses
only passing reports whose complete input/artifact hashes still match. Mutable
attempts and native databases remain isolated. Compiled engine workers are shared
only after exact Go/module/source/binary and original focused-command checks.

The search policy version is `nominatim-regional-job-v1`; it requires the existing
Nominatim image digest, exact bash/Nominatim/pg_dump hashes, the two read-only
`job-native.sh`/`job-check.py` resources, one to four exact source canaries and a
separate `runtime_files` limit (1–32,768). Existing job-output, routing and tile
file limits remain unchanged. The declared disk budget jointly counts all retained
job output and all separate PostgreSQL attempts. It is a polling guard with
possible overshoot, not a filesystem reservation. Input caps remain 64 MiB and
two million elements; search accepts synthetic engineering sources only.

`maps-engine-build` uses `--native-root` for private database scratch and
`--engine-root` for the pinned native recipe/QA files. All roots must be disjoint.
Both workspace locks are inherited by executing children. Native import/index,
freeze, exact forward/reverse/read-only/marker QA and the actual bounded custom
PostgreSQL dump precede the immutable job seal. Interrupted imports rebuild in a
new attempt; no internal Nominatim-stage resumption is claimed. Completed retries
verify input, policy, binary, resources and sealed output without reimporting.
Dumps from independent imports need not have identical bytes; each receives its
actual hash and is independently restored into a new cluster with exact marker
and canary checks.

The fixture gives each native database an owned, labelled Linux Docker volume;
macOS bind mounts failed PostgreSQL's actual ownership check. Job seals and
prepared inputs remain separately mounted. First failed native database attempts
are archived with their logs before owned volumes are removed. Only exact
matching labels permit removal; active previews, releases, uploads and unrelated
containers/volumes stay preserved. The default search worker has two GiB/one CPU,
a 300-second bound, 16,384 native files, 4,096 output files and one GiB combined
logical storage. Original smaller engine policies and timeouts remain unchanged.

Worker diagnostics retain generated run correlation, elapsed time and finite
search_postgres/import/index/qa/snapshot/shutdown stages with safe error codes.
Native tooling diagnostics remain in owned synthetic fixture evidence. Public
service logs do not receive native stderr, SQL, source values or credentials.
Measurements establish only the exact declared synthetic workloads, with source,
actual regional/national, cartographic/publication, India/operator/device and
production/full original/whole-unit acceptance still separate.


## Actual Bengaluru development pilot

`python3 scripts/implementation/probe_real_region.py` runs a separately inactive native development pipeline on the retained reference-complete 12,035,420-byte Bengaluru pilot, SHA-256 `301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1`. It reuses the actual-preview Planetiler profile and native Nominatim lifecycle recipe; it does not weaken the durable worker's synthetic-only source gates or publish a release. All engines use exact pinned images, one CPU/two GiB, network-disabled owned containers, 600-second per-engine limits and monitored logical/free-space gates. Those disk guards are not physical storage reservations.

The first attempt completed tile/routing builds but used the wrong configuration owner for the search image pin. Its failure and exact outputs remain retained. `--reuse-builds REPORT` checks completed native states, complete source/artifact hashes and existing output seals, then reuses only those passing stages into a fresh report. It never changes the failed enclosing report. The search stage imports actual source, checks three independently derived source IDs/coordinates and forward queries, and emits a native dump. Memory observed at index readiness is separately bounded by the enforced two-GiB runtime cap; it is not a post-dump lifetime peak claim.

`python3 scripts/implementation/verify_real_region.py --report REPORT` independently decodes every actual tile and its source POI checkpoints, then restores the retained search dump into a fresh isolated PostgreSQL cluster and repeats those source canaries. This verifies one actual development region, not complete Bengaluru, coastline/full cartography, source admission, profile/legal/India, national capacity, public serving or production acceptance. Original city previews and national uploads remain untouched.
