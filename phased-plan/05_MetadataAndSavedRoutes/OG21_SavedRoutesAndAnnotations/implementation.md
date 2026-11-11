# OG21 — Saved-route implementation

## P10-W04 maps/domain slice — 21 October 2026

**State:** verified in the unmounted maps/domain engineering scope. Full P10-W04/OG21,
original scenarios and authenticated/rendered saving acceptance remain open.

Read the owner plan/checklist/validation, maps-first policy, exact P10-W01/P09-W05
engineering prerequisite manifests and their actual implementation observations,
shared architecture and P10 guidance, automation rule and OG01 observed boundary
lessons. The open OG19/OG14 prerequisites have no whole-unit lessons file. The
original dependency graph remains a full acceptance gate; maps implementation
uses the verified predecessor slices transitively with identity deferred.

The new `internal/savedroutes` Go adapter stores stable owner-controlled saved
route identities, immutable selected path revisions and path-specific arbitrary
JSON notes in the routing domain. Paths freeze the exact geometry, requested and
snapped locations, ordered/repeated stops, selected alternative, native directed
string IDs, metrics/narratives and engine/graph/profile/coverage/source/time pins.
Content hashing is integrity evidence, not source or engine admission. Name and
annotation changes append route snapshots without replacing the path.

Explicit path replacement creates a new path revision, including identical
recalculations. No annotations carry forward, including reversal, changed stops
or graph changes. History selects only the notes on its exact path, as known at
that route revision. Whole-route notes never become road facts. Point/segment
positions use integer fractions on the saved polyline; these are not native edge
fractions. Zero extent across a leg join is refused. Metadata complete replacement
preserves exact decimals, Unicode, absent/null/empty/false; explicit removal adds
a tombstone. Routing-owned approved template references remain unavailable.

Notes inherit the current route ACL. Existing current-authority transactions
cover reads/history/writes/retries, required revisions, concurrency and atomic
redacted audit/receipt/outbox. Grant revocation blocks historical reads and lost
receipt replay. Archive retains history and refuses content edits; restore never
recreates revoked grants. Independent road identities remain intact.

Migration 0018 adds private routing-owned path/route/annotation snapshots,
coherent-head guards and append-only service privileges. Earlier migrations and
existing authority code are unchanged. Two database inventory tests advance the
catalogue count/next injected version, and Makefile appends `saved-routes-test`.
No UI or existing service mounting changes. See
[the reusable guide](../../../docs/development/SAVED-ROUTES.md).

## Evidence and remaining scope

Baseline: `evidence/P10/saved-route-baseline/20261021T131515.978445Z/` retains exact
original source, migration, catalogue and execution bytes. [Canonical proof](../../../evidence/P10/P10-W04/manifest.json) and
[recording receipt](../../../evidence/P10/saved-route-acceptance/20261021T133520.530991Z/receipt.json)
retain exact commands, binaries/images, inputs/artifacts and 88 versioned
predecessor proofs. Existing 70 browser inputs match their retained hashes; the
720-cell rendered proof keeps its historical scope without a new browser run.

- `make saved-routes-test`: [passing native run](../../../evidence/P10/saved-route-runs/20261021T132508.144908Z/report.json), five race methods, twelve native inventories and separate process after actual database stop/restart. Six retained native alternative/profile/repeated-waypoint response paths round-trip exactly. The restart seed preserves immutable path bytes, exact note values and durable create/note receipts without duplicate rows/events.
- `python3 scripts/implementation/regress_saved_routes.py`: [all nine regression gates pass](../../../evidence/P10/saved-route-regressions/20261021T132538.978326Z/report.json). Eighteen-migration database (six cases), CI (136 active and four retained-baseline race methods), permission/control, fourteen metadata native inventories/restart, nine road native inventories/restart, canonical area/restart, eight lifecycle and five packaging cases pass.
- [First native attempt](../../../evidence/P10/saved-route-runs/20261021T132237.833083Z/report.json) and [second attempt](../../../evidence/P10/saved-route-runs/20261021T132332.966644Z/report.json) remain separate from the final complete run. No failing run is relabelled as passing.

The first native run retained a fixture filename error: the container-mounted
file was `native-directions.json`, while the test requested `directions.json`.
The next run exposed an overstrict summary check. Native route summaries round
kilometres independently per leg, so a valid four-leg response had a total of
3,471 m while its legs summed to 3,470 m. Saved-path validation now uses the
owning route parser's declared per-leg rounding tolerance and preserves both
values. An independent boundary test checks accepted and refused differences.
Both complete failed attempts remain retained; they are not selective passes.

Full original scenarios remain pending: mounted rendered save/reload, actual
HTTP disconnect/session/grant journeys, metadata enrichment/publication/rebinding,
independent annotation ACLs and approved routing templates, source/India,
physical devices and production. Retained native response replay checks storage
compatibility, not a fresh engine run. Fixed native principals are engineering
fixtures. No new human resource or whole-unit lessons file is due. Existing
uploads, active resources/releases and original scenario statuses are preserved.

Next safe maps work is P10-W05 / OG22 permitted route/map metadata enrichment and
generic inspection under P10-W02/W03/W04 engineering prerequisites. This
continuation starts no next package. Identity remains deferred and source/corpus/
language follow-up remains parked.

## Parallel UTC correction preparation — 23 October 2026

**Execution status and progress:** a two-file correction is verified in isolation
and ready for integration. It is not applied to shared application source and
does not advance canonical P10-W04, original scenarios or whole-unit acceptance.
The concurrent chat owns P10-W02 rendered selection and its evidence closeout;
shared application, central progress/execution/tracker and canonical proofs are
left stable. This preparation has no dependency on the rendered selector.

The owner plan/checklist/validation, actual P10-W01/P09-W05 observations,
OG01 completed-unit lessons, common pitfalls and automation preflight were read.
Open OG19/OG14 still have no whole-unit lessons. Relevant current prerequisite
parser/domain source pins match their recorded manifests (18 metadata/module
and 20 routing/module inputs); this is not a claim that full historical native
or browser proofs are newly current. Applicable prevention: CP-001, CP-002,
CP-005, CP-006, CP-009, CP-016 and CP-018.

The maps completion review already identified the CP-016 recurrence in
`savedroutes.Select`: comparing `time.Location` identity refuses valid explicit
zero-offset timestamps. The isolated candidate uses `Zone()`'s numeric offset,
following the release parser's existing correction. It preserves timestamp
strings and canonical path bytes, including fractional seconds. Nonzero offsets
remain invalid even when they describe the same instant.

The mandatory [coverage/runtime preflight](../../../evidence/P10/saved-route-utc-preparation/20261023T053957.369445Z/preflight.json)
maps all assertions to existing tests. `TestPathPinsIntegrityAndMalformedInputs`
is extended with 20 table cases under controlled UTC and India local locations;
no extra top-level test or browser matrix is added. All tests in this package
are serial; the test restores `time.Local` with cleanup. Existing identity/
restoration tests remain intact, and each accepted timestamp also round-trips
with exact path bytes. The immutable module/build cache is reused, with fresh
`-race -count=1` execution and a 60-second test deadline.

The [first reproduction](../../../evidence/P10/saved-route-utc-preparation/20261023T053957.369445Z/first-reproduction.stdout)
fails six valid explicit-zero cases against unchanged production logic. The
corrected focused test and all six ordinary package tests pass. Total measured
test time including reproduction is 11.08 seconds. The
[result](../../../evidence/P10/saved-route-utc-preparation/20261023T053957.369445Z/report.json)
retains commands, tool/environment identifiers, all 278 frozen source input
hashes, inert original/candidate snapshots and separate failure/pass logs.
The [patch](../../../evidence/P10/saved-route-utc-preparation/20261023T053957.369445Z/saved-route-utc.patch)
passes `git apply --check` against the unchanged shared files.

Next integration action: after the active closeout has stable inputs, apply the
patch and run owning saved-route native/restart and affected required regression
gates before composing canonical acceptance. This packet establishes the parser
correction in an isolated copy only. No UI, database, actor/resource/release,
source document or supplemental-plan change is made; no human resource or
whole-unit lessons file is due. The existing CP-016 prevention rule applies.

## Live native selected-path save/reload — 23 October 2026 (in progress)

Read owner plans/checklists/validation, exact P10-W01/P09-W05 observations,
current P10-W02 bridge, shared common pitfalls and OG01 completed-unit lessons.
Open predecessor owners have no whole-unit lessons. Applicable prevention:
CP-001/002/005/006/007/009/010/011/012/013/014/016/018; the observed
calculation-time correction adds CP-019. The
[mandatory assertion/coverage/reuse/runtime preflight](../../../evidence/P10/saved-selection-development/20261023T091514Z/preflight.json)
records the actual reviewed test bodies, extensions and distinct write faults.

A completed immutable baseline precedes edits. The interrupted read-only
prerequisite audit produced no final report and grants no pass. Implement an
opt-in trusted server selection store for exact current native responses; only
opaque set/alternative references cross the save boundary. Creation and name
edits retain current routing authority, deterministic operation keys and strict
bounded JSON. Cache eviction/restart must still permit an authorized durable
same-key creation retry using the original stored snapshot. Product private
handlers remain unmounted; fixed principals are fixture engineering only.

Planned current checks: native saved-route/restart, shared Go race/vet/integration
compilation, 100 directions browser executions (five pinned configurations and
both hosting paths), targeted existing workflow read/style/privacy regression,
web model/build and plan/contracts/preservation. Estimated verification/closeout
35 minutes plus implementation. Reuse sealed graph bytes after current exact
verification and share one isolated mutable fixture across both browser bases.
Previous full matrices retain historical scope. Full original/source/India/
physical-device/operator/authenticated/production gates and identity remain open.

### First setup observation

The first focused command compiled current Go/native tests and verified the
sealed graph, then failed before any native/browser case because Docker's
Unix socket was absent. `open -a Docker` could not resolve the application;
its explicit outer bundle also lacked a directly launchable executable. Docker
Desktop's supported CLI startup needed access to its host log directory outside
the workspace sandbox. The reviewed `docker desktop start` invocation started
the existing installation and Docker reported 29.7.2. No Docker settings, data,
images or other projects were changed. The first failed setup remains at
`evidence/P09/directions-runs/20261023T105933.493048Z/report.json` and is not
native/browser acceptance. The second focused command uses the same declared
selection and retains its own result.

### First full matrix audit finding

The first current root matrix passed all 20 Chromium/Firefox executions. WebKit
completed its native alternative/save/name/reload/style assertions, then failed
the audit because Playwright's reported request headers omitted the canary
cookie. The report does not establish whether the wire cookie was absent.
The retained failed parent is
`evidence/P09/directions-runs/20261023T110659.443597Z/report.json`; its WebKit
trace, video, screenshot and diagnostics remain intact. The audit now observes
a boolean directly at the existing owned Go ingress, returned in a fixture-only
response header; no cookie values are retained and no request is changed.
Successful private save/read replies require actual ingress receipt, while the
existing independent public-direction cookie-omission assertion remains.
Injected denied replies stay explicitly browser fault fixtures. Product cookie
policy and browser security settings are unchanged. The independent current
matrix must still pass; prior per-browser successes are not relabelled complete.

### Calculation timestamp pin found during final review

The native direction ID intentionally excludes `ComputedAt`. Comparing only set/
direction/index during expired-staging recovery could therefore replay an older
calculation under a newer timestamp. The save reference now carries the exact
native UTC timestamp string. Both current staging and original stored revision
compare it literally, without JavaScript Date rounding. Numeric UTC offsets are
validated through CP-016. Existing selection/restart tests are extended to refuse
a changed timestamp; no separate suite or weaker idempotency check is added.

This review correction changed inputs during the second matrix's subpath run.
Its root 50-cell success remains historical and its parent input guard must reject
current acceptance. The complete first/second inventories and source snapshots
remain retained. A fresh 100-cell matrix on stable inputs is required. The owning
seven ordinary saved-route methods and five affected model tests pass after this
correction; native/restart and full current acceptance remain required.

### Retained unrelated cancellation timing failure and selective diagnosis

The stable timestamp-pin matrix passed 13 root cases, then the existing Firefox
native cancellation case received `GRAPH_UNAVAILABLE` before its temporary
`holding` predicate was observed. Its first parent is
`evidence/P09/directions-runs/20261023T112407.782111Z/report.json`; full trace,
video, screenshot, diagnostics and native capture remain retained. The exact
cause is unconfirmed. Native request deadlines and the cancellation assertion
were not relaxed. The unchanged Firefox-only root/subpath selective rerun at
`evidence/P09/directions-runs/20261023T112924.477258Z/report.json` passes both
cases and actual selected-path restart, including changed-timestamp refusal.
This is selective diagnosis, not a full matrix pass or proof of production
reliability. A separate fresh complete matrix remains required.

### Shared CI first failure and independent concurrent work

The first scoped regression reused seven exact-current domain reports and passed
all four selected workflow cells. Lifecycle's shared CI then timed out once in
`TestAreaAbuseBeforeNativeWorkOverHTTP/validate/vertices/length=false` at its
unchanged five-second HTTP deadline. The unchanged complete area-abuse test
passes selectively with two Go processors in 12.10 seconds. No assertion or
deadline is relaxed; the first CI/lifecycle failure remains retained.

During that command a separately authorized chat changed new
`internal/releasesearch/{adapter,native_integration_test}.go` and
`internal/discovery/binding.go`. The shared input guard correctly rejected the
regression despite earlier unaffected children passing. Read-only chat status
confirms independent P13-W03 tile/search adapter ownership; none of its code or
records is overwritten, and no message or request is sent to another chat.
The previous canonical phase proofs/tracker remain untouched by those owners.

Resume only failed lifecycle and pending packaging once shared code has
stabilized, rechecking every reused child's input/artifact/binary hash. Use
`GOMAXPROCS=2` for bounded current CI execution; retain every package, assertion
and original deadline. New independently owned source participates only in the
complete shared build closure; no acceptance or tracker scope is merged.

## Live selected-path runtime closeout — 23 October 2026

The bounded create/name/save/reload implementation is verified in the owned
fixture. Product handlers remain unmounted; full P10-W04/OG21 and original
scenarios remain open. New immutable selected paths retain the exact current
native alternative, geometry, ordered/repeated stops, SI metrics, instructions,
string edge IDs and engine/graph/profile/coverage/source/calculation-time pins.
A bounded 32-set/8 MiB canonical-byte staging store evicts its oldest set and
expires after 30 minutes. Missing references never recalculate. Committed
same-key retries recover the original stored path under current authority after
staging loss, including actual database/process restart. Name-only edits retain
path revision 1 and its exact bytes. New references explicitly pin the native
timestamp because native path IDs omit it.

Actual accepted runtime evidence:

- `python3 scripts/directions/probe.py --saved-selection --reuse-graph .tools/P09/directions/20261023T044238.118557Z/g4`: [current native/browser/restart](../../../evidence/P09/directions-runs/20261023T113137.268067Z/report.json), 90 legality cases, four native inventories and 100 browser executions, no skipped/flaky/unexpected cells. Ten minutes elapsed (11:31:37–11:41:36 UTC). Both bases share one actual native engine/PostGIS fixture; immutable graph/source/profile/config bytes are freshly verified. Forty browser-created and two native routes retain exact bytes across restart; independent SQL rejects duplicate path/annotation/event/receipt rows and changed timestamps/bodies.
- `make saved-routes-test`: [seven ordinary methods, 15 native inventories and restart](../../../evidence/P10/saved-route-runs/20261023T112219.435703Z/report.json), preserving original domain/replay/annotation/authority/recovery assertions and the prepared UTC correction.
- `python3 scripts/savedselection/regress.py --resume evidence/P10/saved-selection-development/20261023T091514Z/regression-reuse.json`: first [regression failure](../../../evidence/P10/saved-selection-regressions/20261023T114318.453594Z/report.json) retains the unrelated area timeout and concurrent search-source drift. `GOMAXPROCS=2 python3 scripts/savedselection/regress.py --resume evidence/P10/saved-selection-regressions/20261023T114318.453594Z/report.json` yields the [current passing composition](../../../evidence/P10/saved-selection-regressions/20261023T115428.604096Z/report.json) in 5m42s. Nine native/workflow children are reused after exact input/artifact/native-binary checks; the failed lifecycle and pending packaging alone rerun. Four existing Chromium workflow cells preserve read/style/denial/link behavior. Lifecycle's current CI is executed once and reused: all 176 Go race methods, integration compilation, vet, web build and required CI commands pass, plus eight lifecycle and five packaging cases.
- [Five affected Node model checks](../../../evidence/P10/saved-selection-models/20261023T112220.416994Z/report.json) and [three inspected stable viewport captures](../../../evidence/P10/saved-selection-visual-review/20261023T114006.206641Z/report.json) pass in their stated scope. The old 920 shared browser checks retain historical scope; no new full shared matrix is claimed.
- [Idle cleanup audit](../../../evidence/maintenance/cleanup-runs/20261023T120123.093674Z/report.json) passes, proposes about 2.1 GB of cache/schema dependencies and no Docker resources. No deletion is applied while the independently authorized search work uses this checkout; observed free space is about 30 GB. Evidence, uploads, pinned tools and active resources remain preserved.

The existing alternatives/ordered-stops tests own the new save/name/reload
assertions. Two distinct mutation-fault tests cover post-commit HTTP reply loss
and cancellation/late/denied behavior. Existing model, domain, HTTP decoder and
workflow helpers are reused; no duplicate suite replaces a unique contract.
All first failures, exact input/artifact hashes, focused diagnoses and source-
invalidated runs remain distinct. CP-019 records the observed timestamp mistake;
CP-002 and CP-009 carry the oracle/environment recurrences.

Remaining maps work is explicit live path replacement/recalculation and path-
specific annotation editing, with no implicit note carry-forward. Cross-navigation
pending-mutation/session recovery, actual authenticated/private integration,
approved routing templates/publication, full original/source/India/operator/
physical-device/production gates remain open. No new human resource is required,
no whole-unit lessons file is due, and identity/source/language/corpus follow-up
stays deferred. Independent P13-W03 tile/search evidence and records remain
separate; they participate only in the current shared compilation closure.

Final scoped checks pass: evidence/P10/saved-selection-final-checks/20261023T120949.179880Z/report.json records 84 actual default-service saved-route refusals, plan/contracts/execution, canonical proof and source/scenario/upload/resource preservation. Supporting live create/name/save/reload is verified; full OG21/original/product/source/device/production gates remain open.

## Live path replacement and annotations — 23 October 2026 (in progress)

Read the owning plan/checklist/validation, actual P10-W01/P09-W05 and current
P10-W02 records, OG01 completed lessons, common pitfalls and mandatory testing
preflight. Open predecessor owners have no whole-unit lessons. Applicable rules:
CP-001/002/005/006/007/009/010/011/012/013/014/016/018/019/020.
The immutable [baseline and coverage/runtime preflight](../../../evidence/P10/saved-edit-baseline/20261023T124300.842192Z/preflight.json)
map assertions to existing native/domain/HTTP/model/browser tests. Extend those
owners instead of adding another top-level browser or native suite. Required
full directions/browser/path distinctions remain: five pinned configurations,
both hosting bases, independent native legality and actual restart. Exact-current
unchanged domain prerequisites are reusable only with full hashes and binaries.
Expected validation is 20–30 minutes after implementation, using scoped shared
workflow checks and one lifecycle-owned complete CI run. Historical full shared
matrices retain historical scope.

Opt-in transport/UI now supports explicit replacement using trusted staged
native selections, exact computation-time pins and strong route preconditions.
No notes inherit a new path revision. Whole/point/segment annotations retain
raw exact metadata fields, edits/removal use current route/path authority, and
explicit historical reads reacquire current access. Product mounts, session/source
work and supplemental scope remain deferred. Current runtime verification is
required before any completion claim.

Review found that the old removal domain command did not check its annotation's
path against the current selected path, although editing already did. The guard
and existing recalculation test now require PATH_REVISION_MISMATCH; historical
notes remain inspectable. This is a pre-acceptance code-review correction, not
an observed production incident. Current owning/native/browser/restart evidence
is pending. No whole-unit lessons file is due.

### First current browser setup attempt

The focused parent `evidence/P09/directions-runs/20261023T124928.452830Z/report.json`
passed its native HTTP inventory, then Chromium aborted before page creation
under the filesystem/process sandbox (SIGABRT with kill EPERM). This is a browser
launch/setup failure, not a rendered product result. The complete launch log and
trace remain retained. The child also observed unrelated fixture resources
removed by this chat's simultaneously finishing saved-route native suite; that
resource audit is not relabelled as passing. The retry runs after that owned
native fixture has finished, with the same assertions and supported reviewed
process permissions. No browser security settings or user browser profile change.
All 15 owning native inventories and actual database/process restart pass in
`evidence/P10/saved-route-runs/20261023T124936.958360Z/report.json`.

### Focused rendered diagnosis and stable-matrix selection

The unchanged reviewed Chromium root/subpath continuation passes all six selected
browser executions plus native HTTP/legality and actual restart in
`evidence/P09/directions-runs/20261023T125149.477313Z/report.json`. All captured
mutations replay with an empty selection store and preserve every exact route/
path/note historical snapshot, immutable path count and event/receipt/annotation
row count. This is a selective diagnosis, not a complete matrix result.

Before the separate full matrix, the existing journey gains two explicit
annotation/history viewport captures for visual review. Client historical reads
also refuse a mismatched requested route revision, and edit errors direct users
to reload on stale path/invalid fields. The same existing model test covers the
revision pin. Thus the focused run retains its pre-final-source scope; it is not
substituted for the complete current matrix. The runtime-selection receipt under
`saved-edit-development/20261023T124900Z` records five exact reusable prerequisites
and fresh controls/roads/workflow/lifecycle/CI/packaging requirements. Estimated
remaining verification is 20–30 minutes, with resource-mutating parents run
sequentially to preserve their global resource audit.

### Transitive input-closure audit before reuse

A per-package `go list -deps -test -tags integration -json` audit found omitted
project-owned compile dependencies in older static runner input lists. Declared
hash equality is not sufficient when the declaration omitted a dependency.
The first exploratory audit incorrectly assumed a saved-route-to-area dependency
from a union of several package closures; actual per-package discovery corrects
that diagnostic assumption. No test or existing report is relabelled. The
current `closure-audit.json` retains actual package inventories; all 25 newly
declared routing sources match the immutable pre-execution baseline exactly.

A shared `scripts/testing/go_closure.py` helper now discovers the real project
integration compile closure while retaining each runner's explicit fixture,
schema, migration and binary hashes. Metadata, area-revision, saved-route, road
and workflow runners include it. A thin saved-selection probe composes the
existing directions proof with full Go closure hashes: ordinary runs freeze
them before execution; this already-running matrix may be composed only after
verifying all additional application bytes against the original immutable
baseline. Its raw parent and browser reports remain unchanged and separately
retained. No browser assertions or hashes are narrowed. Native reports affected
by the repaired declarations are refreshed; expected regression time increases
by several minutes. This is a CP-006 recurrence, not evidence of incorrect saved
paths. The current browser run continues on stable application/test sources.

### Current complete rendered/native result

`GOMAXPROCS=2 python3 scripts/directions/probe.py --saved-selection --reuse-graph
.tools/P09/directions/20261023T044238.118557Z/g4` passes all 100 current directions
executions across five pinned configurations and both bases, all 90 native
legality cases and four live inventories. The raw parent is
`evidence/P09/directions-runs/20261023T125625.545474Z/report.json` (12:56:25–13:10:50
UTC, 14m24s). Its actual database/process restart independently preserves 42
native/browser-created routes, 84 immutable paths, 56 annotation rows and 151
exact historical snapshots; 151 events and receipts remain unchanged after
replaying every captured successful command with an empty staging store.

`python3 scripts/savedselection/probe.py --compose
.../directions-runs/20261023T125625.545474Z/report.json --baseline
.../saved-edit-baseline/20261023T124300.842192Z` retains the raw proof unchanged
and passes the full compile-closure supplement at
`evidence/P10/saved-edit-native-matrix/20261023T131129.013649Z/report.json`.
All 25 additional application source inputs match the immutable pre-execution
baseline. New ordinary runs use this thin wrapper to freeze the complete closure
before dispatch; no second browser matrix is executed for a declaration-only
provenance supplement.

Three current viewport captures were visually inspected at
`evidence/P10/saved-edit-visual-review/20261023T131304.634962Z/report.json`:
desktop notes with the native path, Android-emulated read-only historical notes
and iOS-emulated replacement/annotation controls. Exact decimals/null/false and
inert script-like text remain visible; physical devices remain open. The five
existing affected model tests pass at
`evidence/P10/saved-selection-models/20261023T125615.740278Z/report.json`.
Scoped regression and final recording are still pending; this supporting result
does not close the full original scenarios or OG21.

### First recording guard

The first canonical recorder stopped before updating proofs because the changed
SAVED-SELECTION documentation was absent from its accepted input set. The manual
visual report contained documentation hashes, but the existing recorder only
consumed its image hashes. The retained traceback is
`evidence/P10/saved-edit-development/20261023T124900Z/record-first.stderr`.
A separate current documentation-review composition references the unchanged
five-model report and declares reviewed documentation inputs explicitly. No
application/runtime check is rerun, weakened or relabelled for this bookkeeping
correction; previous canonical proofs remain intact until validation succeeds.

### Scoped regression closeout

`GOMAXPROCS=2 python3 scripts/savedselection/regress.py --resume
.../saved-edit-development/20261023T124900Z/regression-reuse.json` passes at
`evidence/P10/saved-selection-regressions/20261023T131133.729536Z/report.json`
(13:11:33–13:21:41 UTC, 10m08s). Only the unchanged database and permission
prerequisites are reused after every declared input/artifact/native-binary hash
check. The complete project Go closure repair requires fresh controls, metadata,
roads, areas and saved-route native/restart proof. Both shared Chromium workflow
selections pass two cases per base; they retain distinct private read/style/
denial/public-link protection. Lifecycle executes complete CI once and reuses
that exact CI report: all 176 ordinary Go race methods, integration compilation,
vet, module verification, web build and contract checks pass. Eight lifecycle
and five packaging cases pass.

No application source changed during the accepted full matrix or regressions.
The first sandboxed browser launch, separate reviewed focused pass, complete
current matrix, first recording refusal and final recording remain separate.
The shell/closure diagnostic observations are preserved under
`saved-edit-development/20261023T124900Z`; they are not product failures. The
complete matrix took 14m24s; scoped regressions took 10m08s. Focused diagnosis,
initial native validation and immutable provenance/recording are additional,
explicitly retained time. No repository-wide runtime speedup is claimed.

Runtime implementation of this bounded slice is verified. Remaining maps work
is P10-W05 / OG22 live native road/route metadata enrichment/inspection composition
under exact P10-W02/P10-W03/P10-W04 prerequisites, using the existing matching/
correction logic. Full original/authenticated/source/India/operator/device/
production, independent note ACLs/templates/publication and cross-navigation
pending-mutation recovery remain open. No new human upload or whole-unit lessons
is due. Identity/session and source/language/corpus follow-up remain deferred.

### Canonical scoped proof

`python3 scripts/savedselection/record_edits.py` records the scoped canonical
`evidence/P10/P10-W04/manifest.json` and
`evidence/P10/saved-selection-acceptance/20261023T142850.462798Z/receipt.json`.
All 104 browser executions are composed with current native/restart/model/
CI/lifecycle/packaging proof, 100 versioned predecessor continuations and exact
P10-W01/P09-W05/P10-W02 prerequisite history. The first documentation-input
recording refusal remains retained; no old proof is overwritten without its
previous bytes/artifacts and reviewed source delta. Full original scenario
outcomes, source uploads, active releases/resources and independent supplemental
scope remain unchanged. Final preservation/default-product/plan guards follow.

### Idle cleanup audit

The user-authorised on-demand `python3 scripts/maintenance/cleanup.py --docker`
audit passes at
`evidence/maintenance/cleanup-runs/20261023T143309.741603Z/report.json`. It finds no
eligible old owned Docker resources and proposes about 2.5 GB of allowlisted Go/
npm cache and six schema dependency directories. No deletion is applied: about
22 GiB remains free, and the fresh build cache is useful for final verification
and the next slice. The audit preserves all original data/uploads, active
resources/releases, pinned tools, runtime binaries and retained failed/passing
evidence. No global prune or other-project cleanup is performed.

### Final scoped closeout

All runtime, native/restart, model, 104 browser, CI/lifecycle/packaging and final
plan/contracts/default-product/preservation assertions pass in their recorded
scope. The first final guard at
`evidence/P10/saved-selection-final-checks/20261023T143345.600415Z/report.json`
retains one packaging failure: the canonical proof exceeded the unchanged 10 MB
Git-candidate limit. Its exact bytes are preserved in a lossless archive; only
JSON formatting is compacted. Every original input/artifact hash and limitation
remains, with an explicit archival receipt and the observed CP-006 follow-up.
The final selective closeout at
`evidence/P10/saved-edit-closeout/20261023T143800Z/report.json` reuses the unchanged
passed final commands, reruns the failed repository guard, and validates the
affected documentation/execution/proof bookkeeping. No runtime matrix is rerun
for whitespace or completion text. Full OG21/original/product/source/device/
production gates remain open. Next: P10-W05 native enrichment/inspection
composition under exact P10-W02/P10-W03/P10-W04 maps prerequisites. Identity and
source/language/corpus follow-up remain deferred; no new human upload or
whole-unit lessons is due.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 10 to 10. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Independent note ACL/template/publication policy, actual authenticated private-product integration and cross-navigation pending-mutation recovery remain open. Native selected-path save/replacement/recalculation, annotations and public-road enrichment are verified.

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

## Grouped saved-path/enrichment continuation — 27 October 2026

Execution in progress. Mandatory existing-coverage/reuse/runtime preflight is `evidence/acceptance/session/20261027T093122.960964Z/wave-09-preflight.json`. Extend existing native groups and reuse selective actual browser disconnect/alternative/ordered-stop journeys across supported profiles and root/subpath. Exact current Go closure and unchanged075945 archive are pinned; no Java/source/operator or whole-unit gate closes. CP-001/002/005/006/013/014/018/019/021/022/023/024 apply. New distinct-edge enrichment adopts5s,262144responsebytes,32MiB per-request Go allocation budget under existing256MiB fixture cgroup; compare one and128-edge query counts without recording SQL/args. Existing repeated-traversal and cancellation assertions remain. Expected combined native/browser time~10minutes; native road~2minutes.

Grouped continuation verified: native directions parent `evidence/P09/directions-runs/20261027T140311.283349Z/report.json`, sourceclosurecomposition `evidence/P10/saved-edit-native-matrix/20261027T140310.613497Z/report.json`, normalizedprojectrelativeproof `evidence/acceptance/session/20261027T093122.960964Z/saved-group-current-report.json`.40selectivebrowsercells passed with0failures;46capturednative/browsercreations, everymetadata/path/notesnapshot andevent/receipt/path/annotationcountrecovered afteractualDBandprocessrestart. Actualnativewhole-note A/B/shared-edge subset andchangedstops+bicyclepoint/segmenthistorypassed. Actualreferencedroadarchive/revokepreservesindependentcanonicalmetadata; descriptiveavoid/cost/closed/contractormutationdidnotchangetwonativealternatives. Roadenrichment26groups/restart passed `evidence/P10/road-runs/20261027T140133.433092Z/report.json`:128distinctedges,22records,pages20+2,3SQLcallsfor1/128edges,58.854ms,229169responsebytes,26791544Goallocationbytes,within5s/262144/32MiB,actual100mscancellation/recovery. Canonicalprocedure receipts P10-T012/013/028/030/031/032/034/035; no wholeunit/Java/source/productiongate closes.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
Saved-route161532 passes all original native groups and actual database/process restart. A TLS socket closes after committed rename; inactive authority receives404 for identical and changed retries, restored authority gets409 changed-body conflict and exact original receipt200. Domain revision/audit/outbox counts stay unchanged. Existing projection barriers now compare actual authority epochs before/after committed revocation; no note or road callback can project the revoked snapshot, while the immutable path hash remains exact. Fixed principals and synthetic pinned paths remain distinct from Java product acceptance.


## Private projection preintegration implementation — 3 November 2026

Saved-route current-resource rechecks, identity/path-note/reference cleanup and late-response fencing.

Read owner plan/checklist/validation, existing source/suites and the completed
OG01 boundary/oracle lessons. Prerequisite units without completion-only lessons
remain unfinished. CP-001/002/006/018/023/033/037/042/044 apply.
Coverage/runtime preflight, exact source hashes, baseline source snapshots and
retained first failures are at `evidence/acceptance/maps-preintegration/20261103T120349.931197Z/`. Reuse the existing SessionController,
resource APIs, response byte limits and browser inventory helpers; no new
authentication service or Java service/configuration change.

The eight rendered component contracts use mocked transport and no map renderer.
Actual root/subpath Chromium/Firefox/WebKit results and affected shared checks
are recorded in that run's `CURRENT-RUN.json` and `HANDOFF.md`. Historical first
failures and selective retries remain separate. These checks establish only
the stated Maps component behavior; actual Java-derived authority, protected
product mounting, visible map reconstruction and complete original procedures
remain unfinished. No scenario checkbox, whole-unit completion, production
readiness or completion-only lessons file follows from this implementation.


## Route-save/admission Maps slice — 3 November 2026

SaveSelection now participates in private-scope cleanup. Transient access loss hides an uncertain exact command/key for the same account; switch/sign-out discards it. Validation also detects an actor change after offline erased the previous session snapshot. Delayed acknowledgements are fenced. A fresh valid session is required before reopening; unsaved creations have no persisted resource probe, and the create handler retains current create permission/receipt authority. Tests use actual components with explicit mock transport; normal Java/native save-and-open and complete original style/reload composition remain pending.

Read owning plan/checklist/validation and actual retained prerequisite records;
CP-001/002/006/007/017/018/022/023/033/037/042/044 apply. Coverage/runtime selection
and reuse review: `evidence/acceptance/save-admission/20261103T135708.239102Z/coverage-runtime-preflight.json`. Existing control,
worker, domain and receipt assertions are reused rather than replaced. The new
admission test boundary and pending-write transition cases are distinct. One
heavy browser fixture ran at a time; no full load, country build or P13 timing
retry was launched.

Final checks:102 browser cells (17 contracts,3 pinned browsers,2 paths),68 Go
race methods (8 admission,51 HTTP,9 routing),67 client models and shared short
gates pass. Initial empty-query guard failure and premature-release browser
fixture failure remain separate from selective/current passes. Exact source
hashes, inert snapshots, cleanups and remaining original assertions are in
`evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`. Originaldelta0;407/507scoped,68/168delivery,36Mapsremain.
Original procedures and whole-unit status remain unfinished. No completion-only
lessons file, new human input request, production rating or Java change is due.


## Saved-route edit/creation denial recovery preflight — 3 November 2026

Read OG21 plan/checklist/validation, exact P10-W01/P09-W05 current store/parser/
receipt interfaces, OG24/OG29 original criteria and actual OG01 lessons. Shared
CP-001/002/006/007/010/012/018/022/023/033/037/042/044 apply. Existing scope tests
cover polling/revocation and late loads; the new direct403rename case reproduces
loaded identity remaining visible at500ms. Typed finite denial status now drives
existing scope cleanup for edits/creation; exact pending command remains hidden
for its original account until fresh session/current route checks permit explicit
retry. Actor changes/offline gaps discard pending commands; current revision
changes do not silently destroy a possibly committed command. Direct parsers and
safe messages/byte bounds are reused. Mutation receipts must match the requested
existing route. Fields/annotations/map clear immediately; logs exclude private
names, paths, keys, ETags, geometry and arbitrary errors.

Four new cases extend the existing private-projection fixture, with six existing
shared route/creation/metadata regressions (10contracts×3browsers×root/subpath).
Creation fixture also composes actual SaveSelection+SavedRoutePanel: a successful
explicit retry opens its receipt only after a validated current read; unresolved
edits cannot be replaced. Node transport extends the existing workflows suite
once; explicit fixed Vite base is model fixture configuration, not a new runtime.
The pinned Node strip-only toolchain refused a parameter-property constructor;
ordinary explicit field assignment fixes it. First failure is retained.

The existing native denied/late-path workflow is extended with rename denial,
current check, exact body/key/ETag retry, persisted name/revision and unchanged
path bytes. First native retry hit404because its owning fixture mounted only
ReadHandler. Current fixture composes the existing Store/Handler/Selections with
its same fixed principal; no default/private product or Java component is mounted.
Original read-only fixture proof stays historical. Final native selection reuses
current tiny archive with exact hashes, no map/image rebuild, source download,
long load or P13 retry. Browser fixtures stay serial; scoped shared checks follow
grouped changes. Expected component1-2minutes/base, native2-4minutes.

Coverage/runtime/current evidence:`evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/`. Actual Java-derived product and full
P12-T002/XC-T022 original variants remain pending; original counts unchanged.
No whole-unit lessons file or new human input is due.


## Saved-route edit/creation recovery verified — 3 November 2026

Coverage/runtime, actual prerequisites and unique test review are
`evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/coverage-runtime-preflight.json`; CP-001/002/006/007/010/012/018/022/023/
033/037/042/044 apply. Direct known denial status clears route representations
without consuming invalid/oversized error content. Exact command stays quarantined
for its original account until fresh session/current-route check and explicit
retry. Account changes/offline gaps discard it; changed current revision alone
does not prove the command failed. Successful creation receipt opens through a
current validated read unless another unresolved edit protects its target.

60 current component cells pass over3pinnedbrowsers/root+subpath:4new contracts
and6distinct prior route/creation/metadata regressions. Real reference canvas
pixels/source checks and explicit mock transport stay separate from native
PostGIS persistence. The existing native workflow now composes the existing
saved-route write/read handler in its owned fixed-principal fixture. One native
browser case verifies denied name edit, current access, exact key/body/ETag,
persisted name/revision and unchanged path JSON.16area race methods/10native
schema/workflow cases pass.71client models and current build/E2E compiler plus
shared contracts/doctor pass. Node type-strip refusal, read-only fixture404and
old hidden-reference UI assertion are retained with their actual corrections;
pre-final successful native proof stays separate from the final changed-source
run. No automatic mutation retries or weakened original assertions.

Proof:`evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md`. Exact final input/artifact hashes have zero drift;
actual native/component screenshots reviewed. Successful owned servers/database/
client/map fixtures/runtimes/exports cleaned, failed/intermediate evidence retained.
Originaldelta0;407/507scoped,68/168delivery,36Mapsremain. Original Java/product/
full representation and whole-unit/production gates remain open; no new human
input, source/release activation, P13 retry or completion-only lessons file.


### 4 November 2026 — discard permanently denied retained work (in progress)

Read current owner plan/checklist/validation and current same-account command/quarantine evidence; retain actual prerequisite and OG01 lesson boundaries. Shared CP-001/002/006/010/018/022/023/044 apply. Exact original P12-T002/XC-T022 acceptance is unchanged. Coverage/preflight: `evidence/acceptance/five-hour-maps/20261103T192905Z/explicit-discard-preflight.json`. Add explicit local-only discard while keeping private fields hidden; fresh checked reopening must not reissue the discarded operation or claim its server outcome rolled back.

### Saved-route local discard and private camera quarantine verified on 4 November 2026

A discarded uncertain creation gets a new key on the next fresh attempt. Native workflow verified camera isolation while the approved path is rendered and checked restoration of the earlier public camera. The original Java-derived scenario remains open. [Run report](../../../evidence/P12/workflow-runs/20261103T205438.149554Z/report.json).
