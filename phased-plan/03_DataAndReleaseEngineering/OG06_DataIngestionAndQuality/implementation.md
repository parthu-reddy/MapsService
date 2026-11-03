# OG06 current implementation

P04-W01–W05 are locally verified; P04-W06 and whole-unit acceptance remain open.
No whole-unit lessons file is due. No additional human input is required for
the next synthetic implementation work. Source follow-up remains parked, and
actual-source/rights/coverage/DEM admission is unchanged.

The owning plan, checklist, validation, P04 milestone context, shared ingestion,
architecture and fixture contracts, automation rule, tracker and checkpoint were
read before implementation. The actual OG01 boundary/oracle lessons were read.
P01-W01 and P03-W04 have current accepted proof; OG02 and OG04 remain unfinished
and have no whole-unit lessons. No optional supplemental work was activated.

## Implemented and verified

`cmd/maps-ingest` and `internal/ingestion` implement a Go operator/worker command.
It verifies the P01 manifest and bounded acquired-object snapshot hash before
decompression/parsing, accepts explicit GeoJSON/gzip and EPSG:4326/3857, and
rejects unknown CRS, per-record CRS, duplicates, malformed/oversized input,
external-reference documents and disabled archives. Coordinate validation never
swaps or clamps values. A confined filesystem root rejects escaping paths/links.

Forward migration 0002 adds isolated `ingest.objects`/`ingest.features` tables.
Operator bootstrap creates a separate NOLOGIN `maps_ingest` capability. Its
dedicated fixture login can only select/insert staging data; six real permission
denials cover serving reads/writes, admission update, delete, migration role and
DDL. It has no activation operation or serving-table privileges. Every candidate
is marked not admitted. Original geometry/properties, full precision canonical
4326 geometry and separate 3857 display derivatives are retained transactionally.
The source originals remain separately immutable; invalid native geometry rolls
back the whole candidate object. A polar coordinate retains canonical geometry
and a null Web Mercator derivative. Retry/checkpoint/cleanup remain P04-W05.

The [operator/limits guide](../../../docs/development/INGESTION.md) freezes the
tiny inclusive limits, errors, command and deployment boundaries. This is no
public ingestion API or browser journey. HTTP-style numeric issues are safe
command results, not claimed HTTP observations.

## Actual commands and evidence

```sh
python3 scripts/implementation/probe_ingestion.py
python3 scripts/implementation/probe_database.py
python3 scripts/implementation/probe_lifecycle.py
python3 scripts/implementation/probe_repository_hygiene.py
```

- Current ingestion: [20261019T171426.228642Z](../../../evidence/P04/ingestion-runs/20261019T171426.228642Z/report.json). Nine native cases, 33 actual command invocations and six direct database-role denials. Ordinary race tests separately verify byte/manifest/depth/feature/vertex boundaries, gzip integrity, escaping links, cancellation and safe command diagnostics. Raw JSON logs, exact payload/build/input/artifact hashes and database/worker image pins are retained. The P01 compatibility case consumes an actual `source_intake.ingest` manifest and object.
- Compressed and uncompressed acquired budgets plus gzip expansion are each checked at L−1/L/L+1. The worker uses a read-only root, internal database network, 32 MiB tmpfs, 256 MiB cgroup, one CPU and 64 PIDs. Actual whole-worker cgroup peak: **58,097,664 bytes**, below **268,435,456 bytes**; OOM false and exit zero. This includes the test parent and sequential CLI children, not a per-request production capacity result.
- Native CRS oracles freeze one degree at `(111319.49079327357, 111325.1428663851)` Web Mercator metres using radius 6,378,137. Both point and polygon representations agree with canonical geographic coordinates to 1e−9 degrees and point display coordinates to 1e−6 metres. Canonical vertices are not simplified.
- Current database regression: [20261019T171350.715995Z](../../../evidence/P03/database-runs/20261019T171350.715995Z/report.json), six cases. The existing tests now expect two real forward migrations; injected failure/future-history tests use version three. Old migrations and fixture contents are unchanged. Repeated and overlapping migration commands, transactional rollback and service capabilities pass.
- Current lifecycle: [20261019T171434.906673Z](../../../evidence/P03/lifecycle-commands/20261019T171434.906673Z/report.json), eight cases. It includes ordinary restart/state preservation, cancellation and current CI. Current CI: [20261019T171627.471722Z](../../../evidence/P03/ci-runs/20261019T171627.471722Z/report.json), seven Python methods, 24 ordinary top-level Go race methods and 51 HTTP schema observations; integration sources, vet, locked modules, client generation/build and contracts pass.
- Current hygiene/build: [20261019T171500.579750Z](../../../evidence/P03/repository-hygiene/20261019T171500.579750Z/report.json), five cases, including actual image/context/archive checks and independent sentinel preservation.
- [Canonical work proof](../../../evidence/P04/P04-W01/manifest.json) and P04-T001–T007 scenario manifests are recorded by `scripts/implementation/record_ingestion.py`. The recorder validates raw/current hashes, versions prior proof and refreshes foundation records affected by bootstrap/migration changes. Unchanged browser/HTTP/TLS/telemetry/resource implementations reuse their existing scoped evidence explicitly. No fresh browser run is claimed.
- [Final sequential checks](../../../evidence/P04/final-checks/20261019T172041.400467Z/report.json) pass: execution proof/dependencies, `make contracts-check`, repository guard and original-source hashes. The earlier premature integrity result remains preserved separately.

The synthetic database has checksum-recorded serving rows used as A while
candidate objects are staged as B. It has no admitted active product release.
Every candidate leaves the serving projection unchanged. This demonstrates the
staging isolation boundary, not ready identity/data integration or publication.

## Retained attempts and limits

The first direct unit run failed because its tampering fixture tried to modify
its own read-only CAS file. The fixture now grants itself write access before
deliberately corrupting its temporary object. The exact captured output is
[retained](../../../evidence/P04/development-attempts/20261019T171121.313680Z/first-unit-failure.json)
as an honest transcription; a complete initial source hash snapshot was not
captured. No application rejection path was reached in that first failure.

The [earlier nine-case pass](../../../evidence/P04/ingestion-runs/20261019T171323.540634Z/report.json)
is preserved separately. A compressed-acquisition boundary and actual memory
measurement gap justified the later affected rerun; the current nine-case run
is the accepted proof. There were no automatic retries.

An integrity check was accidentally started before the multi-manifest refresh
finished and reported old input hashes. Its [failed result/context](../../../evidence/P04/development-attempts/20261019T171854.835749Z/context.json)
are retained. The acceptance recorder also corrected the OG06 in-progress status
spelling before the final sequential integrity check. No product test was made
green by changing a failed expected result.

The staging tests also pass the shared T005/T006/T007 boundary. Domain postal
normalisation, full source quality/repair and their W02/W03 acceptance stay open.
Actual India source use, official provenance/rights, complete geographic coverage,
OSM builds, national capacity, physical devices and production acceptance are
unclaimed. Go integration runs arm64; PostGIS runs amd64 emulated. Originals,
uploads, previous evidence, existing previews and unrelated containers/volumes
are preserved. No credentials were put in documentation or evidence.

## P04-W02 postal domain import and coverage accepted

The owning plan/checklist/validation, exact W01 dependency and shared contracts
were read before continuation. OG01 lessons were reused; unfinished OG02/OG04
have no whole-unit lessons. No new human resource or source follow-up is needed.

`cmd/maps-postal-import` and `internal/ingestion/postal.go` now build inactive
postal candidates through a bounded Go command. Forward migration 0003 adds
release-scoped source manifests, codes, offices, boundary features/parts, coverage
regions and findings. The restricted role can select/insert only. Full P01
manifest JSON/hashes, immutable object references, original office records,
geometry/properties and canonical parts remain distinguishable. The directory
uses an explicit versioned JSON adapter; actual uploaded CSV mapping is not
inferred or executed. See the [operator contract](../../../docs/development/POSTAL-IMPORT.md).

Offices/PINs/features/parts are separate. Retired and special statuses, missing
directory/geometry/location and conflicting status are explicit. Conflicting
source IDs reject at a deterministic ordinal without last-write-wins; distinct
same-code features remain separate. Native invalid geometry rolls back every
batch table without repair. Full precision, valid holes and disconnected islands
survive import. Canonical coverage uses the union of `product_supported` regions,
checks the entire geometry and never clips. Outer/island/hole-ring boundaries
are covered; hole interiors are excluded. Political display, completeness and
network reachability are separate. There is no public domain API or active source.

### Current commands and proof

```sh
make postal-import-test
python3 scripts/implementation/probe_database.py
python3 scripts/implementation/probe_ingestion.py
python3 scripts/implementation/probe_lifecycle.py
python3 scripts/implementation/probe_repository_hygiene.py
```

- [Ten-case postal run](../../../evidence/P04/postal-import-runs/20261019T173407.111291Z/report.json): 20 actual Go command invocations, direct native coverage queries, six permission denials and exact fixture/input/build/image/artifact hashes. The literal ledger is four offices, four codes, two boundary features, three polygon parts and two distinct-purpose coverage regions; five missing-data findings are explicit. P01-generated manifests for all three roles round-trip exactly. Independent name-byte and directory-count L−1/L/L+1 cases, null-coordinate rejection and safe CLI diagnostics pass in ordinary tests.
- Shared native scenarios T005/T006 and new T008/T009/T012/T015/T016 are locally verified at the synthetic import boundary. Tests cover outer/hole/island points, a polygon with centroid inside but edge outside, a hole-contained polygon, multipart shapes, and a shape requiring the union of two regions. The full worker memory peak is **37,150,720 bytes** under **268,435,456 bytes**; capped read-only worker configuration and actual exit/OOM state are retained. This is fixture resource evidence, not production capacity.
- [Six-case database regression](../../../evidence/P03/database-runs/20261019T173543.820751Z/report.json) passes three forward migrations, concurrent/repeated commands, actual roles, transactional failure and unknown-version refusal. Versions 0001/0002 and fixture content are unchanged; failed/future injection is version four.
- [Nine-case W01 regression](../../../evidence/P04/ingestion-runs/20261019T173610.478449Z/report.json) verifies the extracted shared acquired-object helper, byte/CRS boundaries and serving isolation. Its whole worker peak is 65,900,544 bytes under the same cap.
- [Eight-case lifecycle](../../../evidence/P03/lifecycle-commands/20261019T173639.049971Z/report.json), [CI](../../../evidence/P03/ci-runs/20261019T173802.063603Z/report.json) and [five-case hygiene/build](../../../evidence/P03/repository-hygiene/20261019T173848.399630Z/report.json) pass. CI has seven Python methods, 26 ordinary top-level Go race methods, 51 actual HTTP schema observations, locked module/build/type generation and contract checks. Browser/UI, HTTP/readiness/TLS/telemetry/resource implementations are unchanged; their prior scoped evidence is reused explicitly. No fresh browser run is claimed.
- [Canonical W02 proof](../../../evidence/P04/P04-W02/manifest.json) and [acceptance receipt](../../../evidence/P04/acceptance-records/20261019T173921.211741Z/receipt.json) version W01, five new scenarios and 24 affected foundation manifests. `scripts/implementation/record_postal_import.py` validates actual artifacts/current hashes and records explicit unchanged-application reuse.

### Preserved failure and selective evidence

The first migration regression [failed](../../../evidence/P03/database-runs/20261019T173454.740654Z/report.json) because two assertions still expected two migrations after adding the third. Both remaining ledger/applied-count assertions were corrected to three; the independent six-case rerun passed. No failed product expectation was relaxed. This separate database native test file is not compiled into the postal suite. Its changed hash is reconciled explicitly in the acceptance audit; all postal application, own-test, fixture, migration SQL and runner bytes from the accepted ten-case run remain unchanged.

The [initial eight-case pass](../../../evidence/P04/postal-import-runs/20261019T173213.977734Z/report.json) and [nine-case follow-up](../../../evidence/P04/postal-import-runs/20261019T173318.084348Z/report.json) remain historical. Independent directory boundary/P01-provenance coverage then measured-memory/multi-region-union gaps justified their successors. These are distinct runs with no automatic retries. Prior W01 failures and proof versions are preserved.

No actual India source was imported, reviewed for admission or activated. W03
invalid-source quarantine/repair/metrics/stratified review, W04 OSM inputs, W05
checkpointed jobs and W06 production admission remain open. Shared T012/T015
proof covers valid import and canonical coverage; W03 participation is still
open. The Go worker is native Linux arm64 and PostGIS is amd64 emulated. No
national build, paid provisioning, production claim or whole-unit lessons file
was created. Original specifications, uploads, previews, failed evidence and
unrelated containers/volumes remain preserved.

## Previous continuation handoff

The W02 handoff selected W03 quality/review work. That work is recorded below;
source follow-up stays parked and OG04 T008/T010 remain open.

Final sequential document/proof checks are retained at [20261019T174114.972674Z](../../../evidence/P04/final-checks/20261019T174114.972674Z/report.json). They check evidence/dependencies, contracts, repository policy, unchanged original-source hashes and empty staging; they do not repeat product suites.

## P04-W03 quality, quarantine and explicit review accepted

The owning plan/checklist/validation, exact W02 prerequisite proof, shared
geometry/source/fixture contracts and automation rule were read before work.
OG01's actual boundary/oracle lessons were read. Unfinished prerequisite owners
have no whole-unit lessons; no human resource or source follow-up is needed.

`cmd/maps-quality` and `internal/quality` implement a bounded Go operator
workflow. The acquired original is hash/CRS/coordinate validated with W01's
existing validator. PostGIS runs in a read-only transaction under `maps_ingest`;
QA never writes staging or serving rows. Reports preserve lexical source
geometry/properties strings, original/manifest hashes, canonical EWKB and
validity/structure/metric findings. Bow-tie sources are quarantined unchanged.
A separately labelled `ST_MakeValid(method=linework)` preview exposes split
parts and topology/structure changes. Collapsed and GeometryCollection output
cannot be approved as polygon repairs or silently stripped of nonpolygon parts.
Invalid originals have unavailable metrics and area deltas, rather than an
invented comparison to an invalid area.

Review creates a separate immutable approve/decline receipt bound to the
inspected report SHA and derivative hashes. Stale reviews and existing artifact
collisions reject; approval still has `production_admitted=false`. These are
local operator audit labels and files, not a P05 authenticated review API or a
P04-W06 admitted derivative release. A complete synced file is linked into place
without overwriting an existing report/decision. File-root confinement and
symlink/no-clobber cases pass in ordinary tests.

Canonical metrics and pair diagnostics use unsimplified geometry. Display-only
simplification/grid reduction carries its algorithm, degree grid and canonical
input hash, including empty derivatives. Full precision retains a known
**0.0011057461300792 m** common edge whose tiny display component disappears.
Duplicate-area, interior-overlap and separate proximity findings remain distinct.
WGS84 spheroidal area/perimeter at 10°/30° latitude match separately invoked
GeographicLib 2.1 polygon accumulation within **0.002 m² / 0.000002 m**. The
existing oracle dependency is checksum pinned. Invalid/empty/broad-extent metric
unavailability is explicit; no degree/Web Mercator metric substitute is used.

All seven review strata have explicit counts/missing entries. A prior report is
checksum bound; record additions/removals, changed state/PIN/stratum/canonical
hash, lost strata and >10% PIN-count changes produce review findings. Exactly
10% remains below the count trigger, while specific changes remain visible.
Missing metadata is not inferred. All reports require explicit review. Synthetic
baseline approval/changed-release decline demonstrates the workflow, not an
actual admitted baseline or visual review across India.

### Commands and current evidence

```sh
.tools/topology-oracle/bin/python tests/fixtures/quality/generate_oracles.py
make quality-test
python3 scripts/dev/ci.py
python3 scripts/implementation/record_quality.py \
  --quality evidence/P04/quality-runs/20261019T175008.853133Z/report.json \
  --ci evidence/P03/ci-runs/20261019T175017.638458Z/report.json
```

- [Final eleven-case native run](../../../evidence/P04/quality-runs/20261019T175008.853133Z/report.json): **29 actual command invocations**, **13 retained reports**, **six retained decisions** and four direct role denials. Source/input/build/image/report/decision hashes, original-source hashes, raw output, engine version and bounded worker state are retained. QA leaves checksum-recorded synthetic serving A unchanged and creates zero staging objects/batches. The worker peak is **38,662,144 bytes** under **268,435,456 bytes**, with read-only root, internal-only data network, 32 MiB scratch, 1 CPU and 64 PIDs. Go is native Linux arm64; PostGIS is amd64 emulated. This is fixture resource evidence.
- Native tests verify W03 T007/T010–T014/T027 at the synthetic QA boundary, including 31/32/33 feature limits, NaN/Infinity/overflow/range rejection, valid holes/islands, lexical precision, unknown metadata, split/collapse/collection previews and hash-bound approval/decline/stale/collision cases. Existing W02 full-shape/union coverage evidence is reused because the read-only QA path leaves canonical shapes unchanged; no new coverage or publishing path was added.
- [Current CI](../../../evidence/P03/ci-runs/20261019T175017.638458Z/report.json) passes seven Python methods, **30 ordinary top-level Go race methods**, integration compilation, vet, locked modules, **51 actual HTTP schema observations**, typed-client generation/build and contracts. Existing application/database/roles/lifecycle/HTTP/TLS/telemetry/resource/browser bytes are unchanged; their earlier scoped proof is reused explicitly. There is no new rendered journey, fresh browser pass or hosted CI run.
- [Canonical W03 proof](../../../evidence/P04/P04-W03/manifest.json) and [acceptance receipt](../../../evidence/P04/quality-acceptance/20261019T175151.831976Z/receipt.json) version affected prior proofs and extend shared scenarios cumulatively. Thirty-eight prior manifests changed only because Makefile appends `quality-test`; the recorder proves the previous Makefile hash by removing exactly that suffix. Original old manifests/artifacts are preserved and their scoped evidence is explicitly reused. No migration/bootstrap/shared ingestion application changed.
- [Operator command/limits](../../../docs/development/QUALITY.md) documents review semantics, safe source/DSN paths, metric scope and the bounded engineering workflow.

### Retained failures and limits

The [first nine-case native run](../../../evidence/P04/quality-runs/20261019T174759.922291Z/report.json)
failed one proximity diagnostic. Exact geometry found a disjoint microscopic gap,
but geography distance tolerance returned zero. The corrected diagnostic uses
WGS84 length between planar closest endpoints, explicitly labelled separately
from a global geodesic minimum; exact topology and positive shared length never
use a proximity tolerance. The [corrected nine-case pass](../../../evidence/P04/quality-runs/20261019T174901.954108Z/report.json)
is retained separately. Additional budget/coordinate/metadata/lexical assertions
justified the final eleven-case run and current CI. No automatic retries ran.

[Preflight transcriptions](../../../evidence/P04/quality-development-attempts/20261019T174526.839164Z/first-build-environment.json)
record an initial default Go cache denial; the existing project-local Go cache
resolved it. A [separate preflight record](../../../evidence/P04/quality-development-attempts/20261019T174759.795155Z/setup-attempts.json)
records the wrong Python environment lookup and a make call before its target
was added. Those attempts executed no application tests. The existing pinned
`.tools/topology-oracle` environment generated the independent metric fixtures.

No actual India source was imported, visually reviewed, admitted or published.
Source follow-up remains parked. Rights/coverage/DEM and actual-source quality
acceptance remain open. No national build, paid provisioning, production claim
or whole-unit lessons file was created. Original specifications, uploads,
previews, failures and unrelated resources remain preserved.

## Current next safe action

Continue **P04-W04** under OG06 by its accepted W01/P02-W04 dependencies:
bounded reference-complete synthetic OSM graph/basemap/search inputs and stable
type-qualified public feature/POI subsets. W05 remains independently eligible.
W06 waits on W04/W05/P01-W05 and actual admission gates. OG04 T008 ready
identity/data recovery and T010 authentication redirects remain open.

Final sequential proof, plan, contract, repository/source and staging checks: [20261019T175424.941485Z](../../../evidence/P04/quality-final-checks/20261019T175424.941485Z/report.json). These are integrity checks, not another product-suite run.

Final sequential proof, plan, contract, repository/source and staging checks: [20261019T175534.311894Z](../../../evidence/P04/quality-final-checks/20261019T175534.311894Z/report.json). These are integrity checks, not another product-suite run.


## P04-W04 OSM build inputs and owned public subset accepted

P04-W04 is locally verified on tiny self-authored sources. The owner plan,
checklist, detailed T017–T019 procedures, tracker, actual OG01 lessons and the
accepted W01/P02-W04 prerequisite proofs were read. OG02/OG03/OG04 are unfinished
and have no whole-unit lessons to consume. Actual source follow-up stays parked.
No new human action or OG06 lessons file is due.

The Go `maps-osm-prepare` command reuses acquired-object hashing before parsing.
Its bounded plain OSM 0.6 XML adapter rejects incomplete way/node/relation inputs,
including nested relation members, and preserves all node identities, ordered
references, access/bridge/layer/oneway and turn relations without snapping. A
versioned exact config pins category priority and area rules. Exported graph and
basemap inputs are byte-identical XML; search/detail features retain string
`osm:node:ID`, `osm:way:ID` and `osm:relation:ID` identifiers, names/addresses,
nullable unknown names/categories, source/release mapping and exact provenance.
Relations retain their original members with explicit unavailable geometry.

Forward migration 0004 adds only inactive `ingest.osm_batches` and
`ingest.osm_features`, with geometry/category/name indexes and ingestion-only
SELECT/INSERT grants. The transaction rolls back invalid polygon derivatives;
no serving table, active pointer or original is replaced. Bundles contain exact
source/config/source-manifest snapshots, GeoJSON and a hash manifest, all with
`production_admitted=false`. Failed staging may leave an inactive export;
W05 owns job/retry/checkpoint/cleanup behavior. PBF/large-source adapters and
complex relation geometry remain explicit limitations, without actual-source
or engine compatibility/admission claims.

Reusable native command: `make osm-input-test` (the retained invocation was
`python3 scripts/implementation/probe_osm_inputs.py`). Operator contract and
limits: [OSM-INPUTS.md](../../../docs/development/OSM-INPUTS.md).
[Canonical proof](../../../evidence/P04/P04-W04/manifest.json),
[current native run](../../../evidence/P04/osm-input-runs/20261019T180526.555234Z/report.json)
and [acceptance receipt](../../../evidence/P04/osm-acceptance/20261019T181120.229186Z/receipt.json)
retain commands, exact source/config/code/image/binary/artifact hashes and scope.

Eight native cases pass with 14 real command invocations and six ingestion
permission denials. The fixture has 13 elements, 15 references and eight tagged
public features. Tests cover missing way nodes and relation way/via/nested
members; original topology for roads under 2 m apart; a node/way/relation sharing
numeric ID 1; ID 9007199254740993; multilingual names/addresses, explicit unknowns
and changed-release isolation; deterministic hashes; actual index plans and
independent category results; malformed/duplicate/NaN/over-budget/hash inputs;
invalid-geometry atomic rollback; and serving-role read denials. Ordinary Go
checks also cover 999/1000/1001 elements, 9999/10000/10001 references, cancellation,
unsafe config and no-clobber/traversal rejection. Index scans on tiny fixtures
prove eligibility with sequential scans disabled, not rated performance.

Measured worker/test-parent-and-CLI peak is 36,339,712 bytes under a
268,435,456-byte cap. Candidate table/index storage is 106,496 bytes. Retained
exports total 29,358 bytes: three successful candidate bundles plus the rejected
invalid-area candidate's inactive export. These are local measurements, not
national capacity. No national build or paid provisioning ran.

The first native run failed before startup because the writable bundle mount
point did not exist under the read-only fixture mount; its logs remain at
[first failure](../../../evidence/P04/osm-input-runs/20261019T180345.179279Z/report.json).
The corrected pass is retained separately from the current run, which adds exact
source-manifest exports, serving-role read-denial checks and storage measurement.
There were no automatic retries or replacement of failed evidence.

All affected regressions pass: six native database cases, nine acquired-object,
ten postal, eleven QA, eight lifecycle and five hygiene/build cases. Current CI
passes seven Python methods, 33 ordinary Go race methods, integration compilation,
51 real HTTP schema observations, vet, locked modules and client build/contracts.
The [regression collector replay](../../../evidence/P04/osm-regressions/20261019T181109.324866Z/report.json)
references all seven original passing suites. The first collector reported an
ambiguity because lifecycle creates multiple report directories. Explicit
report-path selection was corrected and replayed against the retained actual
outputs, preserving original command timestamps; no passing product suite was
rerun. The collector failure and intermediate replay remain preserved. The
reusable command is `python3 scripts/implementation/run_osm_regressions.py`;
`--reconcile` is restricted to the retained collector-only failure.

Forty-four prior canonical manifests were versioned with the additive-migration,
corrected migration-count test and appended Makefile target context. Existing
service/client behavior, W01/W02/W03 implementation and migrations 0001–0003 are
byte-unchanged. Prior scoped browser, TLS/readiness, telemetry/resource and P02
engine evidence is reused explicitly; no fresh UI journey/engine build or hosted
CI is claimed. Original source documents, uploads, previews, independent sentinel
state and unrelated resources remain preserved. No actual India import, source
rights/admission, coverage or production readiness is inferred. W05 is next;
W06 still depends on W05 and P01-W05. OG04 T008/T010 remain open.

Final sequential proof, plan, contract, repository/source and staging checks: [20261019T181240.309009Z](../../../evidence/P04/osm-final-checks/20261019T181240.309009Z/report.json). These are integrity checks, not another product-suite run.

## P04-W05 checkpointed inactive jobs accepted

`cmd/maps-jobs` / `internal/jobs` now wrap the existing acquired-GeoJSON staging
adapter. The initialized, operator-private workspace is separate from read-only
originals and all serving/prior release paths. Identity pins source/manifest,
release and adapter/config hashes. Acquisition, parsed output and atomic DB
staging have durable numbered events; each resume rechecks original bytes and
reuses hash-checked accepted parser output. File locks protect local jobs/worker
slots; database session locks protect equivalent jobs in other workspaces.
A committed database effect is reconciled feature by feature if its checkpoint
or response was lost. No new database migration or privilege was introduced.

Limits are two workers/32 candidate histories per workspace, eight attempts/64
events per job, 8 MiB default/16 MiB maximum logical scratch, 20 seconds overall
and five seconds parsing by default. SIGTERM, SQL deadline and separate parser
deadline have explicit states/errors. A reserved 64 KiB diagnostic allocation
supports recording real scratch exhaustion. Cleanup requires failed/cancelled
status, exact ownership and an exclusive lock; it removes only three known
scratch files. It retains every history/identity record and rejects foreign
owners, symlinks, extra entries and succeeded/paused jobs. It never recursively
removes paths or deletes SQL/original/serving objects. Cleaned jobs cannot resume.

Reusable command: `make ingestion-jobs-test`. [Operator contract and exact
limits](../../../docs/development/INGESTION-JOBS.md), [canonical proof](../../../evidence/P04/P04-W05/manifest.json)
and [current native run](../../../evidence/P04/job-runs/20261019T182449.305672Z/report.json)
retain command arguments, source/config/binary/image/input/artifact hashes,
raw outputs and twelve candidate histories. The suite logs 40 CLI results plus
four controlled worker process invocations. These are native integration probes,
not rendered browser journeys or product activation evidence.

**Ten native cases pass:**

- Concurrent same-workspace and cross-workspace jobs deduplicate/lock explicitly;
  repeated completed requests do not append history or duplicate the two features.
  Independent filesystem accounting checks normal full-run logical byte counters.
- An actual SIGKILL after the parsed checkpoint retains an interruption event;
  parser file hash/mtime is unchanged after resume, and the output digest agrees
  with a clean deterministic build. A separately committed real DB effect also
  reconciles from the preceding parsed checkpoint without duplicates.
- Changed config/corrupt parser artifacts reject; succeeded cleanup rejects.
- Actual 2 MiB tmpfs ENOSPC during parsed-output writing records `SCRATCH_FULL`,
  preserves the acquisition checkpoint and zero DB features, then retries to
  900 features after reclaiming only the harness-owned filler. A separate live
  HTTP fixture continues reading the unchanged synthetic serving A rows.
  The tmpfs event history was copied into retained evidence before teardown.
- SIGTERM and SQL deadline stop the worker and leave no orphaned expensive SQL;
  retry proves reusable locks/slots. A separate 10 ms parser budget demonstrably
  reaches `hash_verified, decoded`, times out and leaves zero staged rows.
- Failed inactive cleanup preserves history and original/prior/active/unrelated
  checksummed sentinels; foreign ownership and symlink entries reject. Worker
  and eight-attempt quotas reject excess work. Unit tests independently exercise
  scratch L−1/L/L+1, candidate 31/32/33 and history 63/64/65 boundaries.
- Source originals stay hash-identical and three real role-denial probes pass.

Native worker/test parent and CLI children peak at **43,479,040 bytes** under
**268,435,456 bytes**, one CPU and 64 PIDs. PostGIS is pinned amd64-emulated;
Go is native Linux arm64. Logical scratch counters include acknowledged writes
and observed partial failure, with atomic-write overlap. They exclude filesystem
allocation overhead and writes lost before a process-killed checkpoint. No
national capacity or host power-loss/storage-controller guarantee is inferred.

Three first failures are retained separately: the barrier observer cached
PostgreSQL activity inside its lock-holding transaction; cancellation initially
returned a generic error; and an overall-deadline fixture reached DB connection
after parsing, so it did not establish parser timeout. The observer now uses a
separate connection, cancellation returns explicit codes, and the parser has an
independent deadline plus stage observations. The first passing run is preserved
as superseded. Final initialization recovery, parent-directory fsync and complete
DB-object identity hardening passed a fresh ten-case run. The initial project
cache environment failure is also retained under `jobs-development-attempts`.
No automatic retries or combined-suite pass is claimed.

[Current full local CI](../../../evidence/P03/ci-runs/20261019T182552.675867Z/report.json)
passes seven Python methods, **39 ordinary Go race methods**, integration
compilation, 51 actual HTTP schema observations, vet, locked modules and browser
client build/contracts. The only changed previously pinned input is the appended
Makefile target; forty-eight previous manifests were versioned after verifying
that exact suffix. Every prior implementation input is byte-unchanged. Prior
scoped native/browser/engine evidence is reused explicitly, without rerunning
unchanged suites or claiming a fresh browser/hosted CI run.

Other postal/OSM/engine-build job adapters, actual-source review/admission and
compatible release pointers remain separate integrations. P04-W06 still waits
on P01-W05/source admission and rights gates. Source follow-up remains parked;
no new human action, actual India import, national build, paid provisioning,
production release or whole-unit lessons are due. The next independent work is
P05-W01 under OG05, after reading its owning plan/checklist/validation and
available prerequisite lessons. OG04 T008/T010 remain open until their owning
identity/data integrations. Original source Markdown, uploads, previews,
unrelated resources, failed evidence and serving data remain preserved.

The first final integrity run preserved a planning-only failure: the generated
coverage index still contained 33 Go methods and old tracker/state checksums.
Evidence/dependency integrity, contracts, repository/staging and doctor passed.
The final checker now refreshes only the derived coverage index before plan
validation, preserving its previous versions. It does not regenerate any unit
plan/checklist/validation or lessons. [Retained first final-check failure](../../../evidence/P04/jobs-final-checks/20261019T182903.403224Z/report.json).
The latest final-check report is referenced by `execution/CHECKPOINT.json` under
`ingestion_jobs_final_integrity_evidence`.


## Actual PBF preparation adapter — 25 October 2026

User-directed next India-loading step: implement actual PBF format ingestion,
retaining bounded inactive development scope. Applicable CP-001/002/005/006/007/009/018/023/029
were read with their linked owning source and the completed OG01 lessons.
P04-W04 depends on locally verified P04-W01/P02-W04; OG02/OG03/OG04 whole-unit
lessons do not exist because those units remain incomplete. Source/rights
follow-up stays parked; no national import or production admission is authorized.

Coverage/runtime preflight: inspected `osm_test.go`, `osm_native_integration_test.go`,
`probe_osm_inputs.py`, the basemap converter and retained actual-source conversion.
Existing XML tests own hash/CRS/config/path/count/reference/topology and bundle
isolation; extend their shared runtime and native command fixture rather than
duplicate staging. New PBF format tests are distinct wire-format contracts:
raw/zlib framing, dense and ordinary nodes, string indices, delta overflow,
parallel-array lengths, unsupported required features, compression and expanded
limits. Exact synthetic semantic comparison reuses the existing XML oracle.
Actual-source verification uses an independently extracted reference-complete
subset of the retained Bengaluru PBF; retain its parent source/converter hashes.
It does not read/import the national upload or assert national coverage.

Chosen implementation preserves the existing 1 MiB acquired/2 MiB expanded,
1,000 element/10,000 reference limits and inactive PostGIS schema. Vendor only
exact upstream generated PBF messages under the existing protobuf runtime; no
new module/decoder goroutine lifecycle or unbounded decompressor is introduced.
PBF and decoded XML have separate hashes and original/derivative roles.

Planned checks: focused Go race, command diagnostic privacy, native OSM inventory
with PBF extension, vet/integration compilation and shared CI/contract/plan/doctor
gates. Existing browser/runtime sources are unchanged, so no browser rerun is
justified. Initial runtime estimate: 1–3 minutes for focused/native work plus
3–6 minutes shared verification, based on existing OSM/CI receipts; not measured
for the new parser yet. Preserve first attempts and separate retries.


Initial verification: the first compile used the wrong pinned message API; no
assertion executed. The first test run incorrectly assumed proto2 marshaling
rejects invalid UTF-8; retain that failed oracle and test the adapter directly.
The first native inventory then exposed `12.001000000000001` after multiplying
integer nanodegrees by `1e-9`. One exact integer-scale division preserves the
independent XML/PBF geometry/projection hash. Another native attempt exposed a
derived manifest's null original locator; the PBF path now verifies its derived
locator and immediate parent without relabelling stored source evidence. All
first attempts and intermediate passes remain distinct under `evidence/P04/`.

The final scoped native pass before adding shared stage diagnostics is
`evidence/P04/osm-input-runs/20261025T100425.907323Z/report.json`: nine inventories
and 20 command invocations pass, including exact actual-source derived identity,
20 ordered road coordinates, Unicode/oneway tags, original PBF preservation,
malformed/reference/hash refusal and atomic invalid-geometry rollback. Required
shared CI/lifecycle/eight cases/packaging/five cases remain to execute. Estimated
additional 3–6 minutes includes current ordinary Go race/vet/integration compile
and browser-build smoke; it adds no browser journey execution. Parser changes
are isolated to the ingestion package/command; no migrations, application
services/browser, national source, admitted releases or original documents change.


### Current verified runtime and closeout

Current native proof: [20261025T103846.288192Z](../../../evidence/P04/osm-input-runs/20261025T103846.288192Z/report.json).
All nine inventories/20 native command invocations pass; focused race is 4.842 s
and native integration 0.735 s. Worker remains capped at 256 MiB/one CPU/64 PIDs;
actual measured cgroup peaks and exact command timestamps live in the native
stdout/report. The whole owned run takes about 14 seconds including database
readiness and label-checked cleanup. All independent first failures and
intermediate passes are retained separately.

Current [shared regression](../../../evidence/P13/pool-regressions/20261025T103910.119558Z/report.json)
passes all eight lifecycle cases and five packaging cases; its current CI passes
196 ordinary Go race methods, vet, integration compilation, module verification,
foundation contracts and ordinary web build. No browser journey executes.
The exact source closure includes the original pinned generated OSM messages,
its licence/module checksum and unchanged protobuf module lock.

The first no-write recording audit correctly refused two P11-W04 source paths
that older evidence had also listed as historical artifacts. Their previous
source bytes/hash are preserved under the exact before snapshot rather than
changing an old artifact hash. Reviewed source diffs and continuation receipts
retain historical fixture/browser/native scope; this does not rerun old commands.
The first refusal remains [retained](../../../evidence/P04/pbf-recording/20261025T104127.746653Z/report.json).
Canonical and final integrity status is linked by execution
`osm_pbf_preparation` / `osm_pbf_preparation_final_evidence`.

The bounded **PBF format adapter** is complete in its declared engineering scope.
This does **not** complete the earlier broad India-ingestion deliverable: the
1.71 GB national input exceeds the unchanged 1 MiB/1,000-element adapter/store
budgets. Next implement disk-backed/streaming large-PBF preparation and resumable
engine-build inputs with measured regional resource policy; then source admission
and the applicable operator gate before a national import/build. Coastline/full
basemap, national tiles/search/graph, publication, source/India/operator/device/
production/full original/whole-unit acceptance remain open. Source follow-up and
identity/private integration stay deferred. No human upload is required, no
original scenario changes and no completion-only unit lessons are created.


## Regional streaming PBF build inputs — 25 October 2026 (in progress)

P04-W04/W05 continuation follows the current checkpoint, exact W01/P02-W04
dependencies and completed OG01 lessons. Read shared CP-001/002/005/006/007/009/018/023/029/030
and owning source/evidence. Existing bounded XML/PBF methods own wire, projection,
SQL atomicity and provenance; existing jobs own acquired-GeoJSON DB checkpoints.
The new distinct contract is disk-backed reference-complete PBF build inputs with
bounded blocks, disk indices, durable process restart and immutable final output.
Reuse the block decoder and source-manifest schema; retain small adapter limits.
No serving/store/browser/migration change is planned. Native engines consume the
original PBF; no equivalent large owned-feature projection is claimed.

Mandatory coverage/runtime preflight: inspected osm_test.go, pbf_test.go,
osm_native_integration_test.go, command tests, probe_osm_inputs.py and job
checkpoint records. Separate streaming tests are required for disk indices,
forward/cyclic references, ordering, source/policy/checkpoint drift, partial writes,
exclusive worker ownership, quotas, cancellation and actual process restart.
Existing wire-format assertions remain in their current suite. Extend shared
block decoding without changing bounded behavior. Validate an independently
encoded regional synthetic workload exceeding 1 MiB/1,000 elements, plus retained
actual Bengaluru bytes. No national source is read.

Planned affected race/vet and old native OSM gates: about 1–2 minutes; measured
regional worker/RSS and interruption tests: 1–3 minutes; current CI/lifecycle/
packaging: 3–6 minutes. Browser inputs unchanged: exact scoped prior evidence
is retained. First failures and selective retries remain distinct. Snapshot
all historical input/proof bytes before editing; no original scenario promotion.

Initial compile retained an unused variable from decoder extraction; no assertions
ran. The corruption control then exposed two fixture errors: read-only upload and
an unchanged zero byte. Corrected the owned fixture without changing assertions.
The first native harness attempt retains that failing control; the separate
passing run is `evidence/P04/pbf-stream-runs/20261025T111100.419821Z/report.json`.
Seven native inventories pass in 17.654 s. The 3,326,383-byte regional input has
120,002 elements/80,004 references; fresh/resumed runs take 4.250/3.784 s with
32,739,328/32,366,592-byte cgroup peaks, capped at 256 MiB/one CPU. The 21-element
actual Bengaluru derivative retains its verified parent and 20 references.

The worker owns a new preparation seam, not the bounded PostGIS store. Native
graph/basemap/search import roles point to exact original PBF; owned feature
projection and engine compatibility explicitly remain unverified. Policy admits
only regional engineering budgets (sample 64 MiB acquired; hard cap 128 MiB).
No national import/build/admission ran. Snapshot-copy interruption before the
first checkpoint is safely refused on resume and requires a fresh candidate;
committed block and reference-verification interruptions resume. Verified scratch
tails may be truncated; failed outputs/logs and completed bundles remain retained.

The original XML/PBF nine-group/20-command native regression also passes at
`evidence/P04/osm-input-runs/20261025T111133.459180Z/report.json`. Documentation
updates change that suite's recorded input key, so its final run follows the
finished command documentation. Current shared CI/lifecycle/packaging remains
required; no browser or unrelated domain matrix is added.

Final review avoids touching completed index timestamps on reconciliation: only
a verified uncommitted tail is truncated. The existing retry test now asserts
this directly. Current regional proof is
`evidence/P04/pbf-stream-runs/20261025T111521.485034Z/report.json`: seven groups
pass in 17.107 s; affected race is 6.621 s, fresh/resumed are 3.943/3.836 s,
maximum observed worker peak is 33,910,784 bytes (about 32.34 MiB). The original
nine-group/20-command XML/PBF native proof at
`evidence/P04/osm-input-runs/20261025T111608.527187Z/report.json` passes with final
code/docs. Earlier passes remain superseded, separately retained.

Required shared regression selection is unchanged: ordinary Go race/vet/module/
integration compilation and foundation build via lifecycle, all eight lifecycle
cases, five packaging cases; expected 1–3 minutes from current receipts, with no
rendered browser journey. This covers shared package discovery, Linux packaging
and ordinary web build without rerunning unrelated native authorities or the
unchanged browser matrix. Canonical/final integrity follows those gates.

Current shared regression passes at
`evidence/P13/pool-regressions/20261025T111651.160097Z/report.json`: all eight
lifecycle cases and five packaging cases, with current ordinary Go race/vet,
module checks, integration compilation and web build. Source upload checksum
preservation (18 files) passes at
`evidence/P04/pbf-stream-source-preservation/20261025T111639.966915Z/report.json`.
This is a read-only checksum audit, not national parsing or source admission.

Regional build-input preparation is complete in the declared engineering scope.
Large owned-feature projection/staging and resumable native build jobs are next;
no large store/engine/cartographic/publication acceptance is inferred. No original
scenario is promoted; no whole-unit lessons are created. OG06's human checklist
records later national admission/operator outputs as missing separately from
already-received OG02 uploads. No immediate upload/action is requested.

Canonical continuation first runs a no-write wrong-baseline refusal control, then
verifies exact historical artifact closures and reviewed source deltas before
publication. Final plan/execution/contracts/doctor and all-supported-proof checks
follow; execution links the resulting immutable reports. Original commands and
failed attempts retain their executed source bytes and acceptance scope.

The first recording apply refused before writes because the initial inventory
included passed evidence on blocked P02-T007; its historical AUTOMATION.md hash
is intentionally outside current supported acceptance. Corrected the inventory
to the verifier's 150 supported rows, deriving source/proof bytes solely from the
original pre-work snapshots and checking every declared input hash. No current
source was substituted for old bytes and no blocked/device evidence changed.
The original inventory, refusal and corrected baseline remain distinct; CP-006
records the recurrence. Current baseline is
`evidence/P04/pbf-stream-baseline/20261025T112032.757287Z/baseline.json`.

## Regional disk-backed owned feature projection — 25 October 2026 (in progress)

Continue P04-W04/W05 after the verified regional build-input preparation. Read
OG06 plan/checklist/validation, exact W01/P02-W04 dependencies, OG01 completed
lessons and CP-001/002/005/006/007/009/018/023/029/030 with linked native source.
The new bounded slice is disk-backed public-feature projection, retaining the
existing node/way/relation identity, category/name/address and geometry policy.
Database staging and engine jobs remain subsequent work; regional/national source
admission, production and whole-unit acceptance remain open.

Mandatory coverage/runtime preflight: read existing osm.go, osm_test.go,
pbf_test.go, pbf_stream_test.go and owning XML/PBF/native worker fixture bodies.
Extract the existing config/feature mapper once and reuse it in both adapters;
existing small native assertions retain SQL/geometry/provenance coverage. Add a
separate projection suite for its distinct read-only prepared-input boundary,
disk-coordinate lookup, fsynced projection checkpoints, interrupted second-pass
resume, configuration/input/prefix corruption, exclusive ownership, no-clobber
completed retry and combined disk quota. Independent expected geometry/IDs plus
small-adapter parity guard semantic drift. Extend the existing regional native
harness for actual process-kill projection resume, independently encoded
120,002-element workload, actual Bengaluru coordinates and measured memory.
No browser or serving input changes; no new browser execution is required.

Expected focused race/vet/native preparation+projection: 1–3 minutes; unchanged
small native XML/PBF regression: under one minute; required ordinary Go CI,
eight lifecycle and five packaging gates: 1–3 minutes. Exact-current prerequisite
artifacts can be reused only with full hashes. Baseline snapshots preserve 2,456
source inputs and all 150 supported canonical manifests at
`evidence/P04/pbf-projection-baseline/20261025T113043.983386Z`. Retain first failures
and selective reruns separately. Original source documents and scenario statuses
remain unchanged; no whole-unit lessons are created.

Initial compile failures retained an omitted `strconv` import and unused test
import; no affected acceptance was claimed. The first semantic parity test
incorrectly compared different declared feature orders. Fixed its comparison by
stable ID and retained independent literal geometry, tags and order assertions;
CP-002 records the recurrence. Source review also moved checkpoint offset/node
validation ahead of scratch-tail truncation and refuses output paths within the
immutable input bundle. A late-input-change test refuses completion.

Current [native proof](../../../evidence/P04/pbf-stream-runs/20261025T113836.462602Z/report.json)
passes all seven original preparation and seven projection inventories in
35.448 s. The strengthened actual SIGKILL follows **8,000 committed features**;
resumed/fresh projection takes **3.459/4.575 s**. All **120,002** independent
expected identities/point/line/relation geometries, Unicode and grade tags pass.
The actual Bengaluru way retains all 20 original ordered coordinates. Prepared
artifacts remain byte-exact through read-only mounts. Maximum measured worker
peak is **88,735,744 bytes** (~84.62 MiB), below unchanged 256 MiB/one-CPU caps.
The earlier native pass is separately retained, superseded by stronger kill/input
boundary checks. New output explicitly remains unadmitted and not database staged.

This completes the regional **disk-backed owned-feature projection** slice.
Large PostGIS staging and resumable native engine jobs remain the next work.
No national import, source admission, whole India/cartography/publication,
physical-device/operator/production/full original/whole-unit acceptance is added.
The existing small native SQL regression and required current CI/eight lifecycle/
five packaging gates remain required before canonical recording. No browser
input changed; prior browser evidence retains its original scope.

Final review adds explicit input/resume/completion-integrity/publish stages and
checks cancellation immediately before writing completion. The existing late-input
boundary test asserts the integrity stage and canceled publication refusal; exact
small-adapter parity also compares feature counts. This source change requires
fresh owning/small/shared gates, rather than reusing an earlier source key.

The final native report is
`evidence/P04/pbf-stream-runs/20261025T114315.812848Z/report.json`: all 14 native
inventories pass in 45.574 s; maximum measured worker peak is 88,104,960 bytes
(~84.02 MiB). Earlier passes remain distinct with their executed sources and
measurements. Resumed/fresh projections retain exact artifacts. The implementation
scope and next database/engine/source gates above are unchanged.

The early ad hoc compile/test commands retained outputs but lacked pre-run input
manifests; that limitation is explicit in the development receipt, with no native
acceptance attached. The existing native runner supplies full exact command/input/
artifact hashes. All 40 inputs for each of three native passes are now retained
as inert snapshots, recovered only after matching their original recorded SHA-256;
the source-version receipt has no missing bytes. CP-006 records the source-capture
recurrence and prevention. Original baseline sources/proofs remain unchanged.

The first shared run before final diagnostic refinements passed; the later
current-code run at `evidence/P13/pool-regressions/20261025T114633.851968Z/report.json`
failed in unchanged `TestAreaAbuseBeforeNativeWorkOverHTTP/validate/vertices/length=false`:
the client exceeded its existing five-second header deadline. Projection tests
passed. The original CI output and lifecycle failure remain separate. `uptime`
observed 232.95/168.26/86.88 host load averages; concurrent host pressure is an
observation/possible contributor, not a proven cause. No timeout/assertion/source
change is warranted by this evidence. Apply the existing CP-009 bounded Go
concurrency rule: unchanged focused area HTTP race test, then the same required
current CI/eight lifecycle/five packaging selection with `GOMAXPROCS=2`. This is a
failure-triggered retry, not a broader matrix; allow roughly 2–5 minutes given
observed host pressure, retain all first outputs, and keep focused/full outcomes
separate. CP-009 is updated with the recurrence and actual current results.

The unchanged focused area HTTP race test passes in 18.661 s under
`GOMAXPROCS=2`. Its fresh full shared retry at
`evidence/P13/pool-regressions/20261025T115208.879956Z/report.json` reaches the
unchanged 120-second whole Go race-command timeout: 180 top-level methods,
including area HTTP and all ingestion methods, had passed; no assertion failure
was reported before interruption. This remains a failed full gate, not partial
acceptance. Vet/integration compile took 30.550/39.910 s. Safe process-name/CPU
inspection observes nine high-CPU Java processes and the Codex renderer; none is
stopped or modified and the timeout cause remains unproved. Host load remained
173.49/192.10/136.80. The next same-scope full retry uses bounded
`GOMAXPROCS=4` to balance the two-worker package-throughput limit against the
existing HTTP deadlines. No application, assertion, source, per-command deadline
or acceptance inventory changes. Keep both full failures and this final retry
separate. The independent native/small runs remain exact-current and are reused.

The two native harnesses do not expose a verified shared unit-prerequisite slot;
their separately retained affected race commands therefore remain executions,
not claimed reuse. Existing helper/fixture/mapper reuse and current native inputs
are retained without narrowing hashes or removing unique native assertions.

Final current shared regression passes at
`evidence/P13/pool-regressions/20261025T120135.357109Z/report.json` with
`GOMAXPROCS=4`: **204 top-level Go race methods**, vet, integration compilation,
module/foundation/HTTP contracts and ordinary web build; **eight lifecycle** and
**five packaging** cases pass. The race command takes **47.876 s** within its
unchanged 120-second limit. Lifecycle/packaging take **247.259/12.381 s** under
observed host pressure. The focused two-worker pass and both full first failures
remain separate; no cause is promoted from correlation. Current small native
proof `evidence/P04/osm-input-runs/20261025T114440.533573Z/report.json` passes all
nine inventories/20 commands. Original uploads are rehashed by the independently
timed source-preservation receipt at
`evidence/P04/pbf-projection-source-preservation/20261025T114726.760189Z/report.json`.
An earlier collection receipt copied its predecessor's elapsed field; an adjacent
correction explicitly supersedes that timing, with unchanged hash results.

All runtime checks for this bounded projection slice are complete. Canonical
recording must first refuse a wrong-baseline control without writes, then audit
current closure/diffs and preserve original proof/source bytes before publishing.
Execution `osm_owned_projection` / `osm_owned_projection_final_evidence` links
canonical and independent final status. Large inactive DB staging and resumable
native build jobs remain next; source/national and whole-unit gates stay open.

Idle cleanup: the authorized default `--docker` audit at
`evidence/maintenance/cleanup-runs/20261025T120607.267086Z/report.json` correctly
refuses filesystem cleanup because one retained canonical artifact lives inside
`.tools/go-cache`. Nothing was deleted. Preserve that cache and all evidence;
with about 18 GiB free, no filesystem removal is required. A second dry run uses
an explicit empty filesystem proposal to finish only the old labelled Docker
inventory. It does not relax reference, age, ownership or active-resource guards.

The restricted Docker-only audit passes at
`evidence/maintenance/cleanup-runs/20261025T120917.846246Z/report.json`; no directory
or Docker resource is deleted. The approved proposal and source-audit hash remain
under `evidence/P04/pbf-projection-cleanup/`. Protected cache/evidence, active
releases and all source uploads remain retained.

The first no-write recording control refused earlier than its intended bad-proof
check because the new checksum collector emitted an absolute script path as an
input-hash key. The preflight correctly changed no canonical files; the failed
control/receipt remain. Corrected only the collector to project-relative input
keys and produced a new independently timed preservation receipt at
`evidence/P04/pbf-projection-source-preservation/20261025T121231.556838Z/report.json`.
Old receipts retain their original bytes and source snapshots. A failed control
is retained as diagnosis; acceptance requires a passed no-write refusal control
whose recorder SHA-256 matches the exact current recorder. CP-006 records this
input-path recurrence. No runtime test is rerun for the collector-only correction.

The corrected exact-current wrong-baseline control passes at
`evidence/P04/pbf-projection-recording-control/20261025T121332.099503Z/control.json`:
it observes the intended canonical-drift refusal in 1.336 s and verifies all
150 canonical manifests plus state/checkpoint/tracker remain byte-exact. The
collector-shape failure remains separate. Canonical publication follows this
completed preflight; its immutable result is linked by execution state.

## Regional inactive PostGIS staging — 25 October 2026 (in progress)

Next bounded P04-W04/W05 slice after regional projection: a separate Go worker
streams the verified projection into release-scoped inactive PostGIS rows, with
atomic database checkpoints and explicit completion. Original small adapter and
source/admission/serving contracts remain. Engine jobs are subsequent work.
Read owning plan/checklist/validation, exact W01/P02-W04 prerequisites, OG01
completed lessons and common pitfalls CP-001/002/005/006/007/009/015/018/023/030.
OG02/OG03/OG04 have no completed unit lessons; their current scoped evidence and
source, rather than absent lessons, remain prerequisite context.

Coverage/runtime preflight: inspected existing StageOSM/native OSM tests, regional
projection tests and worker harness, acquired-GeoJSON jobs/checkpoint tests and
migration/native database tests. Extend the ingestion input boundary with a
read-only verified projection reader. Separate regional staging tests are needed
for atomic SQL chunk+checkpoint, cross-process ownership, incomplete rows, DB
quota, commit acknowledgement reconciliation and process/database restart. Reuse
the exact completed 120,002-feature and actual Bengaluru projection bundles from
`evidence/P04/pbf-stream-runs/20261025T114315.812848Z/report.json` after validating
all required input/artifact hashes; do not rerun their unchanged PBF builds.
Independent SQL geometry/identity/Unicode/grade oracles check staged meaning.
Add a forward migration with explicit ingest-only grants; retain original small
store limits. Update independent installed-migration expectations from 26 to 27.
Expected focused race/vet/native staging: 1–3 minutes; database/small-native/shared
CI/eight lifecycle/five packaging: 3–8 minutes, subject to observed host load.
No browser source or journey changes; historical browser scope stays unchanged.
Baseline snapshots preserve 2,463 inputs and 150 supported proof manifests at
`evidence/P04/osm-stage-baseline/20261025T130115.575318Z`. Retain first failures
and scoped retries separately. No whole-unit closeout or production claim.

The first focused race run is retained at
`evidence/P04/osm-stage-development/20261025T130527.846046Z/report.json` with its
pre-run source snapshots: the tiny projection reader expected two tagged features
rather than its actual one. Corrected the test oracle, retaining existing producer
assertions and independent native expectations; CP-002 records the recurrence.
The initial native pass at
`evidence/P04/osm-staging-runs/20261025T130802.133628Z/report.json` verifies five
SQL inventories and actual database restart in 102.661 s, including killed-process
resume and exact raw feature hashes for fresh/resumed 120,002-row candidates.
It is superseded by the final strengthened source key: explicit duplicate-policy
refusal, cancelable prefix hashing, combined input disk accounting, bounded
connection close, invalid-geometry atomic refusal, lock timeout, completion
cancellation, measured cgroup peak and exact post-restart payload/geometry hashes.
These additions cover distinct failure/recovery contracts missing from the first
native pass. Expected final native run remains approximately two minutes, then
the predeclared database/small-native/shared gates. No national or browser run.

Current verification:

- `make osm-staging-test`: final report
  `evidence/P04/osm-staging-runs/20261025T131105.929076Z/report.json`, seven
  native/restart inventories in **88.715 s**, client peak **121,151,488 bytes**
  (~115.54 MiB) under **256 MiB/one CPU**. Actual SIGKILL follows durable SQL
  checkpoints; fresh/resumed candidates each contain **120,002** exact feature
  payloads. Independent SQL point/way/Unicode/grade and actual Bengaluru geometry
  assertions pass. Exact payload and canonical geometry hashes, all completed
  rows and job checkpoints survive a real database process restart. Correlated
  safe diagnostics and ingest-only grant refusals pass. Quota/invalid-geometry/
  lock-timeout/canceled chunks roll back; completion cancellation stays incomplete.
- Current database / shared regression:
  `evidence/P13/pool-regressions/20261025T131241.260364Z/report.json`: all **six**
  native database inventories at **27** migrations, **207** top-level Go race
  methods, vet/integration compile/module/HTTP/foundation/web checks, **eight**
  lifecycle and **five** packaging cases pass. Go race takes **60.401 s** within
  the unchanged 120-second bound; concurrency remains `GOMAXPROCS=4`.
- `make osm-input-test`: current serialized retry
  `evidence/P04/osm-input-runs/20261025T131813.436867Z/report.json` passes all
  **nine** inventories / **20** command invocations with original small limits.
  The first attempt at `20261025T131242.469450Z` passed every native assertion
  but failed its pre-existing-container preservation gate. It overlapped other
  owned fixture teardown. Two pre-existing IDs disappeared; their exact ownership
  is unconfirmed (Docker's later bounded event history yielded no matching IDs).
  The initial event-format query also refused `.ID`; the corrected read used
  `.Actor.ID`. The retained observation stays explicit about that uncertainty.
  Sequential execution preserves the original gate; it does not prove a cleanup
  cause. Do not overlap lifecycle/database fixture teardown with suites whose
  preservation baseline includes every pre-existing Docker container.
- Source/upload preservation:
  `evidence/P04/osm-staging-source-preservation/20261025T131442.603982Z/report.json`
  independently rehashes all **18** retained upload/acquired-source files against
  their prior expected hashes. No source validation/admission is inferred.

No new failure boundary activates serving/publication. Storage is an explicit
logical engineering charge (actual row size plus 2,048 bytes per-row index/page
reserve), not a hard filesystem reservation or national capacity proof. The
worker's database disk-full classifier is covered at the safe diagnostic layer;
this slice does not claim a new actual PostGIS filesystem-exhaustion drill. Prior
preparation/projection tmpfs ENOSPC proof retains its original distinct scope.
No browser input changed and no new rendered journey was run. Engine job/build,
source/national/operator admission, coastline/full cartography, publication,
India/device/production/full original/whole-unit gates remain open. No immediate
human upload is required. Canonical recording and final integrity follow below.

The first no-write canonical preflight at
`evidence/P04/osm-staging-recording/20261025T132025.577952Z/report.json` refused
seven prior proofs whose declared common-index hash differed from the session
baseline: the separately completed city-preview CP-010 note had been added after
those proofs. No canonical files changed. Reconstruct the exact prior common
index from its immutable old snapshot and recorded diff, requiring SHA-256
`4742566696890a76c4ca0efbdc8fd4b7a4bce85e64812bf762c8c406d4b4c1a2`; the
retained reconstruction receipt and prior-to-session diff are under
`evidence/P04/osm-stage-development/historical-common/`. Preserve the city-preview
note and all current observations. The recorder accepts only that explicitly
reviewed alternate historical document hash and retains source snapshots per
proof. Its subsequent attempts capture executing recorder bytes before preflight.
The first attempt's recorder copy is labelled post-failure, not pre-run evidence.
No historical command or original scenario is promoted.

At the runtime idle boundary, the requested cleanup audit first refused sandbox
process visibility (`20261025T132045.900614Z`), then safely refused the protected
Go cache (`20261025T132122.557089Z`). Both receipts under
`evidence/maintenance/cleanup-runs/` retain zero deletions. An exact empty-filesystem
proposal restricts the subsequent audit to old MapsService Docker fixtures while
preserving caches, pinned tools, evidence, originals and active resources.

The no-write preflight at
`evidence/P04/osm-staging-recording/20261025T132423.991054Z/report.json` passes
**101** reviewed continuations. The wrong-original-hash `--apply` control refuses
before writes and preserves all **150** canonical manifests plus tracking files;
its receipt is retained under `evidence/P04/osm-stage-development/integrity-control/`.
The completed-retry inventory verifies already-committed checkpoint reconciliation;
a forced network loss exactly at the COMMIT acknowledgement boundary was not
executed and is not claimed. The final scope wording preserves that distinction.
Cleanup's exact Docker-only audit passes at
`evidence/maintenance/cleanup-runs/20261025T132338.388894Z/report.json`: no eligible
resources, no deletions. All historical failed audits and the empty filesystem
proposal remain retained. No application code changed after the passing runtime
and shared reports. The final recording and independent all-proof integrity audit
are authoritative through execution `osm_regional_staging` /
`osm_regional_staging_final_evidence`.

### Final validation repair (same regional staging slice)

The first final audit at
`evidence/P04/osm-staging-final-checks/20261025T133550.427183Z/report.json` retained
two separate failures: the pre-existing OG03 city-preview note violated the strict
unit-root document layout, and the execution validator exceeded its unchanged
240-second wrapper bound before reporting a result. Neither is a runtime pass.

Preserve the city note byte-for-byte at
`experiments/P02/bengaluru-city/verification-notes.md`, with its original completion
receipt unchanged. The exact source alias, SHA-256 and old owner-record snapshot
are retained by
`evidence/P04/osm-stage-development/plan-layout/20261025T134039.390330Z/relocation.json`;
OG03's existing implementation record indexes the new location. The unchanged
75-check plan validator passes. No layout assertion is relaxed.

Code inspection identifies the execution-validator scaling issue: its existing
`evidence_errors` re-read whole shared files for every proof, now including the
18 explicitly rehashed acquired resources. Reuse the existing stat-keyed streaming
`ObservedFiles` observer across those calls. Preserve all existing schema, status,
UTC, scope/command, path, digest, dependency, authority and state checks, add final
stability verification, and keep the same 240-second deadline. Extend existing
P00-T012 rather than adding a parallel suite: default/cached malformed/escaped/
stale cases agree, shared files hash once per unchanged version, and changed files
refuse. Existing prerequisite tests retain independent late-change/isolation cases.
Focused contract/prerequisite suites pass at
`evidence/P04/osm-stage-development/validation-tooling/20261025T134705.829493Z/report.json`.
The final harness now retains timeout output and continues independent checks.
No Go/browser/runtime input changed; reuse the exact current native/shared reports.

The post-runtime integrity baseline at
`evidence/P04/osm-stage-integrity-baseline/20261025T134516.698472Z` preserves all
150 current manifests and 2,541 current inputs before this tooling change. The
next recording is a tooling/document continuation only. Estimated recording plus
same-bound final execution/all-proof validation is 5–10 minutes based on the
measured ~210-second cached canonical walk; no input hashes are omitted and no
runtime/assertion deadlines increase. Original sources, scenarios, active releases
and production gates remain unchanged. Final current status remains linked by
execution `osm_regional_staging_final_evidence`.

The first tooling-continuation preflight at
`evidence/P04/osm-staging-recording/20261025T134939.005119Z/report.json` refused
another exact prior common-index hash. The independent OG03 address-preview
continuation had added its CP-009 note between the first staging recording and
this integrity baseline. Reconstruct the first staging source from its immutable
baseline and recorded diff, requiring SHA-256
`9a47bd9e328731da118b45d4af0b86408f056ffbef94b83f726f302140d155ef`, and preserve
that address-preview note along with this unit's entries. The reconstruction and
exact first-record-to-baseline diff remain in the existing historical-common
folder. The recorder admits only the two explicitly reviewed historical common
versions, not arbitrary old input hashes. No canonical write occurred in the
refused attempt; no additional application execution is warranted by a document
continuation.

### Nested historical artifact correction

The cached execution validator completes in **60.685 s** within the unchanged
240-second bound, checking **242,380** hash requests across **31,827** unique file
versions. Its second final audit
`evidence/P04/osm-staging-final-checks/20261025T135812.181800Z/report.json` checks
all **150** supported proofs and correctly finds 16 old P00 child-manifest artifact
hashes in five parent proofs. The tooling continuation updated the child manifests
but left parent historical artifact locators aimed at those mutable paths. This
is a recording bug, not a failed runtime/contract test; no acceptance is claimed
for the failed final audit.

Preserve each original child-manifest byte/hash at an exact before snapshot and
change only the historical artifact locator. Never re-hash that old artifact as
if the original parent command had executed the new child. The bounded reusable
`repair_osm_staging_recording.py` snapshots current parents/sources, requires exact
old child hashes from retained baselines, preserves statuses/commands/scopes and
normalizes all canonical artifact references before group publication. Its
preflight checks every updated closure and final stability before writes. The
existing source-snapshot rule also applies to canonical JSON artifacts. The
current baseline is
`evidence/P04/osm-staging-nested-baseline/20261025T140351.100390Z`; first failures,
old parents, old children and runtime proofs remain unchanged in retained history.
The final execution/all-proof checks must pass before final acceptance. No Go or
browser input changed and no runtime matrix is repeated for this metadata repair.

## Bounded native engine jobs — 25 October 2026 (in progress)

Priority: P04-W04/W05's next prerequisite is a durable native build consumer of
verified regional PBF inputs. P04-W04 depends on P04-W01/P02-W04; P04-W05 on
P04-W01. Existing local engineering proofs satisfy this bounded continuation,
not P04-W06's source-admission gates. Reviewed the OG06 plan/checklist/validation,
shared automation/telemetry, actual prerequisite OG02/OG03/OG04 records (these
unfinished units have no completion lessons), and current source/evidence.
Applicable pitfalls: CP-001/002, CP-005/006, CP-008/009/018/023/028/029/030.
The retained pre-edit baseline is
`evidence/P04/engine-job-baseline/20261025T142317.374404Z` (150 canonical proofs,
changed owning/shared documents, tracking and the two original sources).

Coverage/reuse preflight before tests: existing `internal/jobs` tests/native
GeoJSON jobs own workspace locks, history/attempt quotas, parser reuse, SQL commit
reconciliation and scratch cleanup. They do not execute native builds or pin
engine binaries. Existing PBF preparation/projection tests own block/reference/
coordinate integrity, actual ENOSPC and killed projection resume. Reuse the
prepared-input verifier through a read-only native consumer; do not duplicate
PBF decoding or feature projection. Existing `scripts/routinggraph/probe.py` /
`graphupgrade/native_fixture.py` own real tiny Valhalla build/route/image proof,
but not durable build attempt recovery. Reuse their self-authored network and
pinned image, single concurrency, config policy and independent 1732–1738 m route
oracle. A separate engine-job test file is justified by the new process/attempt/
output-seal contract and fault isolation; extend the prepared stream test's
read-only fixture coverage through the new consumer API.

Planned inventory: focused new job policy/ownership/quota/checkpoint/process/
cancellation/privacy tests and existing ingestion race tests (~10–20 s); native
ARM64 tiny graph preparation, actual container kill during native execution and
after a durable build, resume/retry/no-clobber/corruption refusals, fresh native
route and output comparison, actual tmpfs exhaustion, observed memory/CPU/disk
(~1–3 minutes, measured before any regional size increase). New outer cap:
768 MiB/one CPU, network disabled during builds, owned attempts only. Reuse exact
current regional preparation/staging and existing DB/browser proofs: no SQL,
serving or browser behavior changes. Required shared CI/lifecycle/packaging gates
run once after focused verification; no browser matrix or national build is
justified. Full original scenarios, source/national/operator/publication/India/
device/production/whole-unit acceptance remain open. Engine pipeline recovery
is at durable job boundaries; interrupted native builds retain partial attempts
and restart in a new directory, not from a partly mutated Valhalla graph.

First focused run retained at
`evidence/P04/engine-job-development/20261025T142911.185519Z/report.json`: a fixture
charged 14 bytes for the 15-byte `different-graph` literal. Correct only that
oracle (CP-002); source-consumer/CLI tests already passed. The first native run
`evidence/P04/engine-job-runs/20261025T143122.135961Z/report.json` passes actual
native child/cgroup kill, retained partial attempt, attempt-2 rebuild, completed
retry, identity/no-clobber/corruption refusals, exact fresh/resumed graph bytes
and returns the independent 1,735 m route. Its graceful service teardown exceeds
five seconds, making the inventory failed. The revised fixture bounds terminate
then kill/wait and preserves that first result (CP-009). Source review also adds
inherited workspace-lock coverage, so a native child retains exclusion when its
Go parent dies; no production test hook or request deadline is added. The disk
monitor tolerates concurrent native deletion only while unsealed; accepted-tree
verification remains strict. Traversed directory entries have a finite bound.

The next focused inventory (`20261025T143239.135472Z`) caught a race in the
new lock-inheritance test: filesystem readiness proves the child ran, but does
not establish a Go happens-before edge for concurrently closing `os.File` while
`Cmd.Start` reads its descriptor. The worker already closes its guard after
native wait. Emit operational `native_execution` only after successful start;
the test synchronizes through that callback before simulating parent closure.
The resulting focused race/vet/build commands pass in
`evidence/P04/engine-job-runs/20261025T143459.382505Z/report.json`; its runtime
fixture later refuses an embedded route-script indentation mistake before route
execution. Preserve that separate failed overall result. Syntax-check the embedded
script as well as the Python driver before the next native attempt.

`20261025T143646.361634Z` reuses only those exact-current passed compiled-source
race/vet/build commands, validating their input closure, binary/log hashes; the
original overall failure remains failed. Its native route and bounded teardown
pass. The intended disk-full control does not exhaust a 64 KiB tmpfs: the tiny
output succeeds with 36,864 bytes free. Preserve that measured fixture failure
rather than claiming ENOSPC. Use an 8 KiB tmpfs for an actual configuration-write
exhaustion drill. Current preparation and serving/original acceptance stay open.

Shared regression preflight: after the final native pass, run only existing
`releasepool/regress.py --job lifecycle --job packaging` with `GOMAXPROCS=4`.
This includes the required current full Go race/compile/vet/web/HTTP/foundation CI,
eight lifecycle and five packaging cases; expected 3–5 minutes from prior ~60 s
Go race/~80 s repository scan plus lifecycle/build overhead. New process code and
command discovery justify those shared gates. There is no SQL/schema/browser
change, so retain exact-current database, regional staging and browser proofs
without another native database or rendered matrix. Do not overlap cleanup with
preservation baselines (CP-009/018). No runtime/assertion deadline increases.

### Current verified runtime and recording preflight

- `evidence/P04/engine-job-runs/20261025T143812.790899Z/report.json`: all **nine**
  native groups pass in **18.098 s**. The exact-current focused race/vet/binaries
  are reused from the separately failed `143459.382505Z` driver only after source,
  log and executable hashes agree; that earlier overall result stays failed.
  The current run re-executes all mutable native fixtures. Observed native child
  then cgroup KILL leaves no completed manifest; attempt 1 remains byte-exact,
  attempt 2 rebuilds, durable build completion and retry preserve accepted data,
  mtime and history. Fresh/resumed `.gph` bytes match exactly. Actual route returns
  **1,735 m** within the independently owned 1,732–1,738 m interval. Identity,
  changed-policy, corrupt-output and no-clobber refusals pass.
- Maximum observed worker peak is **55,750,656 bytes** under **768 MiB/one CPU**.
  The killed attempt has no completed peak metric and is not included in that
  maximum. This tiny network is not regional/national engine-capacity proof.
  The actual 8 KiB tmpfs records 8,192 used / zero free. A configuration write
  and its failure checkpoint cannot fit; the command safely returns
  `ENGINE_CHECKPOINT_FAILED`, leaves its earlier running event/partial attempt
  and creates no completed output. No native-child ENOSPC cause is inferred
  from a generic exit. Original acquired/prepared sources stay read-only.
- `evidence/P13/pool-regressions/20261025T143852.488498Z/report.json`: required
  shared gates pass in **145.384 s**. Current full CI has **214** top-level Go
  race methods (**43.069 s**), integration compilation, vet, module, HTTP,
  foundation and browser-build checks. **Eight** lifecycle and **five** packaging
  cases pass. No native database or rendered browser matrix repeats; their
  existing scope remains. No Go input changed after these runtime/shared passes.
- `evidence/P04/osm-staging-source-preservation/20261025T144006.424487Z/report.json`
  independently rehashes all **18** original uploads/acquired sources against
  prior expected hashes. No source-admission or resource-copy claim is added.
- The wrong-original-hash `--apply` control under
  `evidence/P04/engine-job-recording-controls/20261025T144241.314864Z/` refuses
  before writes; independent before/after digests preserve all **150** canonical
  proofs and the three tracking files. This is a no-write negative control.
- Idle Docker-only cleanup audit first refuses sandbox `ps` visibility at
  `evidence/maintenance/cleanup-runs/20261025T144241.840160Z/report.json`.
  The same exact empty-filesystem proposal with process visibility passes at
  `20261025T144255.772626Z`: zero eligible deletions, no changes. Both receipts
  remain; sources, tools, caches, evidence and other projects are preserved.

Canonical recording reviews only the exact owning/shared document and Makefile
deltas from the retained baseline, snapshots old source artifacts, and detaches
historical parent artifacts from mutable child-manifest paths before publication.
P04-W04/W05 append current native/shared proof in bounded scope; all original
work/scenario statuses and dependencies remain. Final plan/contracts/execution/
repository/doctor and all-supported-proof closure verification follow recording;
current status is linked by execution `native_engine_jobs_final_evidence`.
No early whole-unit lessons file is created. Next is measured regional native
build capacity and other native tile/search adapters. Original/source/national/
operator/cartography/publication/India/device/production/whole-unit gates remain.


## Four-item regional engine batch — 25 October 2026 (in progress)

The user requested batching four related items before shared verification. This
P04-W04/W05 continuation follows the current checkpoint and unchanged exact
W01/P02-W04 dependencies. Read OG06's plan/checklist/validation, the prerequisite
OG02/OG03/OG04 implementation records (unfinished units have no completion
lessons), shared automation/telemetry and common pitfalls. Applicable prevention:
CP-001/002/005/006/008/009/018/023/028/029/030. No source upload or production
admission is needed for self-authored synthetic engineering. Baseline:
`evidence/P04/engine-regional-baseline/20261025T151955.431693Z`.

The batch has four distinct deliverables: (1) an independently encoded connected
224-by-224 regional grid and measured native build; (2) actual native-child/cgroup
kill and immutable failed-attempt retention, new-attempt recovery and fresh graph
equality at that size; (3) actual native deadline/disk-accounting refusal and
strict immutable-policy retry with no completed output; (4) independently bounded
east, north and diagonal routes across the built graph. These extend the current
engine-job harness rather than introduce a second native fixture. The larger
grid is synthetic workload/capacity evidence, not actual regional/India coverage.

Coverage/runtime preflight: inspected existing enginejobs policy/event/lock/tree/
quota/process-cancellation tests, command correlation/privacy tests, and the nine
native job inventories. They already own tiny process recovery, completed retry,
corruption/identity/no-clobber refusal and actual tmpfs exhaustion. Reuse those
assertions at regional size; add only native deadline/quota failure inventories
(distinct native failure and attempt-preservation contracts) and three routes
from independent grid geometry. Preserve all earlier assertions/failed evidence.
No Go/application/SQL/browser inputs change. Reuse passed focused race/vet/build
commands from `engine-job-runs/20261025T143812.790899Z/report.json` only after exact
compiled-source, lockfile, binary and log checks. Regional generator
executes afresh with pinned osmium 4.3.2. One preparation feeds all four items,
with independent mutable job roots for faults and fresh/recovered builds.

Planned combined run: `probe_engine_jobs.py --workload regional --reuse-focused
evidence/P04/engine-job-runs/20261025T143812.790899Z/report.json`. Existing tiny
measurement is 18.098 s; larger build runtime is unmeasured, estimated 1–5 minutes
for the combined native batch. Each worker retains its existing 120-second bound,
768 MiB/one CPU/no network; regional disk accounting is 256 MiB/max 1,024 files
within existing policy limits. No filesystem reservation is claimed. Run one
combined shared CI/lifecycle/packaging selection after the batch; reuse only
exact-current unchanged children. No redundant native DB or rendered matrix is
justified by these fixture-only changes. Integrity/plan/contracts/doctor and all
supported canonical proof closures still run after recording. All original work/
scenario statuses, source/operator/publication/India/device/production and entire
OG06 acceptance remain open. No early whole-unit lessons file is due.


### Combined batch outcome and exact reuse

`evidence/P04/engine-regional-runs/20261025T152300.790767Z/report.json` first failed
before native execution with `KeyError: exit_code`: the supplied prerequisite
report itself reused earlier passing commands. The reader now follows at most
16 unique report references and verifies each declared report hash, compiled input
closure, command logs and binary. Negative wrong-compiled-input/origin-report-hash
controls refuse before native execution. Original failed reports remain failed;
no historical result is relabelled. This recurrence is recorded under CP-006.

Current native batch:
`evidence/P04/engine-regional-runs/20261025T152332.235405Z/report.json`, all **11**
inventories / **four** batch items pass in **53.452 s**. The 4,599,325-byte PBF
contains 50,176 nodes / 99,904 connected road segments / 150,080 elements /
199,808 references, independently counted by pinned osmium 4.3.2. Preparation
runs once in 15.087 s; fresh/recovered native workers take 10.999/11.558 s.
Actual native-child/cgroup kill, byte-exact retained attempt, attempt-2 rebuild,
completed retry, corruption/policy/engine/no-clobber refusals and exact graph-byte
comparison retain their earlier assertions at the larger size. The output tile
contains 15,230,960 bytes. Maximum completed worker peak is **267,878,400 bytes**
under **768 MiB/one CPU**; the killed attempt has no completed peak and is excluded.
Memory/cpu/disk observations stay in the native receipt, without capacity extrapolation.

Both new faults reach `native_execution`: the one-second native deadline returns
TIMEOUT and the 8 MiB logical disk guard returns JOB_DISK_QUOTA. Failed attempt
history remains inactive, with no build.json; relaxed-policy resume refuses
without changing any bytes/mtimes/history. The quota attempt retains 39,969,528
bytes, **31,580,920 bytes above** the logical 8 MiB threshold because monitoring
polls while native files grow. This is measured overshoot, not a hard filesystem
quota or filesystem reservation. The separate actual 8 KiB tmpfs exhaustion
inventory also passes. The normal regional build keeps its original 120-second
deadline; no application timeout/limit/assertion is weakened.

Three native routes span the grid: **24,306 / 24,753 / 49,059 m** for east/north/
diagonal. Independent spherical geometry yields the separately authored intervals
24,109–24,401 / 24,647–24,946 / 48,736–49,346 m; the allowance covers earth-model
and metre-rounding differences while rejecting missing corridors/gross detours.
This is synthetic route integration, not actual source/profile legality or UI.

One combined shared pass at
`evidence/P13/pool-regressions/20261025T152521.988699Z/report.json` reuses the exact
current 214-method Go race CI, eight lifecycle and five packaging cases. A separate
inspection confirms all 421 lifecycle / 419 CI / 391 packaging input hashes still
match, and the recorder also checks their artifacts/child closures. No Go/SQL/web
source changed in this batch. This is explicitly reused proof, not fresh CI or
rendered testing. The fourfold runtime saving is unmeasured; the actual native
batch and reuse timing are recorded instead. All 18 original uploads/acquired
files rehash against the previous receipt at
`evidence/P04/osm-staging-source-preservation/20261025T152533.508329Z/report.json`.

The existing recorder/finalizer add a separate regional-batch key, validate the
complete four-item selection and preserve tiny evidence, exact historical source
bytes, parent proof artifacts and every original work/scenario status. The final
proof remains linked by execution `native_engine_regional_batch_final_evidence`.
Next inspect native tile/search adapters and group four ready items. Actual
regional/national capacity, source/admission/operator/cartography/publication,
India/device/production/full original/whole-unit gates remain open. Identity/
private and source follow-up remain deferred. No new human upload is required.


Recording wrong-original-hash control with `--apply` refuses before writes:
`evidence/P04/engine-regional-recording-controls/20261025T152827.989883Z/control.json`
independently preserves all 150 canonical proof hashes and three tracking files.
The idle cleanup audit at `20261025T152759.089538Z` refuses the protected Go cache
without deletion. A separately recorded empty-filesystem Docker-only proposal
keeps that cache and every retained evidence/source path. No global prune runs.

Docker-only idle audit passes at
`evidence/maintenance/cleanup-runs/20261025T152846.943161Z/report.json`: no eligible
Docker deletions and zero filesystem changes. The earlier protected-cache refusal
remains separate. Canonical recording and final integrity checks now follow;
these verify evidence/document closure and do not repeat native or browser work.

## Four-item native tile job batch — 25 October 2026 (in progress)

Current dependencies P04-W01/P02-W04 and regional input/job proofs were inspected,
with OG06 plan/checklist/validation, OG08's existing profile/archive plan and
record, OG15's separate search-index lifecycle, shared automation/telemetry,
OG01's completed lessons and unfinished OG02/OG03/OG04 records. Applicable
pitfalls: CP-001/002/003/005/006/008/009/013/018/023/028/029/030. No whole-unit
lessons are due. Baseline: `evidence/P04/tile-job-baseline/20261025T154711.699712Z`.
No original source, upload, active release or supplemental scope changes.

The four related items are (1) fixed, hash-pinned Planetiler builds from verified
regional PBF preparation; (2) actual native-child/cgroup kill, retained failed
attempt and fresh-attempt recovery; (3) immutable completed retry, profile/policy/
binary/corrupt-output and quota/deadline refusal; (4) full decoded archive identity
and semantic equality against independently authored existing basemap oracles.
Search was inspected: its PostgreSQL import/freeze/dump/restore lifecycle is
separate and remains the next bounded batch. These are four engineering items,
not four newly accepted original work packages.

Mandatory coverage/runtime preflight: read all existing enginejobs policy/event/
lock/tree/quota/process cancellation tests, command diagnostic test, nine native
Valhalla inventories and existing basemap build/probe/decoder/oracle. Extend the
existing policy and durable-event tests for the typed Planetiler branch; add one
small recipe/resource/source/output contract test because these fixed Java inputs
are distinct from Valhalla's generated configuration. Reuse native fixture helper
and the existing basemap source, seven-layer/zoom/Unicode/ID/hole/seam oracle and
decoder. The separate tile selection in the existing driver is justified by a different engine image/process,
SQLite/MVT artifacts and independent corruption/policy failures. Preserve every
Valhalla assertion; rerun its existing tiny native inventory because shared Go
job code changes. Regional Valhalla proof remains historical in its original scope.

Planned selection: focused Go race/vet and linux/arm64 binaries once; native tile
kill/resume/fresh/retry and isolated failures under one CPU/1.5 GiB, fixed 768 MiB
heap/no network, 128 MiB logical candidate accounting and 120-second worker bound;
existing tiny Valhalla inventory; one shared lifecycle/current CI/packaging pass.
Expected native/shared time is 3–6 minutes; tile build runtime is unmeasured.
No browser or database migration changed, so no rendered/DB matrix repeats.
Full plan/contracts/execution/repository/doctor and all supported proof closures
remain required after reviewed recording. Tile completion means sealed inactive
native bytes; full cartography/source/production admission remains separate.

First native attempt `evidence/P04/tile-job-runs/20261025T155211.607239Z/report.json`
passes focused race/vet/build, observes a real Java child and kills its cgroup.
Recovery correctly refuses JOB_DISK_QUOTA: the native mmap sorter reserves a
259,500,714-byte sparse chunk under the unchanged 128 MiB logical budget. The
retained file stat has zero allocated blocks; this is logical accounting, not
physical ENOSPC or OOM (cgroup OOM counters are zero). Pinned Planetiler 0.10.2
ExternalMergeSort/PlanetilerConfig source confirms `mmap_temp` selects this path.
The fixed tile recipe now uses `--mmap-temp=false`, retaining disk-backed sorting,
all quotas, heap/CPU/deadline and independent output assertions. No old attempt
or policy is overwritten/adopted. Current focused/native proof must rerun for
this recipe change. While reviewing the shared harness, a moved embedded Python
route snippet's indentation was corrected before the required Valhalla run.

### Current native verification and exact prerequisite reuse

- `evidence/P04/tile-job-runs/20261025T155448.987345Z/report.json`: all **11**
  inventories / **four** items pass in **79.445 s**. Focused Go race takes
  **15.610 s**; vet and both linux/arm64 workers pass. Observed Java/cgroup kill
  preserves attempt 1, recovery builds attempt 2 in **10.997 s**, and completion/
  completed retry preserve all accepted bytes, mtimes and history. A separate
  fresh build takes **10.848 s**. Both archives are **36,864 bytes / 29 tiles**,
  with identical raw SHA-256
  `025668308d4aedc22de08838c10a276f92fa3d510b276b3517d7e54a591b4ae2` and every
  decoded semantic SHA-256
  `09dbf4922a828f50d46f925481e12fe365d296ac77b5a40fe1071d97a181de1c`.
  The entire existing seven-layer/Unicode/large-ID/grade/zoom/point/hole/seam
  oracle passes on both outputs. No tile/profile assertion is weakened.
- Maximum completed worker peak is **179,859,456 bytes** under **1.5 GiB/one CPU**
  and the fixed **768 MiB heap**. The killed attempt has no completed peak and
  is excluded. Native one-second TIMEOUT and 1 MiB accounting JOB_DISK_QUOTA
  cases preserve inactive failed events; a relaxed-policy retry refuses without
  changing bytes/mtimes/history. Actual **8 KiB tmpfs** has 8,192 used/zero free;
  no completion is published. Binary, profile, schema, classpath, policy and
  corrupt-output refusal pass. Poisoned inherited Java options cannot alter
  successful builds. Original source/prepared files remain byte-exact.
- `evidence/P04/tile-job-development/20261025T155521.296154Z/report.json` proves
  the shared basemap oracle is the exact extracted prior assertion body and
  reproduces its prior geometry observations on hash-verified historical tile
  bytes. This is assertion-refactoring verification, not a fresh historical run.
  The original density L−1/L/L+1 and invalid-polygon cases remain in their owner;
  the unchanged profile/decoder and those historical acceptance limits retain
  their scope. The fresh tile run above independently exercises the new path.
- `evidence/P04/engine-job-runs/20261025T155641.611832Z/report.json`: all **nine**
  original tiny Valhalla native inventories pass in **158.918 s**, including
  fresh/recovered exact graphs and independently expected **1,735 m** routing.
  It reuses only focused race/vet/binaries from the current tile report after
  verifying the full compiled-source/lockfile/binary/log/report closure; all
  mutable Valhalla fixtures execute anew. Native build times are observations,
  with no cause inferred from comparison to earlier shorter runs.
- `evidence/P04/osm-staging-source-preservation/20261025T155748.339710Z/report.json`
  rehashes all **18** original uploads/acquired files against prior expected
  hashes. No source admission or resource replacement follows.
- The false-original-hash `--apply` control at
  `evidence/P04/tile-job-recording-controls/20261025T155834.436823Z/control.json`
  refuses before writes and independently preserves all **150** canonical proof
  hashes and all three tracking files. The refusal is intentional; no failed
  source/native/runtime attempt is relabelled as a pass.

One fresh shared CI/lifecycle/packaging pass follows; its actual results are
recorded below. Canonical continuation must review exact old/shared source
snapshots and preserve nested historical artifacts. Original work/scenario
statuses and dependencies, source/India/national/operator/cartography/publication/
device/production/full original/whole-unit gates remain unchanged. Search-index
jobs and measured larger tile jobs remain open. Identity/private integration and
source follow-up stay deferred, with no new upload or early unit lessons.

### Retained shared failure and unchanged retry selection

First shared selection
`evidence/P13/pool-regressions/20261025T155932.284328Z/report.json` fails lifecycle
at its documented validate/current-CI step; seven earlier lifecycle cases pass
and packaging is not attempted. Its CI
`evidence/P03/ci-runs/20261025T160217.891290Z/report.json` has **213** passing
ordinary top-level Go race methods and two failing methods. Three unchanged
area vertex-payload subcases exceed their existing five-second HTTP header
limit; the routing pool's healthy mode 0 returns GRAPH_UNAVAILABLE under its
existing 100 ms deadline. All other CI commands pass. Neither source nor native
tile/Valhalla evidence changes. This failed whole gate remains failed.

The launch omitted the existing owner-record `GOMAXPROCS=4` setting (documented
in the earlier native-job preflight); this is an observed execution omission,
not proof of the timing failures' cause. Inspect both complete test bodies and
logs; retry exactly those two methods with that existing setting, then run the
same required full CI/eight lifecycle/five packaging inventory with
`GOMAXPROCS=4`. No test, source, HTTP/context/CI deadline or acceptance assertion
changes. This failure-triggered selection adds no browser/database matrix.
Allow roughly 3–6 minutes from the slower current native/lifecycle observations;
actual timing remains recorded separately. Original first-failure reports/logs
are retained explicitly by the recorder without passing them through its
accepted-current evidence path.

The unchanged two-method focused race retry at
`evidence/P04/tile-job-development/20261025T160640.191629Z/report.json` takes
25.947 s: routing passes; the area validate/vertices/chunked subcase again exceeds
five seconds. Retain this focused failure separately. `uptime` observes load
166.56/216.34/140.82; it is context, not proof of causation. The preceding owner
record also used two workers for the isolated area method. That unchanged
`GOMAXPROCS=2` retry passes in **29.222 s** at
`evidence/P04/tile-job-development/20261025T160831.220409Z/report.json`.
The required fresh full shared selection now uses the recorded `GOMAXPROCS=4`;
no focused pass substitutes for it. All application/test/CI deadlines remain.

### User-requested disk cleanup during this batch

The user explicitly requested deleting unwanted data as in the earlier cleanup.
Pause new builds while auditing/applying cleanup. The second shared attempt
`evidence/P13/pool-regressions/20261025T160935.475706Z/report.json` had already
failed its documented validate step at the unchanged outer CI deadline; its
partial CI directory remains exact and is separately wrapped at
`evidence/P04/tile-job-development/20261025T164300.120698Z/report.json` without
inventing a completed CI report. No timeout, assertion or source changed to make
that partial run pass.

Read CLEANUP.md, existing cache/image/APFS tools and all native maintenance test
bodies. New current audit reuses the exact mutator allowlist and avoids previously
reclaimed immutable targets. Additional paths are strictly old generated fixture
binaries in timestamped P03–P13 owners and dev test image/operator contexts;
original data, evidence, toolchains and P02 previews are excluded. Extend the
existing path-refusal test and add the distinct process-classification contract;
all **15** maintenance safety methods pass in **0.093 s**. Atomic hash/ACL/xattr/
mtime/owner checks, separate inodes, write isolation, rollback, one-hour age,
active jobs, open files and mounts remain unchanged. Exact pre-work/current
sources and tests are retained under
`evidence/maintenance/build-reclaim-development/20261025T162315.297005Z/`.

The first zero-change reclaim receipt refuses two inert P02 HTTP previews and
bundled Node tool runtimes as builds. Inspect exact identities, keep processes
running, and share a narrowly pinned classifier between tools. Unknown/changed
runtimes and real builds remain refused. A later pilot overlaps its read-only
audit and correctly refuses; both failures remain. Serialize audit and apply.
The current full audit is
`evidence/maintenance/storage-review/20261025T162934.380443Z/report.json`.

The serialized 20-file pilot at `20261025T163102.101331Z` and 1,083-file full pass
at `20261025T163205.982661Z` under `evidence/maintenance/build-reclaim-runs/` pass:
**1,103** independent files retain their exact bytes and metadata while redundant
storage is unlinked. Combined duplicate logical bytes are **15,619,797,397**;
observed free-space increase across those two windows is **14,944,649,216 bytes**.
Logical bytes, APFS sharing and concurrent free-space changes remain distinct.
The source audit and pilot are hash-referenced by the remaining candidate list.
The read-only source audit snapshots remain in their original report directory.

Reviewed `cleanup-runs/20261025T163536.459587Z` removes only the unreferenced npm
cache (**39,899,136 allocated bytes**); no Docker container/network/volume is
eligible. Current `image-cleanup-runs/20261025T163843.477149Z` removes **eight**
unused old MapsService app/operator images without force, retaining current/
newest/protected images, all containers/volumes and pinned dependencies. No global
prune runs. Reports retain every command, decision and before/after observation.

Independent post-cleanup verification
`evidence/maintenance/preservation-verification/20261025T164110.189001Z/report.json`
rehashes all **1,103** reclaimed files, confirms separate inodes/link count 1,
unchanged **150** canonical manifests/original documents and retained active
preview paths. The separate source receipt
`evidence/P04/osm-staging-source-preservation/20261025T164110.190038Z/report.json`
rehashes all **18** uploads/acquired files. Observed free space is now about
**27 GiB**. Go cache/toolchains, source uploads, releases, evidence and other
projects remain preserved.

After cleanup, the unchanged full shared selection reruns with GOMAXPROCS=4.
Host load observation is 4.35/11.78/52.69 versus the earlier 166.56/216.34/140.82;
this comparison is not controlled causal proof. The cleanup changed resources,
not assertions, application code, deadlines or acceptance inventory. Existing
current tile/Valhalla native proofs are reused after exact input checks.

### Final current shared pass

`evidence/P13/pool-regressions/20261025T164150.541611Z/report.json` passes the
same required selection after cleanup, with GOMAXPROCS=4 and unchanged deadlines:
**215** ordinary top-level Go race methods, full compile/vet/modules/HTTP/
foundation/browser-build CI, **eight** lifecycle cases and **five** packaging
cases. No native/database/rendered matrix repeats. All earlier partial/full/
focused failures remain separate. Current tile and Valhalla native input hashes
still match exactly; their executed scopes do not expand through this reuse.

Canonical recording adds a separate `native_tile_jobs` continuation and a
supporting maintenance-receipt entry. It reviews only exact old/changed source
snapshots, keeps historical source/child artifact bytes and original commands,
work/scenario statuses, dependencies and active resources, and checks all
supported proof closures before any write. The required final metadata gates
remain linked by `native_tile_jobs_final_evidence` in execution state. Next is
the bounded Nominatim search-index job lifecycle; larger tile builds and original
source/national/operator/cartography/publication/India/device/production/full
original/whole-unit acceptance remain open. No new human upload is requested.

Recording preflight `evidence/P04/tile-job-recording/20261025T164909.342789Z/report.json`
was deliberately interrupted before writes when review found that generic current
report ingestion would turn 1,238 old audited fixture binaries into permanent
application prerequisites. User asked about `.tools`/old evidence size during
that review. Canonical/tracking bytes stay unchanged. Maintenance receipts now
remain immutable historical artifacts, with current cleanup source/test pins
checked separately; inactive audited binaries are observations, not new product
input requirements. Existing required application inputs/artifacts and every
native/shared gate remain unchanged. This correction prevents new accidental
retention and does not delete or waive any prior proof requirement.

## Combined search jobs and larger builds — 25 October 2026 (in progress)

The user explicitly combined search-job batch A and measured-build batch B.
Four items: durable bounded Nominatim jobs; larger synthetic routing builds;
larger synthetic tile builds; larger synthetic search builds. OG06 owns the
job/input continuation; OG08/OG14/OG15 keep their existing component/source and
acceptance ownership. Exact P04-W01/P02-W04/P11-W01 dependencies, OG06/OG08/OG15
plans/checklists/validation, OG01 actual lessons, automation/telemetry and current
regional/tile/search evidence were inspected. Applicable pitfalls:
CP-001/002/005/006/008/009/013/018/023/028/029/030. Baseline:
`evidence/P04/search-scale-baseline/20261025T172940.763141Z`.

Coverage/reuse preflight: existing enginejobs tests own policy/event/lock/tree/
quota/cancellation; extend them for the typed search branch and separately owned
PostgreSQL scratch accounting. Existing search-index native inventory already
covers tiny import/freeze/canary/dump/restore/read-only/stale/corruption/ENOSPC;
reuse its recipe conventions and independent expectations. Distinct new checks
are durable regional-PBF job pins, actual native kill and fresh-attempt rebuild,
completed retry, aggregate database/output budget, and larger native workloads.
Do not claim native internal import stages resume. Preserve original assertions.
Existing regional routing and full decoded tile oracles are extended by an
explicit larger selection; existing tiny selections still run because shared
Go runner changes. Compiled workers/focused race/vet run once per exact closure;
mutable databases/jobs stay isolated. One full shared CI/lifecycle/packaging
selection follows final code; no browser journey changes or repeated matrix.

Initial budgets: search 2 GiB/one CPU, 1 GiB combined logical job+separate DB
accounting, 300 seconds per worker; routing 768 MiB/one CPU; tiles 1.5 GiB/one
CPU and unchanged 768 MiB heap. Tiny search first; then owned synthetic larger
fixtures under existing 64 MiB/2,000,000-element input caps. Existing regional
routing is 150,080 elements; next selected grid is 300-by-300. Tile source remains
within the existing profile/density/archive contracts. Expected native/shared
validation 8–15 minutes, with larger search import runtime unmeasured. Host has
37 GiB free and Docker 8.32 GB/10 CPUs; serialize heavy builds. Full final
plan/contracts/execution/repository/doctor and canonical integrity remain due.
No national import, source admission, publication or new upload is authorised
by this engineering batch; parked source/identity/private work remains parked.

### First combined-batch failures and corrections

- Tile run `20261025T173542.942153Z` completed native assertions but refused final
  source integrity because a larger-fixture correction was made during the run.
  Preserve this failure; freeze source closures before launching and reuse only
  independently verified unchanged compiled prerequisites.
- Tile runs `20261025T173751.999833Z` / `20261025T173936.075133Z` exposed live
  host-mutation visibility problems: a changed resource was accepted once, and
  the atomic replacement was absent to a subsequent container. The retained
  `search-scale-development/resource-visibility` observation sees the changed
  hash and correct ENGINE_IDENTITY_MISMATCH afterward. Initial visibility cause
  is not fully established. Prebuild separate immutable bad-resource roots before
  launch; preserve all three original resource-refusal assertions and unit
  in-place mutation coverage. Current tiny tile run `20261025T174140.416609Z`
  passes before the later search-only policy refinement; it retains that scope.
- Search attempts `20261025T174239.545427Z` / `20261025T174545.959536Z` stop in
  PostgreSQL setup. The second retained initdb log explicitly reports wrong data
  directory ownership on the macOS bind mount. Use separate labelled Linux Docker
  volumes; archive native attempts/logs before checked owned-volume removal.
  Native logs are retained even when process observation fails before kill.
- Search `20261025T174806.689521Z` observes actual PostgreSQL/Nominatim import and
  kills the cgroup. Recovery correctly refuses JOB_FILE_QUOTA while Nominatim
  creates its partition tables. Add a distinct bounded native `runtime_files`
  allowance, selected at 16,384 (maximum 32,768); original output/routing/tile
  file caps, one-GiB joint storage and worker deadlines remain unchanged. Extend
  existing policy/budget assertions; later complete runs must verify this scope.

The first larger tile run `20261025T175506.062357Z` builds successfully but its
new metadata oracle incorrectly expects unrounded bounds. Actual archive bounds
use five decimal places. The independent existing decoder is then applied to
those retained bytes in `search-scale-development/large-tile-budget`: the
36-copy source also correctly exceeds the unchanged density limit at z6
(**180 > 128**). This is not an admitted candidate. Correct the new metadata
expectation to its actual serialization precision and select 16 copies so the
larger source keeps the non-target density contract valid. Every tile still runs
the original 128-feature/schema/identity/geometry checks and each copy runs the
original independent basemap oracle. Original density L−1/L/L+1 assertions and
profile/source geometry are unchanged. This is a fixture correction, not a cap
increase or acceptance of the 36-copy archive. Re-execute affected helper-pinned
tiny search/tile runs; routing proofs whose complete input closure stays exact
are eligible for verified reuse. The new selected source has 672 elements,
16 times the original 42-element fixture; it is not regional cartography.

### Current complete native composition

`python3 scripts/implementation/probe_search_scale.py --resume evidence/P04/search-scale-runs/20261025T175109.994542Z/report.json --tile-tiny evidence/P04/tile-job-runs/20261025T175657.579393Z/report.json`
passes at `evidence/P04/search-scale-runs/20261025T175745.401442Z/report.json`.
All **60** selected native inventories pass. Its 320.359-second resumed interval
reuses exact-current tiny tile and tiny/larger routing reports; it re-executes
helper-pinned tiny search, corrected larger tile and larger search. Original
commands and source/binary/report/artifact hashes remain in each child report.

Larger routing: 90,000 nodes / 179,400 ways / 358,800 references / 8,279,350 PBF
bytes; recovered/fresh commands take 15.234/16.273 s. Independent east/north/
diagonal routes are 32,590 / 33,189 / 65,779 m inside their source-derived bounds.
Peak is 344,375,296 bytes under 768 MiB/one CPU; all 11 inventories take 76.305 s.

Larger tile: 672 elements, 16 translated independent source copies, 257 tiles and
163,840 archive bytes. Recovered/fresh commands take 5.526/5.376 s; every decoded
semantic matches and each copy retains the existing independent seven-layer/
identity/Unicode/zoom/point/hole/seam oracle. Peak is 182,788,096 bytes under
1.5 GiB/one CPU; all 11 inventories take 24.172 s. Original 128-feature cap and
8-MiB archive cap remain unchanged; this is not full regional cartography.

Larger search: 12,100 POIs plus a town, 12,101 elements / 52,151 PBF bytes.
Recovered/fresh commands take 60.829/58.372 s and seal 18,661,388 / 18,661,453-byte
actual dumps. Two exact forward/reverse source canaries, read-only roles, marker
identity and a 6.515-second new-cluster restore pass. Raw dump equality is neither
required nor claimed. Peak is 459,137,024 bytes under 2 GiB/one CPU; all nine
inventories take 172.999 s. The tiny search inventory also passes all nine groups
in 121.861 s with a 401,301,504-byte peak. Native attempt archives and checked
volume cleanup receipts remain with each separate run.

All 18 original uploads/acquired files match prior hashes in
`evidence/P04/osm-staging-source-preservation/20261025T180108.829751Z/report.json`.
One final shared selection is now running with GOMAXPROCS=4:
`python3 scripts/releasepool/regress.py --job lifecycle --job packaging`.
Prior measured runtime is about three minutes. Native/browser matrices do not
repeat; required final metadata/canonical gates follow. Actual regional/national
capacity and source/cartographic/publication/India/operator/device/production/
full original/whole-unit gates remain open. No new human upload is needed.

### Shared gate and final recording

The first shared selection `evidence/P13/pool-regressions/20261025T180343.274551Z/report.json`
passes seven lifecycle cases, then current CI
`evidence/P03/ci-runs/20261025T180440.427398Z/report.json` fails the existing
TestRouteNativeFaultsPinningCancellationAndRecovery healthy-request case with
GRAPH_UNAVAILABLE under its 100-ms context. Application/test source and deadlines
are unchanged; root cause remains unconfirmed. The unchanged focused race passes
at `search-scale-development/routing-focused-20261025T180752.901330Z/report.json`.
The required full same-selection GOMAXPROCS=4 rerun passes at
`evidence/P13/pool-regressions/20261025T180756.302171Z/report.json`: **216** ordinary
Go race methods plus compile/vet/modules/HTTP/client-build CI, **eight** lifecycle
and **five** packaging cases. No assertion/deadline change or native/browser
matrix repeat occurs. First failures remain separately retained.

Canonical recording now validates every current native/shared/preservation report,
reviews exact before/after application/tool/document deltas, retains old source
and child-manifest bytes, and preserves original work/scenario/dependency and
active resource/release states. Execution `native_search_scale_batch` records this
engineering continuation; `native_search_scale_batch_final_evidence` holds all
required final plan/contracts/execution/repository/doctor and 150 supported
canonical proof outcomes. Those actual results remain separately inspectable.
No original scenario or whole unit is promoted and no early lessons file is due.


## Actual Bengaluru development pipeline — 26 October 2026 (in progress)

Direct user authority reopens source research and requests a measured actual region. Reuse the existing 12,035,420-byte reference-complete Bengaluru pilot (SHA-256 301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1; 1,361,366 nodes, 315,225 ways, 323 relations). Parent/city lineage and the original failed build wrapper stay retained. This is an inactive native development experiment; no changes to production source or synthetic-only durable-worker gates. CP-001/002/006/009/018/023/028/030 apply.

Coverage/runtime preflight: reuse pinned extractor and existing Planetiler development profile plus existing native Nominatim lifecycle recipe. Derive source canaries and independent spherical road bounds from the actual PBF before any build. Fresh tiles/routing/search run serially under digest-pinned network-disabled images, one CPU, 2 GiB each, 600 seconds each, 6 GiB logical monitored scratch and 8 GiB free-space floor. Storage accounting is not a reservation. Retain separate stage logs, first failures, actual memory/disk/timing and exact hashes; clean only exact labelled owned containers/volumes. Previous actual tile pilot took 17.114 seconds native; routing/search runtime is unknown and measured here. No national build, publication, coastline, regional completeness, India coverage, profile/legal or production acceptance is inferred.


### Actual pilot verified

The 1,676,914-element actual Bengaluru pilot now produces native tiles/routing/search under the stated separate development budgets. Fresh tiles: 60 tiles / 8,986,624 bytes, 30.096 s, observed peak 1,420,800,000 bytes. Native routing: 14.906 s, observed peak 185,696,256 bytes; actual three source roads produce 269/671/417 m against independently derived source-polyline bounds. Native search: 121.854 s to readiness, observed readiness peak 1,304,096,768 bytes, approximately 735 MB logical measured database bytes; three independent actual source IDs/coordinates and forward lookups pass. Its sealed dump is 29,282,589 bytes, SHA-256 2c2862ed7ada6bd6f102d64979446e303a98ee19dfcc0c7460fb6536f1278b7c. Search's memory sample precedes final canary/dump completion; Docker enforces the two-GiB lifetime cap, but that sampled value is not a full-lifetime peak claim.

The first wrapper fails on a missing search pin in the P02 image inventory after both builds complete. It stays failed. The next invocation verifies complete source/script/native-state/output hashes, reuses only those completed tile/routing stages and executes search fresh: evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json. The correct pin owner is config/searchindex/candidate-v1.json; no image/source/worker gate changes.

Independent verification decodes all 60 tiles / 533,323 feature occurrences, checks retained source POI names/quantized locations, and restores the native dump into a fresh isolated PostgreSQL cluster with exact same source ID/coordinate/forward canaries. Restore takes 13.484 s, observed peak 532,418,560 bytes; evidence/P04/actual-region-verification/20261025T185650.189613Z/report.json. Occurrences include cross-zoom/edge duplication; no unique/full coverage claim. Both native and verification clean only exact labelled owned resources, retaining input/output hashes, native logs and first failures. Durable job workers retain their synthetic-only source restrictions; this pilot is inactive separate native tooling.

Existing current public-composition/shared regressions pass under OG07, and original uploads remain hash-preserved. This completes the requested measured actual-region experiment. Real-source production admission, full/regional/national capacity and completeness, coastline/cartography, India/political/DEM/quality, public serving, operator/device/production and entire original unit acceptance remain open. Canonical/final links are execution public_postal_composition / public_postal_composition_final_evidence; no early lessons file.


## Selected source adapter and catalogue review preflight — 26 October 2026

Read OG06/OG07/OG18 plans, checklists and validation, exact tracker dependencies,
current prerequisite implementation/evidence and OG01 completed lessons. CP-001,
CP-002, CP-006, CP-007, CP-018, CP-022, CP-023 and CP-024 apply. No new whole-unit
lessons file is due. Preserve the source-selection registry, originals and all
150 current proofs; baseline is evidence/P12/review-source-baseline/20261026T015635.768026Z/baseline.json.

Coverage review: postal directory contracts already own PIN/name/status/coordinate
limits; native postal import owns offices versus codes versus polygon parts,
provenance, topology rollback and isolation. New source-mapping cases own the
distinct acquired CSV layout, source rows, exact geometry tokens, unknown status,
selected-source sample and hash-before-parser CLI boundary. Reuse the retained
selected Kaggle 0-sample and exact inspector closure; never parse held GeoJSON,
alternate formats or OpenCity. The directory is a separate role and needs one
bounded scan. Existing graph-upgrade inventories own split/quarantine/retained
history and native engines; the catalogue inventory owns generic opaque verifier
refusal. Extend graph-upgrade integration with the real catalogue bridge, current
permissions/admissions before effects and replay, forged hashes, wrong bundle/
target and transaction-held locks. Keep native engine assertions and original
scenario states unchanged. Separate new source unit tests are justified by this
new format and CLI boundary, not duplicate postal-domain behavior.

Selection: pinned Go race/vet for ingestion, graphupgrade, catalogue and new CLI;
existing postal and graph-upgrade native harnesses with owning additions; one
shared CI/lifecycle/packaging selection and final plan/contracts/execution/source
preservation gates. Expected incremental runtime: source mapping <20 s, each
native fixture 1–3 min, shared gates 2–5 min based on retained runs. No browser
code changes; existing rendered journeys remain historical, not re-executed.
Authenticated administration, P13-W02/W06 admitted-source dependencies, national
builds and production remain open. This is maps engineering only.


## Selected-source adapter and actual catalogue review — 26 October 2026

**State:** verified bounded engineering continuation; original work-package and
whole-unit acceptance remain unchanged. `make postal-source-test` and
`make catalogue-upgrade-test` are reusable. Source selection is unchanged.

The explicit Go source adapter reuses the prior selected Kaggle sample with its
exact parser/config/artifact closure. No held/alternate polygon dataset is parsed.
One separate CSV scan of 165,627 records selects 81 offices for nine source
boundaries (14 polygon parts). Independent source-row/geometry/property oracles,
exact numeric tokens, repeated same-PIN identities, unknown statuses, malformed
layout/UTF-8/coordinate/JSON refusal, row-byte boundaries and cancellation pass.
The opt-in importer checks immediate parent hashes with a separate 32 MiB
streaming cap and stores unchanged P01-derived manifests; original-only default,
1 MiB derivatives and geometry quotas remain. All 11 native postal inventories
pass with exact actual geometry/properties/provenance and unchanged serving
sentinels. Coverage is a synthetic engineering fixture, not approved geography.

The actual graph-upgrade/catalogue bridge pins an immutable candidate bundle to
an explicit target admission and hashes actual complete queue pins/decisions.
Current subject authority and source/target admissions guard both effects and
receipt replay. Forged proof/decision/bundle/target, incomplete queue, revoked
related access and rejected target replay refuse. Nested routing reads use one
connection, with subject locks held through catalogue commit. It resolves review
state only; it never publishes, admits a source or makes a road decision. All
18 existing/extended native graph inventories pass, including actual engine
fixtures, exact catalogue candidate/job/review/event/outbox bytes after actual
database/process restart and existing source-engine retirement/history proof.

Evidence:
- Postal: `evidence/P04/postal-source-runs/20261026T021923.422764Z/report.json`
  (31.306 s, including the 11-case native child).
- Graph/review: `evidence/P13/rebinding-native/20261026T021802.584560Z/report.json`;
  exact before/after catalogue snapshot SHA-256
  `94070c9218a83d5bf467c0d898fe82964c5003a6edacebf02f34a7a2cf2c0842`.
- Shared: `evidence/P13/pool-regressions/20261026T022111.418253Z/report.json`;
  222 current Go race methods, eight lifecycle and five packaging cases pass.
- Preservation: `evidence/P04/osm-staging-source-preservation/20261026T022145.031999Z/report.json`;
  all 18 original uploads/acquired files match prior hashes.

The first focused expectations used omission/generic malformed errors instead of
existing null/DUPLICATE_KEY contracts; corrected expectations preserve exact
value/code assertions. The first source reuse reader expected a passed prefix
instead of the inventory's exact non-admitted outcome. The first actual geometry
assertion used one-based instead of existing zero-based ordinals. A parsed-options
namespace was shadowed by an existing Docker argv list after all native checks
passed. A new release fixture collided with immutable existing `g2` artifact IDs.
All failures and original source bytes remain retained. CP-001/002/006 and new
CP-032 record fixes. Concurrent Docker harnesses caused a preservation-inventory
failure when the other owned fixture completed cleanup; final native harnesses
run sequentially with the unchanged preservation assertion.

Safe structured failure logs retain operation, finite stage, run correlation,
elapsed time and cause; source rows/reasons/geometry/locators/SQL/credentials and
arbitrary exception text are absent. The new importer stderr is captured
separately from its unchanged stdout JSON response. CP-023/024/022 apply.

The stale-source recording control refuses before publication and preserves all
150 canonical manifests. Historical runtime commands remain historical; current
scoped evidence is separate. Final reconciliation/validation is recorded by
execution `postal_source_catalogue_review` and its final-evidence key.

Authenticated publisher/session UI, external worker dispatch/build automation,
source rights/version/quality admission, approved geographic coverage, full
coastline/cartography, national resources/builds/India checks, device/operator/
production/full original and whole-unit acceptance remain open. P13-W02/W06
retain original dependencies; identity/private work stays deferred. No new human
action, upload or whole-unit lessons file is requested.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J60: index exact existing Valhalla/Planetiler/Nominatim and larger synthetic commands with inactive scope. No native data import/build, corpus, capacity or source acceptance is rerun or inferred.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.

## Functional regional application continuation — 26 October 2026

Participating feature work is verified only within the nine-item local Bengaluru
batch. The normal Go server/ordinary workspace uses real regional source data,
exact pins and honest missing/unavailable states. Full original/source/India/device/
identity/operator/production and whole-unit gates remain open.

See OG07 implementation.md, `docs/development/REGIONAL-FUNCTIONAL-BATCH.md` and
`evidence/P13/regional-functional/20261026T081129.396771Z/report.json` for exact
commands, existing coverage/reuse, 12 native source canaries, four rendered
Chromium/Firefox root/subpath cells, restart/outage proof and retained failures.
Applied CP-001/002/006/009/012/013/018/023/026/027/028/030/031/033.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 26 to 16. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: P04-W06 source admission, complete actual-source QA and compatible admitted releases remain blocked; full regional/national capacity, coverage/coastline/cartography and operator/publication acceptance are unfinished. Bounded streaming/projection/staging and Valhalla/Planetiler/Nominatim jobs are verified.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.

### 27 October2026 — active-pointer compatibility refusal continuation

Read owning plan/checklist/T024/T025 and current release store/manifest/native
checks; actual OG01 lessons and CP-001/002/005/006/018/020/023/033 apply. Existing
release compatibility inventory rejected ten mixed component candidates before
publication. The same helper now also runs with an actual active pointer,
retaining exact component release/hash mismatches and independently unchanged
active SHA/revision and side-effect counts. Synthetic production admission
fence is retained. Release runner gains full actual project Go compile closure
and established two-Go-CPU bounds. Native verification is pending; no source,
India, actual graph/schema admission or package/production result follows.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
The extended native job run `evidence/P04/job-runs/20261027T161043.362224Z/report.json` passes all original checks and actual SIGKILL at acquired, parsed and staged checkpoints while a second candidate remains alive. Each retry retains one interruption, exact source/config/output hashes and unchanged other-candidate/serving bytes. State uses an owned labelled Linux volume and is exported before cleanup. The first host-bind run160613 passed the new assertions but failed original concurrent receipt stability; observed event ordering is retained, and the underlying host-bind locking cause remains unknown. The strict assertion is unchanged. Actual HTTP acquisition from one owned latest URL retains distinct immutable valid/malformed originals; malformed staging refuses with zero rows. Quality161218 passes all original metrics plus equal-count geographic substitution: seven codes cannot hide removed metro geometry and a far-away unreviewed replacement. Explicit decline and source/admission fences remain. These are synthetic engineering procedures, not actual-source or national acceptance.

## 28 October 2026 — national disk preflight implementation and verification selection

Read current OG06plan/checklist/validation, exactP04-W04/W05 dependencies, OG01actual prerequisite lessons and common pitfalls CP001/002/006/008/018/023/033/041. Their required P04-W01/P02-W04 contracts are locally_verified; source/coverage/rights and national/operator gates remain open. Exact reviewed assertion bodies, gap mapping, source baseline, newdistinct6test methods and run selection: `evidence/P04/national-disk-preflight/20261028T113214.314571Z/coverage-runtime-preflight.json`.

Implementation grouped before tests: new Go buildplan arithmetic and maps-build-plan read-only operator command, with a concrete draft national input. The serial storage envelope includes additional source copies, all retained outputs, one peak scratch allocation, prior releases and system reserve; null components remain explicitly unknown. Hash-bound bounded strictJSON and read-only canonical file/directory handles guard actual filesystem observation. No source data is parsed, country job started, directory created by the command, quota reserved or launch authorized. Existing regional limits are unchanged. Newtests cover a distinct whole-plan contract, not duplicate worker-budget/native-inventory assertions. One shared13-gate CI will run after the grouped implementation/test additions, without heavy native/browser reruns; pure new arithmetic/CLI and unchanged regional budget tests run inside that sameCI.

## 28 October 2026 — national disk preflight engineering verified

The new read-only Go planner and operator command pass six distinct arithmetic/
CLI methods in the shared native-free CI campaign. Unknown storage values remain
unknown, all retained outputs and one peak scratch are accounted, and overflow,
strict JSON/hash, canonical/special-file and safe logging boundaries are covered.
The actual command completed in0.94seconds without reading source data or
creating build output. Evidence: `evidence/P04/national-disk-preflight/20261028T113214.314571Z`.

The shared campaign `evidence/P03/ci-runs/20261028T113614.214348Z/report.json`
retains its first failure: the execution summary was14,494,646bytes and exceeded
the unchanged10MB source guard. Its208optional scenario input mirrors exactly
matched the canonical manifests; removing only these redundant summary maps
reduced the file to5,445,821bytes. All full manifest inputs/artifacts, required
work-package mirrors, original results and states remain unchanged. The
historical-preservation tool now preserves an existing optional mirror without
adding one to every scenario. The existing six review-contract methods pass,
including legacy optional-mirror and mismatch refusal. The focused repository
check and contracts/doctor pass; the other12CI gates are reused at their exact
unchanged510-input closure. No full rerun or guard increase was used.

The local disk has about11.2GiB free, below the proposed30GiB basemap preparation
target. All13missing storage measurements, CPU/RAM/quotas/deadlines, exact source/
coverage/terrain admission and national worker implementation remain open.
The executable preflight is planning engineering, not a national worker, source
admission or original scenario completion. Original count stays350/507,157open;
all93Maps scenarios remain unfinished. Java remains unchanged. CP006/008/018/023/
033/041 apply; no whole-unit lessons file is created.

## 28 October2026 — separate national basemap worker preflight

User freed107.6GiB and requested allremaining work; fullIndia first remains objective. Read current plans/checklist/validation, OG01actual lessons, source-selection and exactP04-W04/W05 dependencies. CP001/002/006/008/013/018/023/028/033/041apply. Existing regional ingestion/native limits and source-only gates stay unchanged. New fixed-Planetiler Go local-country worker, exact source/profile/policy review gate, unique output/failure receipts, bounded native logs/CPU/RAM/deadline/files/disk/free reserve and owned cancellation cleanup are grouped before adding tests. Coverage/reuse and selected native/CI risk map are `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-worker-preflight.json`. Source hash is rechecked and primary metadata captured without a country parse. Concrete exact first-attempt review proposal is HumanResponsibility/resources/national-basemap-review-proposal.md; no approval fabricated and no national build started. Results follow after the single shared CI and tiny native success/cancel/quota composition.

## 28 October 2026 — approved bounded country basemap and retained failures

Read OG06 plan/checklist/validation and actual prerequisite evidence; CP-001/002/006/018/023/033/040/041 apply. A separate `internal/nationaltiles` worker pins the existing 1,711,013,503-byte country source, native image/profile/policy/approval hashes, loopback Docker context and measured free space. Regional source/store limits are unchanged. The direct human approved the first inactive attempt, then expressly approved a retry with every omitted unusable display-polygon OSM ID recorded. This does not grant postal/DEM/boundary or production admission.

Retained first strict failure showed polygon checks on unselected ways plus unusable shapes; restricted checks to selected display polygons. The approved omission attempt additionally exposed selected multipolygon GeometryException handling. Corrected it before display emission; seven native variants verify success/cancel/quota, strict invalid-way/relation refusal and exact recorded omissions with valid road/POI retained. A subsequent country run hit a confirmed cgroup OOM while encoding; `memory-peak.txt` reached exactly 4 GiB and the exact owned container emitted OOM/exit137. The worker now bounds direct memory, uses SerialGC, preserves finite native exit diagnostics before owned cleanup, and runs a reduced 1536 MiB heap/one CPU attempt within the original aggregate retry deadline. No native-stage resume, altered source, silent thinning or limit increase is claimed.

All seven current native controls pass in28.309s. Shared13-gate CI passes at `evidence/P03/ci-runs/20261028T134157.408504Z/report.json`. Current attempt/status/commands, approvals, source diagnostics and failed outputs are retained under `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z`. Country build is still running; archive QA, sample geography, rendered preview and complete source/feature acceptance remain unfinished. No original scenario or whole unit is promoted.

### Split native process correction within the same local decision

The reduced1536MiB/oneCPU single-JVM run also hit a confirmed4GiBOOM at zoom14 (`native-exit.json`, cgroup oom_kill1 retained). Its sorted chunks lack native reuse dictionaries/manifest because reuse was disabled, so they are not certified as a resumable checkpoint. No metadata is reconstructed or old failed cache mutated.

The separate `split_encode` policy enables the pinned engine's native featuredb reuse metadata on a fresh input pass. At the first post-process callback, after the engine has completed sorting and saved dictionaries/manifest, the profile seals every chunk/dictionary/manifest, profile and omission ledger hash and exits the preparation JVM successfully. The recipe preserves its partial archive and starts a fresh encoding JVM in the same cgroup/deadline. It verifies every cache hash before and after encoding and retains the cache proof. This releases native read-phase process resources; memory efficacy on country data is still being measured. Source/display policy,4GiB/32GiBwork/8GiBreserve/aggregate90minute deadline do not expand.

All9actual tiny native controls pass; every decoded tile matches ordinary-vs-split in two independently checked source pairs. Details `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-split-design.json`, `national-split-native.json` and `split-native-semantic-equivalence.json`. Current country attempt `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-split-command.json` is running; no completion or source/feature/production acceptance is asserted.

## 28 October 2026 — local country basemap result

The approved single15minute encode-only correction completed from the sealed native cache in259.46s. This supersedes the earlier running and agent-imposed aggregate-deadline descriptions. Direct human confirmation is `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/sqlite-15min-human-confirmation.json`; it does not authorize another retry. Explicit64MiBSQLitecache/tempFILE fixed the observed native-memory failure. Actual peak4GiB, oom0/oom_kill0. Source/profile/cache and omissions retain their original exact hashes. Nine tiny native controls, two ordinary/split decoded-equivalence pairs, two cache-corruption refusals and selected currentGo fixedSQLite native equivalence are preserved; no unchanged country build is repeated.

Archive3,347,718,144bytes, SHA `a9c3c21cc20082ce0fbcf3de91004bfc197bbe8de6859d06edd55e3363d3935a`; every869,854tile decodes,91,448,696encoded feature instances pass,15independent source-ID/name/position canaries match and all1,816omissions are absent. Omission tags/IDs are reviewed, with area magnitude/geographic quality explicitly unknown. Loopback rendered proof `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-final/report.json` passes India/threecities/theme/home after retained viewer/fixture failures. CP001/002/006/007/010/012/013/018/023/026/028/033/041apply. Existing original scenarios and complete geographic/source/national-feature/whole-unit acceptance remain open; Java unchanged. Current candidate/disk plan stores only observed basemap output, with12fullstack operands still unknown. No completion-only lessons due.

### Final TypeScript/shared-gate correction — 28 October 2026

The first grouped CI run retained one TypeScript metadata-spread error: `evidence/P03/ci-runs/20261028T153224.643779Z/report.json`, gate11. All other12gates passed, including full Go race. Replace unknown metadata spread with explicit country/schema metadata. Only countryStyle.ts differs in the531-file source closure (exact count in effective report); affected repository guard/fullwebbuild and required contracts/doctor pass in shared-ci-web-retry. Effective13gate decisions/complete current hashes: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/shared-ci-effective.json`; no unchanged native/race full rerun. Current final rendered journey `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-typed-final/report.json` passes17.353s/29tiles with explicit final home readiness. The preceding viewer restart failed with unclassifiedOSError before commands; retain `country-preview-typed-final-start/report.json`. Both ports were free on inspection; a separate unchanged-source retry succeeds. Do not infer its exact cause. Full source lifecycle: `country-preview-typed-final-retry/report.json`. Existing map/source acceptance counts unchanged.

## 29 October 2026 — separate bounded national routing worker

Read current common pitfalls, OG06/OG14plans/checklists/validation, actual OG01lessons and native/predecessor source. CP001/002/006/008/013/018/023/028/033/040/041apply. Preflight `evidence/P04/national-routing/20261029T003143.088100Z/preflight.json` maps existing worker/recipe/fixture coverage to the new distinct approval namespace, graph manifest and native profile-distance assertions. Reuse the exact pinned Valhalla3.9.1image and installed native help/default config. No countryOSMparse/build was performed; only its SHA256was rechecked.

Implementation reuses one country native supervisor/isolation/quota/deadline/log/cleanup envelope with separate basemap and graph output sealers. Existing regional caps and basemap recipe remain unchanged. New routing policy and fixed native recipe require independent inactive_local_routing_development approval before source access; basemap approvals are explicitly refused. Source/recipe/config/file hashes, actual cgroup peak and finite native exit/OOM/failure receipts remain. Graph output remains native_graph_built_pending_route_qa with production/activationfalse. Unadmitted admin/country-overrides/elevation are disabled, not fabricated. No native-stage resume or national serving/profile/coverage acceptance is claimed.

All9existing actual tiny basemap controls pass in51.48s in native-first. The same initial campaign builds thetiny graph and195mcar/truck/bicycle/pedestrian routes, but parent fails because the new route oracle was erroneously invoked on deliberately failed quota/cancel outputs. Preserve native-first and every output. Correct only fixture placement; native-routing-retry passes all3routing cases plus fourprofile190–201mindependentbounds and existing-output refusal in18.212s. Pure worker/CLI/routing policy/recipe/graph-manifest guards pass in4.499s; `evidence/P03/ci-runs/20261029T004251.909554Z/report.json` passes all13sharedgates. No unchanged India build, browser matrix or full old-proof preservation is repeated for this unmounted builder.

Agent prepares exactreviewable first inactive routing proposal and source/binary/resourcehashes in OG06HumanResponsibility. Separate operator decision is missing; no national routing attempt starts before it is provided. Source rights/geography, national data/feature composition, all93original Maps procedures and whole-unit/production gates remain open. Java source/config/runtime unchanged. No completion-only lesson file is due.


## 29 October 2026 — read-only country graph QA and approved first attempt

Extended the same source/worker unit after reviewing existing routinggraph (regional32MiB/64file limits), tiny native distance proof, owner plans/procedures and common pitfalls CP001/002/006/018/023/028/033/041. The new engineering command scripts/national/verify_routing.py verifies exact build/policy/recipe pins, complete graph-file bytes/hash/inventory and successful native exit before/after a readonly isolated512MiB/oneCPU native service. An independent public-source corpus must cover all4profiles and exact original way IDs, endpoint positions and authored distance bounds. Five distinct pure guard tests pass; four native samples pass in2.649s reusing the already-built832byte tiny graph. Wrong original-way and distance corpora are separately rejected by the actual native path in2.586s/2.568s. No graph or basemap is rebuilt for these checks; no private/source/country/production acceptance is claimed. Full exact-current537CI input hashes remain unchanged; current metadata75plan/recursive execution/contracts/doctor/repository/whitespace gates pass before the operator decision. Preflight/results/source snapshots: evidence/P04/national-routing/20261029T003143.088100Z/routing-qa-development.

Human then approved the concrete first inactive India routing attempt. Decision/approval hashes, exact command, stdout/stderr and runtime checkpoint are retained in evidence/P04/national-routing/20261029T003143.088100Z. The build started at00:55UTC on29October2026 and reached native way parsing. This is one running attempt, not a completed graph or accepted route service. Limits, active8810workspace/8830preview and all93original procedure states remain unchanged. No Java changes or completion-only lessons.


## 29 October 2026 — separate national search builder implementation

Read current OG06/OG15 plan/checklist/procedures, exact tracker and OG01 actual lessons; shared CP001/002/006/013/018/023/028/033/041 apply. Reuse existing regional searchindex/enginejobs lifecycle and the tested country supervisor without raising their limits. Preflight evidence/P04/national-search/20261029T010225.531074Z/preflight.json records unique coverage, serial heavy-job policy and expected runtime. Separate Go search policy/recipe/CLI, explicit search-only approval namespace, native PostgreSQL import/index/freeze/source marker/custom dump and hash sealer are implemented. All working DB/scratch remains in its new output under host-readable group20 for aggregate quota accounting. The fixed capability additions are onlyCHOWN/SETUID/SETGID; source/recipe/rootfs remain read-only and the container has no network/published port. The original source is unchanged; a verified disposable worker copy is removed only after successful dump. A raw native index remains pending independent restore/search/source/relevance/coverage admission.

First model compile failed on an unused encoding/json import; retained evidence/P04/national-search/20261029T010225.531074Z/models-first.json. Removing it yields grouped policy/recipe/snapshot/CLI race methods pass in4.394s, plus integration compilation. Three actual native fixtures (success/quota/native-start cancellation) are implemented but intentionally not executed while the approved India routing job runs. Country search approval/build/serving are absent. Native SQL/startup/permissions/snapshot semantics still require those deferred native checks; no complete or production claim. All93original procedures and350/507scoped count remain unchanged; Java unchanged.


## 29 October 2026 — first country graph result and serial search native proof

The approved country attempt finished failed after1195.614s:4,893initial tiles/19,386,624nodes/48,571,048directededges were written, then enhancement segfaulted, nativeexit139. Cgrouppeak4GiB,101,978max events, zerooom/oom_kill. Exact instruction/root cause and any relationship to cap pressure remain unknown; no automatic native retry/resume or accepted graph exists. The native fixedimage lacks a debugger, and core dumps were disabled. Read-only size inventory finds no empty/short/link graph files; it does not establish complete native graph validity. Preserve all failed data and warning lineage. Actual full-source read-only sample preparation and a distinct pinned-format edge-target inspection are bounded diagnostics; independent geometry/access/coverage/production requirements remain unchanged. Detailed outcome: evidence/P04/national-routing/20261029T003143.088100Z/country-first-outcome.json.

Serial tiny native search first run evidence/P04/national-search-native/20261029T011620.487295Z/report.json retains a parent failure at an over-small16MiBrestore fixture bound, while worker import/seal,quota and actualimport-log cancellation passed. The two-source-row dump is18,109,542bytes, cgrouppeak382,611,456bytes, import27s; successful physical DB scratch is removed after native pg_restore-list and SHA verification, failed scratch stays. Restore guard now reuses existing regional256MiBsnapshotbound plus exact independent synthetic-source SHA and <=4rows, preventing a country input. No production worker budget changed. First selective restore lacked group20 at its dropped-capability root entry; the next revealed a reverse-POI-only test assumption and cross-UID signal denial. Preserve each native report and publicfixture response. The exact original line9001 and cafe1 both touch the authored point; P11W03 contract allows a nearby source feature and never certifies a reverse address. A finite two-feature source/name/coordinate oracle retains that requirement. Signal the process as its actualPGowner rather than addingKILLcapability. Final read-only restore evidence/P04/national-search-native/20261029T011853.842890Z/report.json passes in10.023s, distinct database systemID, original source/snapshot unchanged, node1forward/way9001reverse and actualquery-rolewrite denial. No import repeated during the selective corrections. Separate country search admission/resource proposal, original-source relevance, all93original procedures and production remain open.


## 29 October 2026 — bounded diagnosis and experimental native stage isolation

Preserve the original country enhancement139failure and all17.375GiBlogical output. Pinned primary3.9.1source was inspected: it supports end=build/start=enhance and writes/reads the required OSMData dictionaries only at the earlier stopping boundary. The original failed monolithic attempt has no certified resumable dictionary state and is never resumed or modified. Separate-process preparation/enhancement withoneCPUis implemented behind an explicit optional policy field. This is a pressure/state hypothesis, not a confirmed native crash fix. Scoped models/CLIs pass in5.106s; only the new split_successnativecase runs in11.305s and allgraphfileSHAs/manifestmatch the original tiny ordinary graph exactly, with four195mprofile routes still within independently authored190–201mbounds. Newrecipe/binary/policy/resources and concrete31GiBwork/8GiBreserve/90minproposal are prepared; retrydecision is missing and no countryretry starts. Currentfull13CIis running once after source/testimplementation freeze.

Read-only failedgraph diagnosis checks all4893headers/files,48,571,048directededge targets and19,386,624node edge/adminreferences; zeroinvalidreferences found in23.070s. It checks a particular dereference hypothesis and byteidentity, not full native semantics or the faultinginstruction. First target-only19.455sreport remains distinct. Four pure layout/reference tests use independent bitfields plus the existing832bytenative fixture; no graph reconstructed.

Source-only oracle attempt1hit250000retained-nodebound after116.040s. Reducing public samplewindowskeptthebound but attempt2exceeded240swall+5sgrace, without completing a corpus. Bothfailuresremain, with no nationalQApass. Sourceengineer now emits bounded atomic public progress and stops onceall4road/searchwindowsaresatisfied, still recheckingexactoriginalsourcehash andfileidentity. Twelve source/output/binarymodels pass in0.199s; thisfuturecodewasnotusedto relabelthefailednationalpasses. A later fullsource sample attempt needs a new recorded runtimepreflight/grace and remains sample-only.

Searchparentcancellation adds a distinct actualSIGTERMproof after nativeimportlogbarrier: exit130/interrupted, no newcontainersremain and every pre-existingcontainerID remains,9.821s. The runnerreconcilesonlyexactnewfixturepinswhenGo exitsbeforedefers; faileddataremain. ThisextendsRunSearchcontextcancellation ratherthanduplicatingit. Current evidence evidence/P04/national-search/20261029T010225.531074Z/parent-cancellation.json. Wholeunit/original93/productiongates remainunfinished; no completion-onlylessons or Java changes.


Final grouped shared CI `evidence/P03/ci-runs/20261029T012944.902160Z/report.json` passes all13gates; allcurrent542recordedinputhashesmatch. Retain selective actual tiny CLI telemetry failure/canonicalfixture-path retry (`stage-isolation-development/source-telemetry-models.json` and `source-telemetry-canonical-retry.json`); no product symlinkguard relaxed. The corrected originalsource sampler now has a fresh read-only600swall/30scleanupgrace preflight based on the observed240stimeout, oneparserworker andunchanged250000nodebound. Its result remains pending; no failed pass is promoted. Country native retry decision remains pending.


Source-sampler progress correction has an explicit source-only600second/oneparserworker/250000retained-node preflight at `evidence/P04/national-routing/20261029T003143.088100Z/source-oracle-progress-correction/preflight.json`. This replaces no native build approval and no earlier failed result. Exact source code/lock snapshots and raw command output remain beside it. The correction records progress and early termination; it does not claim a complete source scan from a satisfied sample corpus.


## 29 October 2026 — original-source sample lookup correction completed

The600second source callback pass reached240,434,517nodes before ways, then cancelled with finiteCANCELLED_OR_DEADLINE after605.774s; it retained atomic progress and partialpublicpointobservations. Preserve this additionalfailure. Code-owned native ID filters replace callbacks across every original node: four sealed-MVT tile lookups select only96candidateoriginalwayIDs, and independent raw PBF waytags/references plus789originalnodepositions create16public routingcases in19.546s, peak497,975,296bytes. Every expectedcoordinate/tag/distance/wayID is checked against originalPBF, not display/nativegraph geometry. Candidates selectedfromdisplay cannot detectdisplayomissions or establish geographic completeness; actualroutegraph andcanonicaldata are never derivedfromtiles. Preflight/twoindependent nativefiltermodelcases/current14methodpass:evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples. OriginalsourceSHA verifiedbefore/after; completecorpus/hashandoriginalexcerptsretained. No country graph/indexQAoradmission has passed.

For search, reuse15alreadyrecordedexactoriginalOSMpoint/name/positioncanaries, includingDelhi/Mumbai/Kolkata/Chennai. Their recordedsourcecanaryhash andall16priorQAinputhashes match; no PBF/display reparse. First reusecheck wronglyexpectedgenericpassedstatus; retained actualpassed_native_archive_semanticsstatusandcorrected metadata-onlyretry. This is a sourceexpectationpool, not an actualNominatimresult/relevance/reverseaddresspass. evidence/P04/national-search/20261029T010225.531074Z/reused-public-source-canaries/report.json. Current sharedGo/web13CIinputs remain unchanged; source engineeringextension runs itsaffected14methods without repeatingnativeworkers/browsers. Retryoperator decision stillmissing.


The final current-metadata check refused `scenario_coverage_report_source_hashes_current` after checkpoint metadata changed. Retain `indexed-source-samples/final-integrity/0.stdout` and first-failure.json. Rebuild only the derived scenario coverage index before the selective plan/guard/whitespace retry, following CP007; original scenarios/acceptance documents remain unchanged. No application/native regression is repeated for this metadata dependency.


## 29 October 2026 — directly approved country routing retry execution

Human directly approved the reviewed experimental retry: “I approve, try it, let me know the reseults”. Exact decision/UTC/source/policy/recipe/executable hashes and resource observations are retained in `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/operator-decision.json` and command/stdout/stderr beside it. Before launch, all binary/recipe/policy/currentowningsourcehashes matched,39.67GiBfreeand8,319,504,384DockerRAMbytes were observed, no othercountrybuilderwasrunning, bothmaps returned200 andthenewoutputdidnotexist. The same single4GiB/1CPU/31GiBmonitoredoutput/8GiBreserve/5400secondattempt began02:07UTCat `.tools/national/india-routing/20261029T-stage-isolated-attempt`. It uses native end=build/start=enhance inonecgroup/shareddeadline. Preserve the originalfailed139graph; no serving activation or production permission is inferred.

Reuse current13sharedCIgates,14sourceQAmodels, tiny11.305s split graph byteequivalence and existing16original-source routecases; source/recipe/executableinputs areunchanged. No baselinebuild/browser/nativefixture repeats. Read-only postbuildQA plan `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/post-build-qa-plan.json` verifies everyoutputgraphfile/pin before/after the existing16nativepublicsamples under512MiB/oneCPU. This is a four-city samplecheck, not complete India legality/coverage acceptance. Actual liveBengaluru269mroute remainsHTTP200 whilecountryworkruns; receipt `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/regional-live-baseline.json`. Common CP001/002/006/008/013/018/023/028/033/040/041 prevention retained. No completion-onlylesson is due.


## 29 October 2026 — approved country routing retry succeeded

The directly approved fresh split-process, single-worker attempt completed in 1,674.830 seconds under the reviewed 4 GiB / 1 CPU / 31 GiB monitored output / 8 GiB reserve / 90 minute limits. Native preparation took 1,227 seconds; fresh enhancement completed in 154 seconds, and the second native process finished enhancement/hierarchy/shortcuts/restrictions/validation/cleanup in 438 seconds. Native exit was zero, with zero OOM/oom_kill events; cgroup peak reached 4 GiB and max events were 145,652. The combined workaround succeeded in this attempt; the exact original crash cause remains unknown.

Output `.tools/national/india-routing/20261029T-stage-isolated-attempt` contains 5,595 graph files totaling 5,001,124,008 bytes, sorted manifest SHA-256 `cf26d427562112a1bf056ecf7ba5c5608c2848f6528d2881cd0ff9d5da07aa95`. The worker reverified the original 1,711,013,503-byte source and recipe before sealing. Complete graph/policy/recipe/file inventory hashes passed before and after an isolated 512 MiB / one CPU native QA session. All 16 short public-source route cases passed across Chennai, Delhi, Kolkata and Mumbai with auto, bicycle, pedestrian and truck. Actual distances were respectively 42, 63, 62 and 39 metres on the exact independently checked original way IDs. QA took 12.191 seconds; native QA memory peak was 420,589,568 bytes. Candidate selection bias and lack of complete India legality/long-distance/island/coverage acceptance remain explicit.

First failed output is preserved. Both map roots still return HTTP 200; the existing pinned regional route still returns 269 metres, and the workspace pin is unchanged. Owned build/QA containers are gone. Successful native temporary build data was cleaned by the engine; no failed evidence or other project data was deleted. Remaining source warnings include time-condition parsing, 33 ferry connections, and absent timezone/elevation/transit inputs. Admin/country overrides were excluded by the approved recipe, so no complete road-law/ETA or production claim is made. The built country graph remains inactive and workspace directions remain Bengaluru. No original scenario checkbox or acceptance count is promoted.

Exact command/decision/exit/resources, native logs, before/after pins and results are retained in `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/`. Reuse current 13 CI gates and 14 source engineering models at unchanged source hashes; no source/product code changed during this operator attempt. Final metadata/recorded-evidence checks follow after this outcome checkpoint. Whole-unit completion and lessons remain unfinished.


Final verification preflight: evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/final-record-checks/preflight.json. Source/product code is unchanged; verify the 542 CI inputs, 35 owning source pins and 14-model input closure, then reuse their passing reports. Run derived coverage before plan validation (CP007), full recursive recorded-evidence integrity (~150 seconds), contract/doctor/repository/whitespace checks. No repeated country build, source scan, native fixture or browser suite is needed. Check original accepted projections and all ledger rows remain unchanged; scope/counts remain as before.


Final record checks passed: evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/final-record-checks/report.json. All 542 shared CI inputs, 35 owning source hashes and the 14-model input closure match; original accepted projections and all ledger rows/counts are unchanged. Recursive accepted-evidence integrity passed in 82.844 seconds; coverage, plan, contracts, doctor, repository and whitespace gates passed. The retained reuse-wrapper schema failure was corrected to check the existing status receipt (CP-013), without rerunning native/product tests. Trial result remains an inactive graph with 16 passing short samples; full India serving/quality and original 93 procedures remain open.


## 29 October 2026: national search next-priority preparation

The human requested completion of nationwide core search next. Owning preflight: `evidence/P04/national-search/20261029T050741.556393Z/preflight.json`. Applicable CP-001/002/006/007/009/018/023/028/033/041: preserve original native/failed proofs, bind actual source identities rather than tile/centroid output, inspect canonical file roles before reading, and keep the country import gated. The existing builder/full recipe, tiny native import/quota/cancel and new-cluster query-role checks are reused by exact hashes. New implementation adds a read-only Go CLI resource/source preflight and a separate original-source native QA command; no country import, serving pointer or UI capability is activated. New assertions extend the existing Go policy/CLI suites; Python adds a distinct source-result identity oracle. One shared CI follows grouped implementation/model verification. Current8country-routing browser cells are reused because no browser/HTTP serving behavior changed. Default32GiBwork+8GiBreserve cannot fit the observed28GiBfree; a separate19GiBcurrent-disk policy is a bounded candidate, not a measured national capacity or approval.

Grouped results:19national Python models and affected Go race packages pass; all13sharedCI gates pass at `evidence/P03/ci-runs/20261029T051426.495649Z/report.json` with 554current input hashes independently rechecked. Both actual preflights rehashed the1,711,013,503byte original and exact recipe. Default32GiBwork+8GiBreserve is short; the19GiBwork+8GiBreserve candidate has no technical preflight blockers. The original policy is unchanged. First new Go fixture failed the existing output-parent overlap guard; inputs/outputs were separated without weakening it. A host-Python inventory then lacked osmium; the selective retry reused `.tools/pyosmium/bin/python` and its pinned parser without installation, rerunning only the failed/unexecuted stages. Native execution/recipe fixture hashes remain unchanged. No country import/restore/serving/PIN completeness or original scenario completion is claimed. Exact pending command, source/native QA tool and operator proposal: `evidence/P04/national-search/20261029T050741.556393Z`.


29October2026 measured continuation: The human approved the19GiBcountry search attempt; it stoppedafter609seconds withJOB_DISK_QUOTA duringnodeimport, beforeindex/snapshot, withnoobservedOOMkill. The human then explicitly approved retirement ofonlyits19.1GiBnonresumablework andone32GiB/4GiBRAM/2CPU/8GiBreserve/90min retryconditionalon40GiBfree. All1,417scratchfiles were hash-audited before that exact retirement; originalsource/logs/failure/exit/approval/pins remain. Read-only AppleVMcachedhandles initially retaineddiskallocation, withnorunningownedbuilderormount. Explicitlyapprovedone-timeDockerrestart thenrestoredall7existingMapscontainers, verifiedsamepin/routewalk,regionalsearch/previewandfreedabout45GiB. The fresh40GiBgatepassed andtheone32GiBretryisrunning. No furtherimport/retry/resourceexpansion orproduction/countrysearchactivationisinferred. Currentauthoritativeprogress: `evidence/P04/national-search/20261029T050741.556393Z/current-summary.json`. No unchanged heavybrowser/native/CIsuite is repeated duringtheimport.


## 29 October 2026 — inactive country-search serving preparation and measured import stop

Applicable CP-001/002/006/007/009/018/023/027/028/041 and coverage review: `evidence/P04/national-search/20261029T050741.556393Z/country-search-serving-preflight.json`. A new Go read-only adapter binds sealed build/dump/recipe/native proof, an independently restored database/source marker and original-source QA before and after queries. Native geometry retains typed OSM identity; a way/relation representative point cannot become a canonical route endpoint. The optional loopback-only composition leaves Bengaluru search unchanged unless a verified country provider is explicitly configured. OSM postcode observations have a separate local response and incomplete-coverage disclosure; they never masquerade as official postal-directory entries or boundaries. Existing nearby POI ownership remains regional. No provider is activated.

The existing country/configuration/discovery suites are extended rather than duplicated. New adapter models cover the distinct source/system/read-only-role fence, native outage, immutable file roles, centroid refusal and safe finite diagnostics. First web compilation rejected the invalid attempt to reuse a PostalCode source-kind enum for OSM observations; its logs are retained. The corrected response is separate from PostalCode, and the grouped affected Go race, Node and web-build retry passes: `serving-models-contract-retry.json` beside the preflight. Synthetic models do not prove a native national index. The actual approved32GiBimport stopped with JOB_DISK_QUOTA after2256seconds while clustering place, before an index/snapshot. Native was still running before supervised cleanup; its captured exit0 is not successful completion. About32.05GiBlogical failed output is retained, with no further retry or deletion authorized. Original input and all7existing containers remain.

Serial required verification preflight: `post-import-regression-preflight.json`, expected about300seconds for the existing8root/subpath Chromium/Firefox journeys and13sharedCIgates. Exact-user private-destination refusal/unchanged stops and explicit public-road success extend the existing country journey. Unchanged native import/restore fixtures and16source route samples are reused by exact hashes. Final historical preservation and metadata/contract integrity follow grouped source verification; no original scenario pass or whole-unit completion is inferred.


## 29 October 2026 — grouped source and rendered verification passed

Current source verification:8/8root/subpath Chromium/Firefox cases pass at `evidence/P13/regional-functional/20261029T070724.067619Z/report.json`;13/13sharedCIgates pass at `evidence/P03/ci-runs/20261029T071011.437916Z/report.json` with 558source hashes. Exact requested private-road destination is refused with the clear access message, requested inputs stay unchanged, and the explicitly chosen public destination renders a source-guarded route. Existing interstate, country/regional switching, postal/regional search and both URL bases remain covered. Retain the initial forwarding timeout, sandbox process/browser refusals and selective retries separately. No product deadline/assertion/source-access guard was relaxed. The optional country-search adapter stays inactive because no usable native index exists. Both full-country import quota failures remain; original350/507scoped acceptance and all93Maps procedures are unchanged. Final exact-history and plan/execution/contract/guard checks: `evidence/P04/national-search/20261029T050741.556393Z/final-current-checks/report.json` (pending at record creation).


## 29 October 2026 — resume the 93 Maps procedures

User requested continuation and completion. Preflight/coverage mapping: `evidence/acceptance/maps93/20261029T102726.387626Z/preflight.json`. Read owning plan/checklist/validation, exact P04/P11 prerequisites, completed OG01 lessons, selected source roles and current source. Applicable CP-001/002/006/007/018/023/033/041. Group compact place-source inventory and a separate original PIN-directory adapter before shared verification; existing national basemap/routing and all first failures remain. Actual country source/build admission, original procedure completeness, Java and deployment gates stay explicit. No new national native import starts from the prior exhausted approvals.

Grouped source/model checkpoint: `evidence/acceptance/maps93/20261029T102726.387626Z`. The selected original CSV reuses `ingestion.VisitPostalDirectory`/`PostalOfficeFromRow` rather than a second column parser;165,627distinct rows/19,586PINs are retained. Exactly230invalid coordinate pairs are absent from the read model, with original source row IDs and unknown status preserved; no active-office or polygon claim. The approved compact source pass writes311,001original named nodes/38,113,875bytes and exactly matches prior inventory SHA e89116eb59d47827b4b44f866e3baddba35b3b250c4845e61568b65ee60dad45. Actual read QA passes20original city-ID/name/point cases in1.392s,127,004,920-byte heap. First canonical-temp fixture failures and ten literal punctuation-name refusals remain separate; names are retained and punctuation-only labels get no invented text tokens. Focused adapters/startup and30existing browser models pass. Isolated root/subpath Chromium/Firefox verification follows; no serving or original procedure promotion yet.

Final local result: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. Full12case matrix `evidence/P13/regional-functional/20261029T105038.662053Z/report.json` passed at its retained source closure; after the JSX-only PIN source-label correction, four affected current cells pass at `evidence/P13/regional-functional/20261029T105849.164310Z/report.json`. The current actual binary matches the verified candidate exactly; index.html and every referenced candidate asset match, while19older unreferenced web assets remain retained separately. Active HTTP verifies20original city ID/name/points plus independent110001/560001source-office rows, unknown status/missing geometry, negative queries, regional Canara search and stable pin. Actual local switch: `evidence/P13/regional-lifecycle/20261029T110020.952427Z/report.json`. No source/whole-unit/original procedure is promoted;350/507scoped passes and all93Maps obligations remain.


## 29 October 2026 — selected original boundary range index preflight

Read this owner plan/checklist/validation, selected-source registry/reuse rules and completed OG01 lessons before edits. Coverage mapping: `evidence/P07/postal-geometry/20261029T111556.295407Z/preflight.json`; CP-001/002/006/007/018/023/033/041 apply. Reuse full19,312PIN source inventory and exact geometry hashes; new bounded streaming offset metadata is needed only because the retained index has no random-read offsets. Tiny independent point/ring/duplicate/CRS/cancellation/source-change checks precede any actual source inventory. No held source, alternate parse, topology repair, country index preparation, admission or serving change is yet authorized by the compact place decision.


## Selected original geometry locally active — 29 October 2026

Exact source/decision/results: `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`. The approved5,594,865-byte range index matches all19,312prior geometry hashes and all3,340,177coordinates; runtime direct reads pass9independent geographic source PINs. Source-original bytes are not copied, repaired, simplified or admitted. Current8rendered Chromium/Firefox root/subpath postal/common-pin journeys pass exact110001geometry hash, visible boundary pixels/style reconstruction, office/source roles and ordinary regional search/route/recovery. Native source/CLI/range/release/read-failure tests and14sharedCIpass, with focused standalone cancellation/native-test updates recorded separately. The active binary and every referenced web asset match the verified isolated candidate exactly; liveHTTP20cityqueries plus110001/560001original geometry/office oracles and stable pin pass. Point lookup is still regional; adjacency is incomplete; >20,000vertices/1MiB refusal stays. No full original scenario is promoted by this component; current351/507scoped counts/92Maps remain after separate P06-T019 closure.


Documentation-only final guard correction: the75-check plan rejected an unrelated security-scenario ID in this owner’s progress note. Replace only that cross-owner ID with the descriptive malformed-filter procedure label; original owned procedures/counts/results remain unchanged. Exact first failure/source snapshots and selective metadata retry: `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/final-checks`. CP-007 prevention is updated; no product/browser/native rerun is needed for this wording correction.


### 2 November 2026 — India omitted-content investigation

User asked to fix remembered country-build errors/skipped content. Reconciled all1816retainedsuccessfulledgerIDs against exact archiveQA/source-tag evidence, without reparsing national PBF or rerunning869854tileQA. Existing source/profile/ledger bytes snapshotted at `evidence/P04/india-omission-investigation/20261102T080019.585396Z`.1264omittedfeatureshave only administrative/postalboundary output requirements by the current profile's tags. Read-onlyJava source reveals early polygon validation includes boundary-only selection and the outer catch suppresses the entire feature before independentlineemission. Actual native recoverability remains unknown. Prior basemapOOM and routingenhancefailure have later successful workaround evidence; national search32GiBquota failure is distinct and still unfinished.

Reviewed existing native success/quarantine/invalid building/brokenrelation tests and strictledger/archiveguards. Three new self-authored tiny fixture inputs isolate boundary-only, boundary+building and buildingcontrol representations with independent exact coordinate/self-crossing oracles. Fixture validation passes; no Java/native profile run or repaired country output is claimed. Java ownership requires JAVA-COUNTRY-01 handoff; source admission stays parked and no long run started. CP001/002/006/013/018/023/033 apply. Do not turn a full-feature exclusion into allowed partial rendering without versioned representation-specific evidence and actualnativeproof. Counts unchanged; no whole-unit completion or lessons file.


### 2 November 2026 — authorised map-profile repair, identity-only Java boundary

The user clarified that only IdentityService/ApiGateway/shared authentication code/services remain with the other agent. Unrelated Java map-building code and tests are authorised here. Amendment18 and AGENTS.md now state that boundary. Source reviews remain parked; sustained load/soak/capacity validation remains deferred. Exact preflight, before-byte snapshots and current results: `evidence/P04/india-display-repair/20261102T082046.173078Z`.

Reused nativePBF/TestNativeLocalCountryRecipeAndOwnedCleanup, current Go rejection-ledger guard and actual archive decoder. Added only the missing boundary-only, strict mixed boundary/building, quarantined mixed, broken boundary relation and split mixed variants. The first actual boundary-only native run failed with UnsupportedPolygon under profile4. Profile5 validates filled area only for filled/area-derived output, independently validates boundary line geometry, and explicitly records per-layer omissions while preserving strict rejection. No snapping, make-valid, invented closure or boundary-policy change. Valid source IDs, order, buffers/zoom and geometry budgets remain; unexpected failures stay fatal. Safe profile diagnostics carry generatedrun_id, operation/stage, elapsed time and finite cause/counts without source tags/geometry/raw exceptions.

Legacy omissions still exclude an entire source feature. Version2 requires exact schema/cause/typedID, nonempty sorted known rejected_layers, sorted disjoint preserved_layers, unique IDs and existing row/count/byte limits. Go and JS refuse missing/null/overlapping/unknown/duplicate/overflow variants. Actual native building rejection preserves only boundaries; broken relation preserves none. ArchiveQA requires declared allowed layers and keeps all legacy/global exclusions. Independent ordered line coordinates are checked to the existing one-MVT-quantum bound. Two deliberate altered-ledger checks against the actual tiny native archive correctly refuse legacy-global and undeclared boundary emission; failed outputs remain failed.

All14nativevariants pass in100.758s under unchanged2GiB/768MiBheap/1CPU/120spercase caps, with exact-owned cleanup. All9successfularchives pass complete decoded source/point/ordered-line QA. TwoJSledgercontracts and affected Go race package pass. SharedCI is explicit composite: original first9gates pass; racecommand reaches existing120scap with71terminaltestpackages; bounded continuation completes3moretestpackages and20default-tagno-testpackages, then4remaininggates pass. No tests failed in that first race attempt. A recorder first incorrectly required pass for no-test packages; independent current Go-list inventory establishes74terminalpassingtestpackages and20no-testpackages. Preserve both failed receipts; no fresh fullCIclaim. All14gates are supported under exact current input hashes. Unqualifiedgofmt was unavailable; used the existing pinned SDK formatter, without toolchain changes.

Forty-four canonical proofs now reference exact authenticated before bytes;465oldmanifests are frozen. Historical commands, results, source scopes and original statuses stay unchanged; current repaired-native evidence is separate. One final integrity audit follows grouped record changes. Applicable preventionCP001/002/006/007/013/018/023/033. No whole-unit completion or lessons file.

The former1816omissions remain in the existing country archive until a separately measured inactive rebuild/QA succeeds. The1264boundary-only tagged candidates are not a verified recovery count; incomplete source relations may still be unavailable. Current free disk is about15GiB, below the prior32GiBwork+8GiBreserve envelope. No country rebuild, source admission, identity/gateway modification or original procedure promotion follows. Counts remain396/507scopedpasses,57/168deliverycomplete,47Mapsunfinished;production_ready=false.


Final verification correction: the broad unchanged reorganisation mutation runner was unnecessary for this ownership/record update and timed out during full evidence-copy setup, before any guard case. Its5.54GB/91431file duplicate temporary tree was identified by exact current tracker/README/state hashes, own UID/name and incomplete pre-mutation layout, then removed; observed free space recovered from10.73to16.51GB. Original evidence and all source uploads remain. Scoped75planchecks already pass; do not rerun that full guard campaign or claim it passed. The first final wrapper also had a parse-time whitespace error before commands; source/fixture failure receipts remain distinct. Required remaining checks and one full recorded-evidence integrity audit continue separately at `evidence/P04/india-display-repair/20261102T082046.173078Z`. CP018recurrence updated.


Final scoped closeout: all44affectedcanonicalproofclosures pass the complete declared-input/artifact audit as40prior+4correctedplan-artifact results;421othercanonicalmanifestbytesmatchbefore. Full465recursiveexecutionaudit exceeded120s, so no currentglobalpassisclaimed. The responsibility-pathscan found five historical identityreceipts whose39–47otherdrifts predate thisrepair; a proposedmetadatarebindwasrejected, itscandidate/failuresretained and everycanonicalidentitymanifest/mirror restoredexactly. No identitysource/configuration/service/test was changed or claimedcurrent. Current code/profile/fixture/native/archive/sharedproof and originalstatuses/dependencyedges are independently checked in `evidence/P04/india-display-repair/20261102T082046.173078Z/final-metadata-checks.json`. The deferredcountryrebuildpacket is prepared and remains blockedbycurrentresourceeligibility; source-review/long-validation instructions are retained. No acceptance delta.
