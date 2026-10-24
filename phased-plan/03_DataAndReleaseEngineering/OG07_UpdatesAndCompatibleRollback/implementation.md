# OG07 implementation record

## P13-W03 public search adapter — 23 October 2026

State: bounded native adapter verified, independent of the active P10-W04 chat.
Read current OG07 plan/checklist/validation, P13-W01/P09-W01/P06-W06 exact
dependencies and OG07/OG14/OG27 prerequisite observations; read OG15's actual
native-index/restore and discovery observations, completed OG01 lessons, current
tracker/progress, common pitfalls and mandatory automation preflight. Applicable
IDs: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-017, CP-018.
No whole-unit lessons are due. Source/corpus/language, identity and supplemental
scope remain deferred. No new human resource is needed for this tiny fixture.

### Coverage and runtime preflight

Reviewed existing discovery handler/query/native/policy tests, searchindex
index/native guards, releasepool tests and releasetiles adapter/native runner.
Reuse the existing release-specific discovery Store, native marker/canary/dump
verification, public projection, query/language/cursor validation and pool
admission/window/drain/privacy semantics. Do not duplicate their implementations.

| Assertion | Existing owner and missing composition | Decision |
| --- | --- | --- |
| Search/POI descriptors bind sealed native index and exact database read model | searchindex verifies dump; discovery pins release/index; pool checks abstract references | Add a bounded read-model fingerprint method and distinct adapter integration case |
| Actual forward/reverse/detail/POI bytes remain pinned across whole-set switch | Existing discovery native journey has no releasepool; pool uses synthetic search | One new real-service switch journey at root/subpath; share native restore and database setup |
| Wrong descriptor/dependency/payload/read model/native marker refuses warm or serving | Existing validators own individual faults | Adapter fault table with owned mutations/restoration; reuse validators |
| Private paths/queries, credentials, cursor crossing, cancellation/close and revocation remain refused | Existing pool and discovery tests own individual contracts | Extend same adapter journey with boundary checks; retain existing ordinary regressions |
| Actual process/DB restart keeps exact binding and old/new result identity | Searchindex owns native restore/restart; discovery owns immutable source projection | Separate recovery invocation over the same owned database and retained expected bindings |

Selection: new adapter native integration/recovery; ordinary discovery,
searchindex, releasepool and releases race methods; vet and integration compile
for the affected packages; required contracts and plan/doc/source-preservation
checks. No web source, rendered user journey, SQL migration or product route
changes: no new browser matrix/full repository suite is selected. Full original
scenarios and product/source/India/operator/device/production gates stay open.

Reuse one exact-byte retained 16.9 MB tiny sealed discovery index and acquired
source after verifying recorded hashes and builder/config provenance. Restore
into one network-disabled, pinned Nominatim container with bounded CPU/memory;
create two read models with explicitly different supported coverage. Reuse setup
and immutable artifacts; isolate each mutable fault. No new national import.
Audit exact prerequisite manifests and record concurrent drift separately from
the narrower current dependencies used here. Do not refresh canonical proofs or
the shared next-action tracker while another chat owns their closeout.

Estimated native restore/test/restart and selected race checks: 2–5 minutes,
based on retained tiny discovery runs of about 45 seconds; this is an estimate,
not a measured speedup. Implementation/evidence work is additional. Record all
commands, hashes, first failures, actual timing and scope before verification.

### Observed attempts and final verification

The [first attempt](../../../evidence/P13/search-adapter-runs/20261023T114427.314832Z/report.json)
stopped before native tests because the old dispatch report's whole `go.mod` and
`go.sum` differed. The historical byte-matched module snapshots show only the
road bridge's protobuf addition. The runner now retains both full module versions
and their exact delta, verifies every other native builder/source/config byte,
and checks the actual index-builder module closure excludes protobuf. No prior
acceptance is relabelled or inferred from matching names. This is CP-006.

The [initial complete run](../../../evidence/P13/search-adapter-runs/20261023T114523.668717Z/report.json)
passed in 54.092 seconds with its earlier fingerprint/probe scope. Review extended
the existing fingerprint test to very fine geometry changes, then changed the
format to explicit complete feature EWKB so binary identity does not depend on
geometry-to-JSON display precision. The fine-coordinate assertion also passed
with the earlier format; no observed coordinate collision is claimed.

That [review run](../../../evidence/P13/search-adapter-runs/20261023T114748.791624Z/report.json)
failed in the subpath malformed-query case: HTTP 503 arrived before expected
422 because the adapter probed native readiness around the existing handler.
The underlying native unavailability cause is unconfirmed. The correction keeps
database binding checks before/after dispatch, preserves unsuccessful owning
handler statuses, and requires a complete current native probe before every
successful response. Forward/reverse retain their own pre-query native probe.
The existing fault test now sets a genuinely wrong native marker and separately
asserts valid search/detail unavailable and malformed-query 400/422. This is
CP-020; it does not relax successful native verification or change timeouts.

The [corrected run](../../../evidence/P13/search-adapter-runs/20261023T115054.485855Z/report.json)
passes the binary fingerprint and full adapter/restart inventory in 44.289 seconds,
plus all 25 selected ordinary race methods, integration compilation and vet.
The [final run](../../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json)
adds the explicit simultaneous native-outage/validation assertions to that same
fault test and passes **both native methods / 16 parent/subtest events** in
**35.758 seconds**, with zero retries/skips/failures. Root and `/maps-service/`
keep old forward/reverse/detail/POI results through a switch to a second actual
database read model with changed supported coverage. Cross-release cursors,
private/unknown paths, caller-controlled native options, descriptor/dependency/
payload/index/read-model faults, close/cancellation and admission refusal pass.
All 999/1000/1001-row and 1 MiB minus/exact/plus-one feature-row budgets pass,
along with coverage and very fine feature-coordinate identity checks.

An independent native binary invocation after actual database/process restart
verifies **two exact read-model bindings and seven exact response-body hashes**.
Both read models use the same restored actual Nominatim snapshot and different
supported coverage; this is not simultaneous serving of distinct native indexes.
All source/fixture hashes, actual pinned engine/database versions, resource caps,
native-log privacy and exact-ID/label owned-container cleanup are retained.

The final run reuses the preceding **25 ordinary race methods**, with zero repeat
executions, only after verifying the complete unchanged four-package dependency
input map, exact command and all retained artifacts. Only the new adapter test
and runner changed; new native integration/recovery, vet and compile run fresh.
Native tests are Linux CGO-disabled integration binaries; the ordinary race
inventory is separately labelled. The different run durations are not an
equal-workload speedup measurement.

The [independent scoped proof](../../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/manifest.json)
does not replace canonical P13-W03 acceptance. The initial
[six-manifest prerequisite audit](../../../evidence/P03/prerequisite-audits/20261023T113758.859948Z/report.json)
retains P13-W01/P09-W01 route/web drift separately; P06-W06 and all three selected
P11 manifests passed their declared-byte checks then. Every existing prerequisite
input actually shared by this new backend matches its immutable manifest copy.
The new Binding file was absent from older closures and is tested fresh here.
No full canonical or whole-product acceptance is inferred from these overlaps.

Host contract and reusable command:
[RELEASE-SEARCH-ADAPTER.md](../../../docs/development/RELEASE-SEARCH-ADAPTER.md).
No application router, web source, installed migration, source original, active
release or shared execution tracker is changed by this slice. Original/full
scenario outcomes stay open. Main-product/browser composition, native namespace/
transport hosting for distinct indexes, distributed retention/reconstruction,
actual source/India/operator/device/production acceptance remain open. No new
human upload or completion-only unit lessons are due.

### Closeout gates and concurrent limitations

The [retained closeout](../../../evidence/P13/search-adapter-closeout/20261023T115643.593212Z/report.json)
passes all 16 contract cases, contract consistency, 75 plan/document checks,
doctor and the final independent adapter proof's full declared-byte integrity
audit. The shared execution validator remains failed on existing route/web
input hashes while P10-W04 is active. Its raw result and exact changed-path
inventory are retained; those are outside this additive backend's source
closure. No global execution pass, proof refresh or original-scenario advancement
is claimed. Source originals, scenario statuses and recorded active resources
are checked separately at this closeout boundary.

Disk was 94% used with about 28 GiB available. The required on-demand cleanup
audit [failed closed](../../../evidence/maintenance/cleanup-runs/20261023T115658.729137Z/report.json)
because process inspection (`ps`) is unavailable in this context. It deleted
zero paths/Docker resources. The adapter runner separately removed only its own
container after exact ID/label verification. Broader disposable-cache cleanup
waits for the other chat's runners to finish and permitted process inspection.
This maintenance limitation does not invalidate the native adapter proof.

## P13-W03 public tile adapter — 23 October 2026

State: bounded native adapter verified, independent concurrent slice. The other
active chat owns P10-W04 native saved paths. This slice adds `internal/releasetiles`
and `scripts/releasetiles`; it does not edit its routing/web files, canonical
proofs, shared execution tracker or active releases. Full original acceptance
and the existing P13-W03 proof retain their earlier scope.

Read OG07 plan/checklist/validation and implementation observations, the current
maps completion review, exact P13-W01/P09-W01/P06-W06 dependencies, OG14/OG27
prerequisite observations, OG01's completed lessons, common pitfalls and the
automation preflight. Other owning units remain unfinished without lessons.
Applicable rules: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-017,
CP-018. Reuse the existing publicmaps/mapassets validation and releasepool
admission/retention lifecycle rather than adding competing implementations.

### Coverage and runtime preflight

Existing bodies reviewed: `internal/publicmaps/hosting_test.go`,
`native_integration_test.go`, `internal/mapassets/assets_test.go`, and
`internal/releasepool/pool_test.go`. Existing tests already own archive corruption,
tile hash/XYZ equality, schema metadata, style source restrictions, asset hash,
per-file/bundle limits, conditional semantics, credentials, admission revocation,
drain and window boundaries. Reuse those source/tests unchanged.

New distinct adapter integration assertions:

| Assertion | Existing coverage and gap | Decision |
| --- | --- | --- |
| Six release descriptors bind actual snapshot/schema/bundle bytes and exact dependencies | Release manifest tests use synthetic payloads; publicmaps/mapassets have no release descriptor | New adapter binding case; reuse strict descriptor decoder |
| Every served URL in real TileJSON/style/font/glyph/sprite chains stays on one release and trusted public base | Pool tests use JSON/GeoJSON synthetic adapters | New real-artifact chain case at both hosting prefixes |
| Old native tile/assets remain on their own set through publication, conditional revalidation and source-file changes | Pool tests cover retention abstractly; mapassets tests cover immutability separately | Extend real-artifact chain with switch/revalidation and copied fixture mutation |
| Corrupt/mismatched descriptor, schema, bundle, upstream and cancellation refuse construction without changing active set | Individual validators exist; composition does not | New adapter fault table with isolated copied input only for mutation faults |
| Native Martin bytes agree with decoded retained archive for every declared tile | Existing publicmaps native suite owns full native protocol | New integration compares adapter output to independently extracted MBTiles bytes; no new graph/DB/browser build |

Selected regression: pinned Go race tests for `releasetiles` (integration),
`releasepool`, `publicmaps`, `mapassets`, and `releases`, plus vet/compile on the
new package. Build the existing tiny archive snapshot and asset bundle once
with existing `pack.py`/`build.py`; start one capped pinned Martin container.
Input hashes include those builders, fonts/glyph provenance and all affected
Go package dependencies. Verify exact canonical prerequisite closures before
reuse and after concurrent work; retain drift as unavailable reuse, never a
new pass. No existing browser or whole-product result is counted as fresh.

Expected time: 1–3 minutes for the native scoped run with the installed toolchain
and image (estimate, not a measured speedup). Whole product/browser/SQL matrices
are not required to verify this new unmounted package because existing runtime
sources and user journeys remain unchanged. Full original P13-T003/T013/T025,
production admission, actual source/India/device, search adapters, main client
mounting, distributed retention and PMTiles range/encoding/CORS through the
existing pool HTTP boundary remain open. This slice serves the pool's existing
bounded identity GET/HEAD contract; it does not extend that transport contract.

No new human resources, national build, paid provisioning or whole-unit lessons
are required. Evidence, failures, originals/uploads and active state stay retained.

### Verified execution and remaining scope

The additive Go adapter now binds six exact canonical descriptors to the actual
public snapshot, shared schema and complete asset bundle, then reuses the
existing native/asset decoders. All served TileJSON/style/font/glyph/sprite links
contain the trusted origin/base and one complete release hash. Backend maps are
copied, source bytes are frozen, Close fences an instance, and admission/window/
conditional checks stay owned by the existing pool. Existing application sources
and canonical proofs are unchanged by this chat.

The [first native attempt](../../../evidence/P13/tile-adapter-runs/20261023T111458.514120Z/report.json)
passed three integration methods (19 parent/subtest events) and all 17 selected
ordinary race methods in **19.727 seconds**. It is retained with its narrower
same-payload switch scope. Review strengthened the existing switch journey so
S2 changes actual style bytes as well as URLs, with independent literal old/new
style names. This extends the same clear contract rather than adding another
test. The native fixture reuses tile/font/glyph data; the green style derivative
and its corrected bundle hash are retained separately.

The [current native run](../../../evidence/P13/tile-adapter-runs/20261023T112003.605212Z/report.json)
passes all three integration methods/19 events at root and subpath in
**12.737 seconds**, with no retries, skips or failures. Both pins independently
match all **29 actual Martin tiles** against gzip-decoded retained MBTiles bytes.
Old style bytes and release-aware conditional identity survive a switch to the
changed green style; wrong asset namespaces, live/catalogue/private-query paths
are refused. Descriptor hash/payload/dependency/schema/leaf/archive/upstream and
cancellation faults, current revocation, source mutation, closed readiness and
2 MiB minus/exact/plus-one archive budgets pass. Padded transport-limit fixtures
are structural derivatives, not additional native archive-format acceptance.

All **17 unchanged ordinary race methods** are reused from the first run after
verifying every declared artifact, actual unchanged dependency and exact command.
Only the new runner and adapter integration-test file differ; neither is used by
those four ordinary package inventories. The current native suite and vet run
fresh. No browser, SQL registry/restart or historical product pass is counted as
fresh. The [independent scoped proof](../../../evidence/P13/tile-adapter-runs/20261023T112003.605212Z/manifest.json)
retains both the precise reuse decision and the 48-source/provenance input map.

The [initial broad prerequisite audit](../../../evidence/P03/prerequisite-audits/20261023T110654.893524Z/report.json)
correctly reports route/web input drift from concurrent P10-W04 work. It remains
failed and is not relabelled. All overlapping inputs actually used by this new
backend match the five retained prerequisite manifests; each immutable manifest
snapshot and relevant digest map is retained in the native report. Full canonical
prerequisite integrity/current product acceptance is not inferred from that
narrow overlap. A later main-owner continuation must resolve its own changed
sources and proofs. This chat changes no shared tracker or canonical manifest.

Original source/scenario bytes and recorded active releases/resources match
before/after. No whole-unit lessons are due. Required full original scenarios,
real-source admission, India/device/operator/production, search, product/client
mounting, tile range/encoding/CORS and distributed retention remain open.

At idle, disk usage was 94% with about 29 GiB available. The authorized cleanup
audit [failed closed](../../../evidence/maintenance/cleanup-runs/20261023T111550.751998Z/report.json)
because this context cannot run `ps`; zero files or Docker resources were removed.
The other implementation chat remains active, so cache deletion is deferred
until its runners finish and the ownership/process audit can run. The new runner
removed only its own Martin container after exact ID/label verification.

Reusable command and host integration:
[RELEASE-TILE-ADAPTER.md](../../../docs/development/RELEASE-TILE-ADAPTER.md).

The first [final documentation check](../../../evidence/P13/tile-adapter-closeout/20261023T112443.460542Z/report.json) passed source/artifact/native-fixture integrity and contracts, then rejected an extra unit-root Markdown file. The plan validator permits only plan/checklist/validation, implementation and completion-only lessons there. The independent record is now folded into this existing implementation file; its first bytes remain in that failed receipt. Recheck only the affected plan/docs gate; native source is unchanged. This recurrence is recorded under CP-007.

[Final scoped integrity and corrected documentation checks](../../../evidence/P13/tile-adapter-closeout/20261023T112701.658162Z/report.json) retain the first failure, current artifact/native fixture hashes and the selective planning retry.

## P13-W01 compatible release sets — 22 October 2026

**State:** verified in unmounted engineering scope; full P13-W01/OG07 and all original scenario outcomes remain open.

Read the owning plan/checklist/validation and P13 milestone, exact P04-W05 and
P10-W01 canonical proofs (both exact-current before edits), their owning OG06/OG19
implementation observations, current maps-first checkpoint/policy, contracts and
automation rule. Only OG01 has completed-unit lessons; its boundary/oracle and
environment lessons were read. OG06/OG19 remain open with no whole-unit lessons.
Applicable common pitfalls: CP-001, CP-002, CP-003 (no fixed-array decoding), CP-004,
CP-005, CP-006, CP-007, CP-008, CP-009, CP-015, CP-016. Linked catalogue rejection/bounds/
recording source and evidence were inspected. UI-only pitfalls do not apply to
this unmounted domain.

The Go domain freezes 21 exact required component descriptors and checksummed
bounded payloads, required dependency edges, explicit UTC source skew and evidence,
current distinct publisher review, whole-set CAS publication/revert, withdrawal,
durable actor-scoped receipts/audit/outbox and a complete request snapshot.
Actual serving pools, client pinning, source adapters/native decoders and product
identity/API mounting are separate. Registry payloads here are synthetic fixture
bytes; their descriptors are operator boundary inputs, not real compatibility or
source admission proof. Default mode refuses synthetic artifacts.

### Observed first failure

[First native run](../../../evidence/P13/releases-native/20261022T132330.449190Z/report.json)
failed before preparation because PostgreSQL requires UPDATE privilege for shared
row locks. Migration 0023 now grants UPDATE only on a constant CHECK-constrained
guard. Payload, descriptor and eligibility remain operator-only. Explicit service
SQL denials cover the boundary. This observation is indexed as CP-015. Subsequent
native verification and required regressions are pending.

Original source documents/scenario outcomes, current resources/releases, uploads,
previous proofs and failed attempts are preserved. No human upload is needed for
the synthetic engineering slice. Source/India/operator/production and authenticated
product gates remain open. No whole-unit lessons file is due.

The expanded [16-inventory native attempt](../../../evidence/P13/releases-native/20261022T132635.454330Z/report.json)
passed the application checks, but the schema harness still passed a copied
catalogue environment-variable name. It consequently produced no manifest file
and correctly failed schema validation. The runner now passes the release capture
variable. The failure remains distinct; no schema or restart pass is attributed
to that attempt. The final native command must complete both gates.

### Pre-acceptance review and environment retry

UTC validation originally compared time-location identities. Code review found
that a valid numeric `+00:00` offset can be associated with the local location.
The parser now checks the numeric zone offset; an independent positive/negative
offset assertion and the [exact-current native/schema/restart run](../../../evidence/P13/releases-native/20261022T133430.326609Z/report.json)
pass. Earlier native runs remain scoped historical evidence. This is CP-016.

The [first regression sequence](../../../evidence/P13/release-regressions/20261022T132929.104184Z/report.json)
passed database/jobs/metadata/catalogue/permissions/controls, then hit the known
restricted-context Chromium SIGABRT/EPERM before any foundation check passed.
That launch should have used the documented permitted host path; the first failure
and 69 unexecuted checks remain retained. The selective resume verifies exact
passed-child hashes and reruns the failed browser plus pending lifecycle/packaging
gates through permitted host execution. No product browser pass is attributed to
the failed launch. This recurrence is recorded under CP-009.

## Verified evidence and remaining boundary

The P13-W01 unmounted release-domain engineering slice is verified: 21 required
component descriptors and checksummed bounded payloads; exact dependency and
source-skew gates; distinct current publisher review; atomic whole-set CAS
publish/revert and rejection withdrawal; durable receipts/audit/outbox.

All 16 native inventories, independent schema checks and actual database/process
restart pass, including publisher backend termination before commit, concurrent
publishers, current authority, quotas and service-role isolation. The 23-migration
database, ingestion-job/metadata prerequisites, catalogue, permissions/controls,
161 Go race methods, 70 fresh foundation browser checks, eight lifecycle and
five packaging cases pass. The 850 unchanged feature-browser checks retain their
P12-W05 historical scope; no rendered release publisher journey was added.

[Canonical proof](../../../evidence/P13/P13-W01/manifest.json) and
[OG07 record](implementation.md)
retain exact inputs/artifacts, first failures, selective attempts and
96 versioned predecessor proofs.

Native source/component decoders and registry admission adapters, product identity/
mounting, actual serving pools/client pinning, full original scenarios, source/
India/operator, physical-device and production acceptance remain open. Synthetic
payloads establish checksum/dependency contracts only. Original sources/scenario
outcomes, uploads and active resources/releases remain preserved. No immediate
human upload or whole-unit lessons is due.

Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.

- [Current native report](../../../evidence/P13/releases-native/20261022T133430.326609Z/report.json) retains all 16 inventories, source/SQL/binary/image hashes, bounded owned resource configuration and real restart. The registry contains independently authored synthetic descriptors and actual checksummed fixture bytes, not native decoded source artifacts.
- [Current required regressions](../../../evidence/P13/release-regressions/20261022T133533.943282Z/report.json) retains exact child reports and attempts. `python3 scripts/releases/regress.py --resume <report>` reuses only passed children with exact inputs/artifacts.
- [Acceptance composition](../../../evidence/P13/release-acceptance/20261022T134540.356746Z/receipt.json) preserves 96 prior canonical proofs and three explicit shared-file diffs. Existing migration SQL 0001–0022 and application/UI behavior are unchanged.
- Reusable commands: `make releases-test`; `python3 scripts/releases/regress.py`; `python3 scripts/releases/finalize.py --baseline <absolute baseline>`.

The source registry is a trusted operator interface. A descriptor's matching hashes
cannot prove native schema/engine/asset semantics, source rights or quality. Real
admission adapters must establish that evidence independently. Actual services
are unmounted and retain their previous release state. Artifact admission changes
are operator-only and require rejecting affected sets before withdrawal; readmission
requires fresh review and explicit publication. The domain does not implement
security-state disaster reconciliation or overwrite private user rows.

## P13-W03 blue/green pools and client pinning — 22 October 2026

**State:** maps engineering slice verified; full original/native cross-service/product/production acceptance remains open.

The current checkpoint selected W03 under the exact P13-W01/P09-W01/P06-W06
maps prerequisites. All three canonical input/artifact closures were checked
before edits in `evidence/P13/pool-baseline/20261022T150620.451280Z/report.json`.
The owning plan/checklist/validation, actual OG14/OG27 observations, release and
public asset contracts, automation rule and OG01 completed-unit lessons were read.
OG07/OG14/OG27 remain unfinished and have no whole-unit lessons. Applicable
pitfalls: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-015,
CP-016, CP-017. Current linked source and owning evidence were inspected. Browser launches
use the permitted host path documented in `docs/testing/MACOS-BROWSER-LAUNCH.md`.

`internal/releasepool` coordinates three explicitly supplied public adapters under
one copied immutable release context. Warm probes are all-or-nothing; request
chains retain one set across publication; old sets have a frozen supported window;
retirement waits for the window and executing leases. Missing/unwarmed sets never
fallback to another release. Four sets, 32 chains per set, bounded request contexts
and 2 MiB buffered responses bound this engineering interface. Current admission
and candidate review revision are checked before projection; readmission cannot
revive an old adapter generation. Private projection is excluded. The standalone
TypeScript example freezes the first pin, omits credentials and requires explicit
renderer recreation on expiry/upgrade.

### Observed harness failures and corrections

- `pool-registry-native/20261022T151155.760147Z` failed before application tests:
  its copied shell command parsed an unquoted regular-expression parenthesis.
  The runner now invokes the test binary directly with structured arguments.
- `pool-registry-native/20261022T151358.695721Z` ran the new lookup inventory before
  the predecessor database seed because Go registered its source file first.
  The lookup now runs as the final explicit subtest of the owned seeded inventory.
  No environment/registry pass is attributed to either failure.
- `pool-browser/20261022T152550.381799Z` stopped at TypeScript compilation. Pinned
  MapLibre's declarations exclude Fetch's `omit` value even though existing public
  adapters and the runtime use it. The example now reuses their narrow boundary
  cast; raw ingress must separately establish actual credential omission.
- `pool-browser/20261022T152649.141868Z` hit the default seven-second assertion
  during initial worker loading. The retained trace has valid style/GeoJSON HTTP
  responses but a still-empty first raster. The new fixture now reuses the
  existing independent-map suite's 20-second initialization allowance. It retains
  the same ready and independent visible-line predicates; this is no performance
  acceptance claim. Current focused/full verification remains required.

Actual bounded native G1/G2 chain checks and current release registry/restart
proof have passed in separate reports. Current source changed during subsequent
review, so final exact-current proof and required regressions still need completion.
Original sources, scenario outcomes, active resources/releases, uploads and prior
proofs remain preserved. No whole-unit lessons file or new human upload is due.

Pre-acceptance review found an early-close/drain hazard: cancellation immediately
released the lease count while a callback could still be running. An operation
guard now keeps it counted through callback return, with a deadline check before
projection. The barrier-controlled regression passes in the current native/race
report; this is CP-017, a review finding rather than a production incident.

### Required CI scan budget recurrence

The first W03 regression sequence passed database/jobs/metadata/catalogue/
permissions/controls and all 70 current foundation browser checks. Its lifecycle
inventory passed seven cases, then nested CI's repository scan exceeded the
unchanged 120-second deadline. The failed parent is
`evidence/P13/pool-regressions/20261022T153138.743570Z/report.json`; the nested
traceback is retained in
`evidence/P03/lifecycle-commands/20261022T153921.029008Z/14.stderr`.
An unchanged complete diagnostic scanned 339,718 candidates with no findings in
138.903 seconds; this is not CI deadline acceptance.

Following CP-008, the guard now uses four bounded POSIX worker processes instead
of threads, with the same serial scanner, input set, batches, maximum file size,
signatures, path rules and deterministic finding order. Unsupported fork platforms
retain the bounded threaded fallback. Dynamic test-module registration makes its
existing independently authored serial/parallel parity fixtures available to fork
workers. All nine Python foundation tests pass; the exact before bytes and diffs
are in `evidence/P13/pool-guard-optimization/20261022T154625.851686Z/report.json`.
The unfinished lifecycle/CI/packaging gates are resumed separately; current nested
runtime verification is required. Passed product/browser/native checks need no
repeat for this tooling-only scheduling correction.

## Verified P13-W03 evidence and remaining boundary

The P13-W03 unmounted engineering coordinator and standalone public client are
verified: complete warmed graph/tile/search adapter sets; immutable bounded
request chains; explicit old-client windows and safe drain/retirement; current
admission/review-generation checks; bounded public projection; release-aware
conditionals and explicit reload/upgrade errors.

All **20 current browser checks** pass at root and `/maps-service/` in five pinned
projects, with mobile settings explicitly emulated. Actual pinned native G1/G2
engines preserve graph/profile identity across a switch. Seventeen durable
registry inventories, schema checks, real database/process restart, eight pool
race methods and all required database/jobs/metadata/catalogue/permission/control,
CI, 70 fresh foundation-browser, eight lifecycle and five packaging gates pass.
Three current desktop/emulated-mobile rasters were reviewed. The 850 unchanged
product feature-browser checks retain their P12-W05 historical scope.

[Canonical proof](../../../evidence/P13/P13-W03/manifest.json) and the
[OG07 record](implementation.md)
retain exact sources, commands/hashes, first failures, selective attempts and the
92 versioned predecessor proofs with exact shared-tooling continuation diffs. No original scenario is marked passed.

Native G1/G2 fixtures use tiny self-authored OSM; coordinator registry/tile/search
and browser style/GeoJSON/route/search adapters are synthetic. Complete native
cross-service/artifact admission, product mounting/identity, distributed retention
and restart reconstruction, full original/source/India/operator/physical-device
and production acceptance remain open. Sources, uploads, user/release state and
active resources remain preserved. No immediate human upload or whole-unit
lessons is due.

Continue P13-W04 / OG07 section/path rebinding and graph-upgrade review queues using exact P13-W01/P10-W06/P10-W07 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further language/source/corpus follow-up deferred. Actual native cross-service integration, source/operator/device/full original/production gates remain open. No next package is started.

Reusable commands are in [RELEASE-POOLS.md](../../../docs/development/RELEASE-POOLS.md).

- [manifest proof](../../../evidence/P13/P13-W03/manifest.json).
- [registry proof](../../../evidence/P13/pool-registry-native/20261022T152932.682524Z/report.json).
- [native proof](../../../evidence/P13/pool-native/20261022T153010.818513Z/report.json).
- [root proof](../../../evidence/P13/pool-browser/20261022T153009.554213Z/report.json).
- [subpath proof](../../../evidence/P13/pool-browser/20261022T153135.620887Z/report.json).
- [regressions proof](../../../evidence/P13/pool-regressions/20261022T154726.404442Z/report.json).
- [visual proof](../../../evidence/P13/pool-visual-review/20261022T153236.038362Z/report.json).


The [current nested CI](../../../evidence/P03/ci-runs/20261022T154907.292141Z/report.json)
passes all 13 commands, 169 top-level Go race methods, nine Python foundation
methods and its full 340,332-candidate repository scan within the unchanged
120-second command budget. The [resumed regression sequence](../../../evidence/P13/pool-regressions/20261022T154726.404442Z/report.json)
reuses seven exact-current passed children and separately passes fresh eight-case
lifecycle/CI and five-case packaging. The earlier timeout remains retained.
The [composition receipt](../../../evidence/P13/pool-acceptance/20261022T155248.365838Z/receipt.json)
versions 92 prior canonical proofs; unchanged application/native/browser behavior
was not rerun for the guard's scheduling-only change. The complete native/compiler
closure is hash-bound through pre-edit source baselines, actual per-run snapshots
and current CI. No omitted dependency is inferred from matching output alone.

## P13-W04 graph-upgrade reviews — 22 October 2026

**State:** unmounted queue engineering verified; full original/native/product/production acceptance remains open.

Read the owning plan/checklist/relevant validation and P13 milestone, current
checkpoint/tracker/maps-first policy, exact P13-W01/P10-W06/P10-W07 canonical
closures and OG07/OG22/OG23 observations, common pitfalls and OG01 completed-unit
lessons. The three prerequisite manifests were exact-current before edits in
`evidence/P13/rebinding-baseline/20261022T160227.780374Z/report.json`. OG07/OG22/
OG23 remain unfinished and have no whole-unit lessons. Applicable pitfalls:
CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-015, CP-016. Linked
current road-review/control/release/authority code and actual evidence were read.
UI-specific pitfalls and pool draining do not apply to this unmounted queue.

### Design and review boundary

`internal/graphupgrade` records 1–128 unique current subjects against exact source
and target admitted release reviews, a configured immutable target catalogue and
explicit descriptor-pinned native profile bridges. Every mutation uses the release
service's new `Hold` boundary to retain admission/artifact row locks through the
routing commit; routing receives no spatial/private privileges. The 32-job ledger
and eight-attempt generation/delegation fences are explicit engineering bounds.
Owner seek pagination supports recovery/cancellation discovery; detailed reads
recheck every referenced ACL and distinguish historic pins from current admission.
Stale subject heads are visible and cannot be overwritten.

Explicit road accept/quarantine borrows the outer routing transaction and delegates
to the existing reviewed mapping domain. A decision/audit failure rolls back both
queue and section. Split/merge preserves direction, scope and trace meaning;
deleted/realigned/reused associations stay quarantined on G1. No record follows a
section implicitly; correction produces a draft requiring separate publication.
Saved paths support retained history only, with no engine-replay claim or copied
notes. Typed controls remain bound to their original approvals; target compilation
refuses an incompatible required rule. Fresh revision/withdrawal and distinct
approval remain explicit owning-domain actions. Release publication, product UI,
actual native catalogue import, distributed workers, catalogue review-verifier
integration and scale/retention are not implemented by this queue.

### Observed attempts and corrections

Early compile diagnostics caught incorrect fixture API/type names and embedded
Go literal fields. `evidence/P13/rebinding-build/20261022T160940.014846Z/` retains
the command/diagnostic but lacks an exact initial source snapshot; it is diagnostic
history only, never current application proof. The reusable native runner captures
exact sources before build, and subsequent failed/passing native runs retain them.
The initial native attempt at `rebinding-native/20261022T161021.989278Z` passed the
queue/retry check and refused metadata publication because the publisher lacked
road/section read grants. Correct subject grants isolate the intended review test.

The first database regression at `database-runs/20261022T161445.201584Z` exposed a
hard-coded injected future version colliding with the new real migration 0024.
Future fixture versions/names now derive from the embedded catalogue length;
installed-count expectations remain independently 24. The next build at
`database-runs/20261022T161651.721080Z` caught the test SQL helper's fixed signature.
It now accepts structured arguments. The passing native database retry is
`database-runs/20261022T161712.327076Z`. These test-fixture failures and fixes are
indexed under CP-001; no serving/user state was reset or changed.

The native runner's first input inventory included dependency test files that are
not compiled into the graph-upgrade binary. Its current inventory includes every
production Go/SQL dependency, graph-upgrade tests and actual compiler/config/
schema helpers, with per-run snapshots. The passing final queue run is
`evidence/P13/rebinding-native/20261022T161648.196623Z/report.json`; earlier 15/16-case
passes retain their own pre-review scope. No passed product journey is repeated
for document bookkeeping. Current required regressions are still pending here.

See [the reusable contract](../../../docs/development/GRAPH-UPGRADE-REVIEWS.md).
Original sources/scenario outcomes, uploads and active resources/releases remain
preserved. No immediate human upload or whole-unit lessons is due.

A read-only precomposition audit ran concurrently with lifecycle/CI and failed
when the pinned `maplibre-gl.mjs` path was temporarily absent; the next direct
inspection found it present. The exact removal owner is unconfirmed. The
[diagnostic receipt](../../../evidence/P13/rebinding-preflight/20261022T162726.571846Z/report.json)
is retained under CP-006. Final composition waits for build completion and
requires all exact hashes; this observation cannot excuse persistent drift.

### Verified W04 composition and remaining boundary

P13-W04 unmounted graph-upgrade queue engineering is verified. Jobs pin both
release review generations and trusted catalogue/profile bridges. Explicit road
split/merge/quarantine decisions commit with the queue, audit, receipts and
outbox. Current authority, source revisions, generation/delegation limits and
revoked-input cancellation are enforced. Stored saved paths stay immutable;
control approvals never migrate to G2.

All **16 native inventories**, independent schema checks and actual database/
process restart pass. The 24-migration database and required release/road/saved/
typed-control/jobs/metadata/catalogue/permission/control gates, 170 top-level
Go race methods in current CI, 70 fresh foundation-browser checks, eight lifecycle
and five packaging cases pass. The 850 unchanged feature-browser checks retain
P12-W05 historical scope; no rendered queue/product review journey is claimed.

[Canonical proof](../../../evidence/P13/P13-W04/manifest.json) and
[OG07 record](implementation.md)
retain commands/hashes, first failures, selective attempts and
98 versioned predecessor proofs with exact shared-file diffs.
[Reusable commands](../../../docs/development/GRAPH-UPGRADE-REVIEWS.md) retain the contract.

Release payloads, straight-edge catalogues and route observations are synthetic.
Actual native source/catalogue adapters and retirement/replay, rendered product
identity/review, distributed workers/catalogue verifier/retention, all original
scenarios, source/India/operator/device and production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human upload or whole-unit lessons is due.

Continue P13-W05 / OG07 expand/migrate/contract database upgrade and application rollback tests using exact P13-W01/P03-W04 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains source-admission-gated and P13-W06 waits on its full dependencies. Keep identity/session and further language/source/corpus follow-up deferred. Full original/native source/operator/device/production gates remain open. No next package is started.

- Native/schema/restart: `evidence/P13/rebinding-native/20261022T161648.196623Z/report.json`.
- Current required regressions and CI: `evidence/P13/rebinding-regressions/20261022T161712.161899Z/report.json`.
- Composition receipt: `evidence/P13/rebinding-acceptance/20261022T163153.847800Z/receipt.json`.
- Final integrity report is linked by `execution/STATE.json` and `CHECKPOINT.json`.

Historical reports above retain their original scope and pending-at-that-time
wording. This verified composition supersedes their pending state without erasing
any failed attempt. No full original scenario or whole-unit completion is claimed.


## P13-W05 database upgrade and rollback regression suite — 22 October 2026

**State:** bounded validation engineering verified; full original/product-version/production acceptance remains open.

Read owning plan/checklist/validation, shared automation, checkpoint/tracker,
P13 migration/recovery contracts, exact P13-W01/P03-W04 prerequisites and current
OG07/OG04 implementation observations, plus completed OG01 lessons. OG04 and
OG07 remain unfinished and have no whole-unit lessons. The pre-edit baseline
`evidence/P13/upgrade-baseline/20261022T170856.165124Z/report.json` verifies
all three P13-W01/P03-W04/P13-W04 current input closures. Applicable pitfalls:
CP-001, CP-002, CP-005, CP-006, CP-007, CP-008, CP-009, CP-013 and CP-015.
The current migration runner, service role grants, release CAS/revert and
area/metadata/saved-route authority stores were inspected. Browser/pool-specific
rules have no changed product boundary here.

### Test boundary and independent oracles

The new `make database-upgrade-test` uses the actual forward migration runner
with integration-only SQL fixtures. Installed migrations 0001–0024 remain exact.
Two separate fixture-consumer processes implement explicit old/new SQL shapes;
they are not historical product binaries or APIs. Expansion/backfill/contract
and a compatibility floor belong to this rehearsal only. No production startup
schema guard or distributed drain mechanism is claimed. A two-row checkpoint,
pre-commit advisory barrier, actual process kill, row-lock refusal and immutable
payload/history expectations independently constrain recovery. Contract must
refuse both incomplete backfill and live legacy consumers. Expected SQLSTATEs,
row counts, values and 250-ms lock/one-second statement budgets are authored in
the test; measured refusal allowances are bounded separately.

The second inventory uses real release, validated area, metadata and immutable
saved-route domain APIs. Two independently reviewed synthetic sets are activated;
new content, grants and revocations are acknowledged under the newer set. The
old whole-set pointer is restored through the existing release store. Independent
sorted JSON hashes cover every spatial/routing base table, including grants,
immutable revisions, events, receipts and outbox. Saved path bytes and revoked
access are checked again; idempotent creation cannot add a duplicate event.
Actual database stop/start and fresh processes check rehearsal and user-domain
state after rollback. These fixed-principal/native checks are not product UI.

### Observed first attempts

- `upgrade-native/20261022T171212.297586Z`: all five initial schema inventories
  pass. Actual metadata read correctly refuses a viewer granted only the record;
  the subject area also needs read permission. The fixture now grants both before
  independently revoking record access. This is CP-001 non-target authorization
  setup, not a product access fix.
- `upgrade-native/20261022T171342.334003Z`: the initial schema inventory, actual
  rollback across all 55 user tables and database/rehearsal restart pass. This
  remains a narrower historical inventory; later added independent incomplete-
  backfill and user-domain restart assertions require their own current run.
- `upgrade-native/20261022T171502.914153Z`: the new incomplete-backfill case passes,
  then the following overlap case finds a closed pipe. Restarting the consumer
  inside a subtest registered cleanup at that subtest's end. Restart now occurs
  in the parent test scope, matching its intended overlap lifetime (CP-013).
  The failed attempt stays separate; no semantic/lock assertion was weakened.

No new human input or whole-unit lessons is due. Actual product versions/startup,
distributed consumer inventory/draining, large backfills, native source/India,
operator/physical-device and full original/production acceptance remain open.

### Verified W05 composition and remaining boundary

The P13-W05 validation engineering slice is verified. Six owned SQL-consumer
inventories exercise expansion, bounded checkpoint backfill/kill/retry,
independent current owner/revision checks, unknown-field retention, live-old and
incomplete-backfill contract refusal, lock budgets and unsafe downgrade denial.
Actual release/area/metadata/saved-route stores retain all **55 spatial/routing
base-table hashes**, grants/revocations, immutable history, receipts/outbox and
selected path across synthetic whole-set rollback. Both rehearsal and actual
user-domain state pass real database/process restart.

Current unchanged 24-migration database and 16 release-native inventories,
CI with 170 Go race methods through eight lifecycle cases and five packaging cases pass. Existing **920
browser checks** retain exact P12-W05 historical scope; no new rendered journey
is introduced. First attempts and current evidence stay separate. The canonical
[proof](../../../evidence/P13/P13-W05/manifest.json) and
[OG07 record](implementation.md)
retain input/artifact hashes and 99 versioned predecessor proofs.

SQL versions/floors/contract and backfill policies are test-only rehearsal
fixtures. Installed migrations and application/browser behavior are unchanged.
Actual prior/current product binaries, API/browser mixed-version negotiation,
production startup/contract gates, distributed draining, large backfills and full
original/source/India/operator/device/production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human resource or whole-unit lessons is due.

Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.

- Native inventory: `evidence/P13/upgrade-native/20261022T171642.873374Z/report.json`. Six schema inventories plus actual-domain
  rollback and both independent restart processes pass. DDL refusal 264 ms,
  backfill lock refusal 256 ms, independent editor operation 2 ms; these tiny
  engineering measurements establish no rated deployment performance.
- Affected regressions: `evidence/P13/upgrade-regressions/20261022T171738.929375Z/report.json`; current database foundation,
  release domain, CI/lifecycle and packaging pass. See child reports for exact
  commands and top-level race counts; hosted CI was not dispatched.
- Composition: `evidence/P13/upgrade-acceptance/20261022T172300.874259Z/receipt.json` preserves the exact test-only Makefile addition,
  predecessor manifests and historical failures. All original scenario statuses
  remain unchanged; P13-W05 and OG07 remain in progress for full acceptance.
- Reusable command: `make database-upgrade-test`; scope and operator forward-
  recovery guidance: [DATABASE-UPGRADES.md](../../../docs/development/DATABASE-UPGRADES.md).

## Maps completion review — 23 October 2026

The [46-package review](../../../docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md)
finds unfinished independent maps implementation; it does not unlock identity.
P10-W02 native catalogue/curved-edge/fraction integration is selected next under
exact P10-W01/P02-W05/P09-W04 maps prerequisites. The current catalogue uses two
points per edge; native edge inspection disclaims fraction/durable binding.
Later verified metadata/saved-route/correction/queue domain work is retained,
while its native/product adapters remain open. No implementation or new product
acceptance is performed by this review.

Applicable pitfalls: CP-002 (independent evidence), CP-005/CP-006 (inert baseline,
exact current versus historical proof), CP-007 (current summary and coverage
consistency), CP-009 (scope limits), CP-016 (saved-path timestamp follow-up).
The audit retains every canonical proof byte and original scenario record;
application code, uploads, active releases/resources and full package statuses/
dependencies remain preserved. Source/language/corpus follow-up stays parked.
No new human action or whole-unit lessons file is due. Historical next-action
prose above is superseded by the current review/checkpoint.
