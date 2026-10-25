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
