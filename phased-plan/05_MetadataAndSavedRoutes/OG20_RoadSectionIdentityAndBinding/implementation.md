# OG20 — Actual road identity and binding implementation

## Small-agent batch 2 client assertions — 25 October 2026

Coverage/reuse preflight: reviewed the current owner plan/checklist/validation,
P10-W01/P02-W05/P09-W04 prerequisite observations, OG01 boundary/oracle lessons,
shared automation/pitfalls and the actual road client/browser assertions.
Applicable IDs: CP-001/002/005/006/007/014/018. J01/J02 from the
[receiving-agent report](../../../docs/development/agent-handoffs/2026-10-24-small-jobs-batch-2/RESULTS.md)
add a distinct pure `roadPage` response-contract test: exact 0/19/20/21 counts,
duplicate identity, valid/invalid cursors and independently measured 256/257-byte
UTF-8 labels. Existing fraction/geometry/snapshot tests do not assert these
response cases; the separate test provides clear failure diagnosis. Reuse the
existing fixtures/imports and combine label checks into that same new test.

Selected command: `node --test tests/roads/client.test.mjs`, once on pinned Node
v24.16.0; the entry point already includes OG19 recorder tests. Expected runtime
under ten seconds, an estimate. Contract/plan/execution and proof-integrity checks
follow. No application, native or browser source changes; retain historical
native/browser results with exact sources and scope rather than rerunning their
matrices. Test-only proof continuations must preserve prior bytes and every
unaffected input/artifact. Original/full-package and production gates stay open.
Baseline: `evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z`.

Both reviewed patches applied without source drift. The single Node invocation
passes six tests, zero failures/skips, in 0.260 seconds. J01/J02 share one new
client contract; J03/J04 extend the existing recorder methods. All 231 inventoried
runtime sources are unchanged. The 150-manifest inventory preserves every prior
proof byte; three affected proofs receive explicit test-only continuations.
The continuation audit takes 141.815 seconds of source/artifact hashing, with no
native/browser execution. [Node report](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/node-models.json)
and [continuation receipt](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/continuations/receipt.json).
Final consistency checks are recorded separately in that run's integration report.

Final consistency passes: 75 plan checks, execution integrity, contract consistency,
whitespace and exact source/proof preservation. No work/scenario status, active
release/resource or main next action changed. The [complete receipt](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/report.json)
retains actual commands, elapsed time, source hashes and preparation failures.


## Native catalogue breadth preflight — 23 October 2026

The current owner/checklist/validation, exact P10-W01/P02-W05/P09-W04
proofs and prerequisite observations, OG01 lessons and common pitfalls were
reviewed. Applicable IDs: CP-001/002/005/006/007/009/018. Baseline:
`evidence/P10/road-selection-baseline/20261023T081622.970744Z`.

Coverage mapping before test edits:

| Changed contract | Existing coverage | Decision |
| --- | --- | --- |
| Explicit single directed catalogue edge | `TestNativePairRequiresExactTopologyAndExplicitGrouping` already rejects absent/contradictory topology | Extend its table for forward-only/reverse-only selection; native opposite topology must still be uniquely verified. A truly missing opposite remains review-required. |
| Closed native physical edge | `TestCurvedCatalogIndependentArcAnchorAndClone`, `TestCurvedCatalogBoundsAndPairGeometry`, direction/point/repeated/whole-road tests | Extend the curve bounds test for invalid closure; add a distinct loop matching contract for coincident endpoints, nonzero full traversal, seam continuity and repeated occurrences. |
| Native one-way and loop observation/fraction bridge | `TestNativeRoadBridge` builds one graph and verifies curved forward/reverse paths | Extend that same graph and inventory with owned one-way/loop subcases and retained native output; reuse setup and keep native routing legality separate from catalogue topology. |
| Durable breadth selections and recovery | `NativeCurvedCatalogPersistenceAndExactPathMatch` and native recovery | Extend the existing native persistence/recovery helper with breadth fixtures; no second DB setup. |

Planned incremental gates: focused road/bridge/graph Go race checks (existing
native probe), one capped tiny graph build/native inventory, one road-store
inventory with actual database/process restart, repository-wide Go race/vet,
contracts/plan/execution and exact proof integrity. Expected runtime is 8–15
minutes from recent native/road/CI reports, excluding diagnostic retries and
evidence composition. Full original acceptance gates remain open. No web,
HTTP, SQL migration or product mount is planned to change, so the existing
980 browser executions retain historical scope; browser matrices and unrelated
DB/provider/lifecycle inventories will not be automatically repeated. Full input
closures and historical hashes remain intact; every affected predecessor proof
requires an exact source diff and a scoped continuation, not an exact-current
runtime-reuse claim. Shared prerequisite proofs are checked once per immutable
manifest/artifact key. No measured speedup is claimed.

## P10-W02 maps/domain engineering — 21 October 2026

The unmounted Go routing-domain engineering slice is verified with current native/restart and affected regression evidence.
P10-W01, P02-W05 and P09-W04 engineering prerequisites, their actual owner records,
shared specifications, automation rules and OG01 observed boundary/oracle lessons
were read. Those prerequisite units remain open and have no whole-unit lessons.
Original scenarios, source documents and active releases/resources are preserved.

`internal/roads` implements explicit durable road assets and section identities,
whole-road grouping, ordered section/interval selection and zero-radius point
scope. Integer canonical-edge millionths and decimal-string uint64 IDs preserve
precise partial/directional bindings. Physical segment keys, graph nodes,
carriageways and levels prevent name/proximity/crossing transfers. Reverse
fractions and repeated path occurrences retain traversal order. A selection pins
graph/profile/catalog hash and explicit-selection/anchor evidence. Noisy traces and anchor
mismatches persist as private `review_required` candidates and cannot match.
Confidence never approves a guess. Catalog and selection constructors clone input.

Migration 0016 adds routing-owned authority/grant/audit/outbox/retry tables and
private assets, sections, immutable revisions and operator-configured catalogs.
`access.NewRouting` statically qualifies the existing permission SQL. Default
spatial construction retains its prior queries/rules; domain effect transactions
are unchanged. Routing gets no spatial private access and cannot approve actors
or mutate catalog/revision bytes. Head guards prevent publication or incoherent
revisions. Current actor/resource/road checks, exact-key retries, revision
preconditions and atomic effects use the existing locked transaction contract.
Reads recheck both road and section authority. See [the reusable guide](../../../docs/development/ROAD-BINDINGS.md).

## Verification

- `make roads-test`: [current report](../../../evidence/P10/road-runs/20261021T103452.771725Z/report.json). Seven ordinary race methods, nine native inventories and actual database/process restart pass. Earlier passing runs are retained; boundary-test additions and the recovery-client cleanup guard motivated the later runs. No failed application run occurred.
- Contract tests freeze independent partial/reverse/point/endpoint/repeated occurrences, explicit grouping, graph/profile/catalog refusal, flyover/carriageway/node isolation, exact large-ID replay and caller immutability. L−1/L/L+1 cover 1024 edges, 128 spans, 65,536 actual serialized bytes, 128-byte IDs, integer fractions and confidence. Anchor checks exercise both sides of the declared 2-metre policy; numerical exact-threshold equivalence is not asserted.
- Native tests execute current routing grants/revocation/replay denials, concurrent identical commands and competing edits, immutable history, graph-switch refusal/review, SQL domain/privilege/head/publication guards, injected audit failure, cancelled blocked SQL, successful recovery, failed outbox delivery and pool release.
- `python3 scripts/implementation/regress_roads.py`: [current report](../../../evidence/P10/road-regressions/20261021T103222.188195Z/report.json). Six database inventories/sixteen migrations, CI (130 active plus four retained-baseline Go race methods), ten permission, ten control, nine metadata plus restart, six draft/nine geometry/twelve revision area inventories plus restart, eight lifecycle and five packaging cases pass. The metadata schema observation method is skipped in CI and separately passes in metadata-test.
- [Canonical W02 proof](../../../evidence/P10/P10-W02/manifest.json) and [recording receipt](../../../evidence/P10/road-acceptance/20261021T103807.533635Z/receipt.json) retain source/binary/image/artifact hashes, reviewed shared-authority diffs, exact previous source snapshots and 86 versioned predecessor proof continuations. Existing migrations 0001–0015 are unchanged; only two test catalogues advance migration counts/next injected versions, and Makefile appends roads-test. Original source/scenario/resource state is preserved.
- [Browser input preservation](../../../evidence/P10/road-browser-preservation/20261021T103453.898339Z/report.json) verifies 67 retained inputs. No new rendered flow is introduced or claimed. Road and metadata product HTTP remain unmounted.

## Remaining acceptance and next action

This bounded catalog uses synthetic straight-edge primitives. Actual-engine
catalog import/curved-edge segmentation/native fractional compatibility and road
selection UI remain open. W04 owns durable saved-path annotations; W05 owns
permission-filtered metadata enrichment and record deduplication; W06 owns graph
rebinding jobs, review/correction and import/export. W02 verifies graph-switch
refusal and historic preservation, not a successful split/merge rebinding job.

The original complete scenario procedures remain unrun. Domain observations are
supporting evidence, not full T008–T019/T032 or XC-T005 acceptance. Authenticated
product/private integration, actual sources/India, physical devices and production
remain open. No new human upload/action or whole-unit lessons file is due.
Identity stays deferred; source/corpus/language follow-up stays parked.

Next safe maps work is P10-W03 / OG19 metadata editor
forms, optional schema builder, history, effective dates and maps-only publication
under P10-W01/P06-W04 engineering prerequisites. This continuation does not start it.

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

## Native curved catalogue and fraction bridge — 23 October 2026

The exact P10-W01/P02-W05/P09-W04 prerequisites, maps completion review, owner
plan/checklist/validation, current source and common pitfalls were read before
work. Applicable prevention: CP-001, CP-002, CP-005, CP-006, CP-007, CP-008,
CP-009 and CP-017. P10-W02 and OG20 remain in progress; full original assertions
and whole-unit lessons remain open.

`roads.Edge.Shape` adds bounded canonical polylines while preserving the existing
endpoint contract and absent-shape legacy serialized bytes. Curve anchors follow
cumulative segment distance; exact nodes/directions/carriageways and matching
rules retain their earlier behavior. `roadnative.Import` requires explicitly
configured opposite native edge IDs and durable grouping, exact full shape/way/
node agreement and graph/profile/source pins. It never groups by name or proximity.
Missing opposite/loop forms fail closed for review; broad enumeration is open.

`Lease.InspectRoadPath` cross-checks the unchanged strict JSON edge walk against
locked native protobuf shape/IDs/fractions. JSON's rounded partial percentages
are not used for binding. All fourteen generated files match the prior P02
3.9.1 lock exactly; the same pinned protobuf Go dependency is promoted into the
application module with its checksum and original licence. Native float32
fractions convert to physical-edge millionths by nearest rounding, preserve
reverse order and reject collapsed spans. Duplicate input vertices retain aligned
compact geometry indices. The adapter stays unmounted.

- `python3 scripts/roadnative/probe.py`: [current native run](../../../evidence/P10/native-road-runs/20261023T020329.367850Z/report.json), tiny self-authored L-shaped road and separate crossing flyover, exact current source/graph/binary pins and actual engine observations. The selected forward span is 123403–873543 ppm; the reverse span retains 873543–123403. Current profile mismatch is refused. Earlier passing engineering runs retain their earlier source inventories.
- `python3 scripts/roadnative/bounds.py`: [independent vertex/golden oracle](../../../evidence/P10/native-road-bounds/20261023T021859.820734Z/report.json), valid 8191/8192/8193 total vertices and exact literal legacy canonical bytes. Ordinary Go tests separately cover 255/256/257 per-edge vertices, malformed/disagreeing curves, caller immutability, exact uint64 IDs, protobuf fraction/geometry/ID/direction refusals and duplicate indices.
- `GOMAXPROCS=2 python3 scripts/implementation/probe_roads.py --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results`: [current 23 native inventories and restart](../../../evidence/P10/road-runs/20261023T023255.269883Z/report.json). The runner verifies the native report/result hashes and records that exact consumed run. Its explicit durable-group fixture remap preserves native topology/fractions. Actual routing-owned store reads/immutable bytes, exact path match/reverse isolation and real database/process restart pass, alongside existing metadata/enrichment/correction inventories.
- `GOMAXPROCS=2 python3 scripts/implementation/regress_roads.py --resume evidence/P10/road-regressions/20261023T022026.699565Z/report.json`: [all eight affected groups](../../../evidence/P10/road-regressions/20261023T022535.085231Z/report.json), exact-current reused reports plus completed lifecycle/packaging. Database, 174-method CI, permissions, controls, metadata, canonical areas, eight lifecycle and five packaging cases pass. Unchanged browser checks retain historical P12-W05 scope; no new rendered flow is introduced.
- `python3 scripts/roadnative/record.py --baseline evidence/P10/native-road-baseline/20261023T013753.457765Z --native evidence/P10/native-road-runs/20261023T020329.367850Z/report.json --roads evidence/P10/road-runs/20261023T023255.269883Z/report.json --regressions evidence/P10/road-regressions/20261023T022535.085231Z/report.json --bounds evidence/P10/native-road-bounds/20261023T021859.820734Z/report.json`: [canonical composition](../../../evidence/P10/native-road-acceptance/20261023T023406.333607Z/receipt.json) versions 102 predecessor proofs and retains exact before/diffs, first failures, original W02 artifacts and current compiled closure. No installed migration or service mount changes.

### Observed first attempts and review corrections

The [first durable seed run](../../../evidence/P10/road-runs/20261023T020011.315047Z/report.json)
passed native catalogue storage and matching before its Point seed was refused by
the existing LineString-only engineering fixture column. The seed now uses the
existing type; no schema/assertion was relaxed. Code review also aligned compact
protobuf geometry indices for consecutive duplicate input vertices and clarified
that the road-store report consumes the exact hashed native run.

The [first default-concurrency CI](../../../evidence/P03/ci-runs/20261023T020757.333722Z/report.json)
retains area-HTTP timeout/busy and 10 ms release-pool acquisition failures. Both
[unchanged focused checks](../../../evidence/P10/native-road-ci-diagnostics/20261023T021332.503774Z/report.json)
passed, then [complete CI with GOMAXPROCS=2](../../../evidence/P03/ci-runs/20261023T021416.179237Z/report.json)
passed. Host load was observed; causation is not proved. No application deadline,
assertion or affected area/release-pool implementation was changed for the retry.
Missing pinned Keycloak and Valkey/Caddy setup images were restored from exact
configuration digests. Their failed setup reports remain distinct; no missing-
dependency attempt counts as an application pass.

### Authorized cleanup and remaining work

The user authorized the exact disposable-cache list and old MapsService Docker
fixture cleanup on 23 October. [The applied receipt](../../../evidence/maintenance/cleanup-runs/20261023T014716.513580Z/report.json)
records 37 directory removals and one 46-hour-old unused labelled test volume,
with observed free-space increase 10.24 GB. All original data/uploads, retained
failed evidence and other projects' volumes remain. [Reusable cleanup](../../../docs/development/CLEANUP.md)
uses an allowlist, canonical references, process/mount checks, ownership/age/use
checks and six safety regressions. Docker metadata capture excludes environment
and driver secrets. The [final idle audit](../../../evidence/maintenance/cleanup-runs/20261023T023220.781709Z/report.json)
passes with no eligible old Docker resource; fresh useful Go cache is retained.
No global prune, background schedule or production/data release is introduced.

Next safe work is P10-W02 rendered explicit road selection using this bridge.
General catalogue enumeration/missing-opposite/loop breadth, saved-path UI/native
enrichment/control/release composition, full original scenarios, actual-source/
India/operator/device/production acceptance and identity/session integration
remain open or deferred. The old maps review remains historical evidence; this
checkpoint supersedes its selected-but-not-started native-bridge instruction.
No new human resource or whole-unit lessons file is due.


## Rendered road selection — 23 October 2026 (verified supporting scope)

The current checkpoint selects this maps-only slice under exact P10-W01,
P02-W05 and P09-W04 engineering prerequisites. The current plans, prerequisite
records and canonical manifests, OG01 observed lessons and shared pitfalls were
read. Applicable prevention: CP-001, CP-002, CP-003, CP-005, CP-006, CP-007,
CP-009, CP-010, CP-011, CP-012, CP-013, CP-014 and CP-017.

`roads.Handler` remains unmounted in product binaries. A trusted in-process
principal drives routing-owned current authority; an isolated fixture mounts it
for the actual rendered workspace. Its catalogue pages filter authority before
LIMIT and restrict edges to the explicitly chosen durable road group. Exact
full catalogue/graph/profile pins, strict duplicate/unknown/trailing JSON,
uint64 string IDs and exact anchor array dimensions protect previews and saves.
The browser retains decimal percentages as integer millionths, ordered directed
spans, point radius zero and physical-segment direction. Product identity and
source admission stay deferred.

### Retained development attempts

- The Node loader refused a TypeScript parameter property; the existing explicit
  property/assignment pattern fixes it. [Original](../../../evidence/P10/road-selection-development/20261023-wire/model-first.stderr) and
  [corrected model checks](../../../evidence/P10/road-selection-development/20261023-wire/model-corrected.stdout) remain separate.
- [First browser wrapper](../../../evidence/P10/road-runs/20261023T031220.006233Z/report.json)
  inherited the Linux cross-build environment in a host Go race step. The nested
  browser process now uses the host build target, matching the existing metadata
  harness. Its no-rendered-writes fixture failure is a consequence of no browser
  starting, not successful product evidence.
- [Second setup](../../../evidence/P10/road-selection-browser/20261023T031344.777641Z/report.json)
  lacked the exact pinned Martin image. The [digest-locked pull](../../../evidence/P10/road-selection-development/20261023-wire/martin-pull.stdout)
  restores it without changing the pin. No missing-image run counts as acceptance.
- [Sandbox launch failure](../../../evidence/P10/road-selection-browser/20261023T032237.601308Z/report.json)
  stopped Chromium before page assertions. The permitted host execution path
  retains sandbox policy inside the isolated pinned browser; the first failure
  and later invocation remain separate.
- [Initial host browser run](../../../evidence/P10/road-selection-browser/20261023T032340.511770Z/report.json)
  passed curved save/reload/style pixels and reverse/point/whole scope cases.
  Its keyboard case failed with `INVALID_ROAD_SELECTION`; the fixture selected
  no committed reverse option before adding the next interval. The correction
  commits the native dropdown and independently checks its backing percentages.
  Focused and full current verification remain required.

Source snapshots use inert suffixes. Every browser creates its own sections
through rendered controls in an owned database; retained native catalogue and
fixed principals are fixtures, not authenticated product or fresh native routing
per browser action. No original scenario outcome, active release/resource,
source document/upload or whole-unit lessons is changed.


The [focused four-case retry](../../../evidence/P10/road-runs/20261023T032809.328856Z/report.json)
passes ordered/keyboard activation, invalid/stale/malformed refusal, actual
commit/lost reply/idempotent retry, and cancellation/denied projection. Its
browser-created selections also pass real database/process restart. Native
selects use `selectOption` with independent direction/fraction checks; button
activation is separately exercised by keyboard. The [earlier Enter attempt](../../../evidence/P10/road-selection-browser/20261023T032514.150455Z/report.json)
did not commit a native reverse option and is not promoted to a keyboard pass.
The injected error response now preserves the independent no-store audit.

The [first full matrix](../../../evidence/P10/road-selection-matrix/20261023T032955.417064Z/report.json)
passes all 18 desktop assertions before Android emulation exceeds a new default
seven-second map-readiness expectation. Existing map/area/compatibility suites
already use an explicit 25-second readiness budget; this selector now uses that
same bound. No application request, action or storage deadline changes. The
[focused Android curve case](../../../evidence/P10/road-selection-browser/20261023T033440.638606Z/report.json)
passes save/reload and exact clipped pixels/style recovery. A separate full
current matrix remains required. The recorder starts body capture at response
arrival and records header checks independently even when body diagnostics fail;
application SHA-256 and independent native storage assertions still apply.


The [second full matrix root](../../../evidence/P10/road-selection-browser/20261023T033627.029692Z/report.json)
passes all 30 browser assertions. Its unchanged global resource-preservation
check fails when concurrent required lifecycle validation removes six of its
own containers. [Exact ID reconciliation](../../../evidence/P10/road-selection-development/20261023-resource-concurrency/report.json)
matches all six to that lifecycle's owner-checked reset. This is a harness
scheduling error, not a passing wrapper or evidence of unrelated cleanup.
The native regression set has completed; a separate serial root/subpath matrix
now runs with other fixture inventories idle. No assertion or preservation rule
is relaxed, and the first report remains failed.


The [fresh serial matrix](../../../evidence/P10/road-selection-matrix/20261023T034119.448866Z/report.json)
passes **60/60** root/subpath browser cases, five pinned desktop/emulated-mobile
projects per base, with no retry/skip/flaky/unexpected result. Both wrappers
pass all 25 road/metadata/correction/native/strict-HTTP/rendered inventories,
independent browser-created canonical byte capture and actual database/process
restart. [All eight native regression groups](../../../evidence/P10/road-regressions/20261023T033043.079594Z/report.json)
pass with explicit exact-current reuse and fresh CI/lifecycle/packaging.
The [shared regression composition](../../../evidence/P10/road-selection-regressions/20261023T034157.561208Z/report.json)
is still running; canonical proof and final closeout remain pending.


The [110-cell compatibility matrix](../../../evidence/P12/compatibility-matrix/20261023T034614.566868Z/report.json)
passes with the selector present. The [initial shared workflow root](../../../evidence/P12/workflow-browser/20261023T035937.112896Z/report.json)
passes 19 cases, then its independent page-error audit records a WebKit
`auth/session ... access control checks` event during rapid hostile-link
navigations. All eight captured anonymous session replies were HTTP 200; current
`SessionController.refresh` already catches fetch failures. The cause of that
browser event is unconfirmed. The [unchanged focused WebKit retry](../../../evidence/P12/workflow-browser/20261023T040709.709076Z/report.json)
passes all original assertions and page-error/privacy audits. No identity/session
code, permission, deadline or assertion changes; that work remains deferred.
First and selective attempts are retained separately from the resumed full matrix.


Both map matrices (120 cells) and postal matrices (80) pass. The [search setup](../../../evidence/P11/ui-runs/20261023T043902.974668Z/report.json)
stopped before application/browser work because its exact pinned Nominatim image
was absent. [The restored image inspection](../../../evidence/P10/road-selection-development/20261023-wire/nominatim-image-inspect.stdout)
confirms linux/arm64 and the unchanged digest. The first pull command mistakenly
specified amd64; the runner's actual arm64 configuration was then inspected and
used, with both pull logs retained. No image/source pin changed.

A [pre-resume tooling review](../../../evidence/P10/road-selection-development/resume-composition/report.json)
also caught duplicate `--resume` arguments that would discard the combined native
reuse map. The wrapper now merges partial browser children with fresh native
lifecycle/CI/packaging references before passing one reuse map. Exact former bytes
and a diff are retained. No already-passed product flow is repeated for this
orchestration correction; remaining failed/missing children must execute normally.

The search/directions matrix subsequently passes all 160 browser cells. The
[first area editor root](../../../evidence/P08/editor-browser-runs/20261023T050201.712076Z/report.json)
passes nine Chromium cases before its repeated style/teardown case exceeds the
existing six-second click-stability bound. It fails before its first resource
sample; this does not demonstrate a memory leak. The
[unchanged focused retry](../../../evidence/P08/editor-browser-runs/20261023T050920.554995Z/report.json)
passes all eight cycles and the original listener/worker/canvas/heap/DOM bounds.
The [separate fresh full root](../../../evidence/P08/editor-browser-runs/20261023T051225.429487Z/report.json)
passes all 50 cases with no skips, retries, flaky or unexpected outcomes.
No application code, existing action deadline or assertion was changed.
[The retained diagnosis](../../../evidence/P10/road-selection-development/area-teardown/report.json)
keeps first, focused and full attempts distinct. The current
[serial continuation](../../../evidence/P10/road-selection-regressions/20261023T051149.775390Z/report.json)
reuses completed exact-current children and collects the remaining shared gates.

### Regression overlap review requested during validation

The user asked whether overlapping checks can be merged to reduce run time.
The [read-only source review](../../../evidence/P10/road-selection-development/regression-overlap/report.json)
finds repeated model/race/build/asset prerequisites across feature/base wrappers,
whole-web fingerprints that invalidate every suite, and overlapping keyboard and
public-link journey steps with distinct remaining assertions. The recommended
next efficiency change is shared immutable prerequisite evidence and reviewed
change-based selection, plus assertion-mapped journey consolidation. Similar
idempotency/cancellation tests for different domains remain distinct contracts.
No test/input is changed during this in-flight inventory, no coverage is dropped
and no runtime improvement is yet measured. A selective gate must remain
explicitly selective; original full acceptance and exact-current proof remain
separate requirements.

The user then explicitly required this lesson in memory and every future phase/
session. Root `AGENTS.md`, the shared automation preflight and the phased-plan
index now make the coverage/reuse/runtime review mandatory; CP-018 records the
observed over-expansion and prevention. Existing owner plans already refer to
that shared automation rule, so all phases inherit it without regenerating their
checked documents. The two original source documents and supplemental tracker
remain unchanged. This is a governing-policy update during validation, not a
test reduction or fresh acceptance claim.

### Verified inventory, recording and closeout

The final [serial continuation](../../../evidence/P10/road-selection-regressions/20261023T051149.775390Z/report.json)
passes all five required compositions. Its complete shared inventory passes 16
groups; both area editor matrices total 100 cases, saved-area matrices 120,
metadata matrices 90, and foundation 70. Together with compatibility 110,
workflows 70, map 120, postal 80 and search/directions 160, these are **920 shared
browser executions**. The separate selector matrix supplies 60 more, for **980**
accepted executions, with no skips/flaky/unexpected results. The earlier failed
attempts and unchanged focused retries do not increase the acceptance count.

All eight native regression groups pass, with current CI's 174 Go race methods,
eight lifecycle cases and five packaging cases. Both road wrappers pass 25
inventories, strict actual HTTP authority/body/pin checks, independently captured
browser-created canonical sections and byte-exact database/process restart.
The [visual review](../../../evidence/P10/road-selection-visual/20261023T034830.452553Z/report.json)
inspects accepted desktop curve/whole-road and Android-emulated layout images.
It is bounded visual/emulation evidence, not physical-device acceptance.

Executed composition command:

```sh
python3 scripts/roadselection/record.py \
  --baseline evidence/P10/road-selection-baseline/20261023T025829.322753Z \
  --matrix evidence/P10/road-selection-matrix/20261023T034119.448866Z/report.json \
  --regressions evidence/P10/road-selection-regressions/20261023T051149.775390Z/report.json \
  --visual evidence/P10/road-selection-visual/20261023T034830.452553Z/report.json
```

The [passing receipt](../../../evidence/P10/road-selection-acceptance/20261023T054344.215313Z/receipt.json)
records 980 browser executions and versions 106 predecessor proofs with exact
previous manifests/source diffs and continued historical scope. Governing
AGENTS/automation policy changes are distinguished from application changes.
The [canonical P10-W02 proof](../../../evidence/P10/P10-W02/manifest.json)
retains first failures, native/browser/model/visual artifacts, current input and
artifact SHA-256 values. Full W02 and original scenario statuses remain open.

The serial broad shared sweep ran from 03:41 to 05:42 UTC, including setup and
retained failure/retry intervals; this observation is not a consolidated-runtime
benchmark. Repeated prerequisites and whole-web invalidation explain avoidable
work; CP-018 and the mandatory preflight govern the next slice. No test merging
or reduced regression claim is made for this current inventory.

At the idle boundary, `python3 scripts/maintenance/cleanup.py --docker` passes
[its audit](../../../evidence/maintenance/cleanup-runs/20261023T054530.902485Z/report.json).
No old eligible Docker resource is proposed; zero resources/directories are
removed. About 25.06 GB free is observed. Fresh useful Go/npm caches are retained;
no apply/global prune is needed. Original data/uploads, failed proof and active
resources/releases remain preserved.

Final integrity command:

```sh
GOMAXPROCS=2 python3 scripts/roadselection/finalize.py \
  --baseline evidence/P10/road-selection-baseline/20261023T025829.322753Z
```

Its immutable result is referenced by `road_selection_final_evidence` in
`execution/STATE.json` and `execution/CHECKPOINT.json`. It builds the current
default routing/edge services to check road endpoints remain unmounted, runs
coverage/plan/contracts/execution/syntax/repository/doctor checks and verifies
all canonical proof hashes plus source/upload/scenario/resource preservation.
The command's actual output controls its result; documentation alone does not
establish a pass.

Next safe implementation remains P10-W02 / OG20 general native catalogue breadth:
one-way/missing-opposite/closed-loop forms on tiny owned graphs under exact
P10-W01/P02-W05/P09-W04 maps prerequisites. Downstream native saved-path,
enrichment/control/release composition and complete original/source/India/
operator/device/production acceptance remain open. Identity/session and further
source/language/corpus work stay deferred. No new human upload or whole-unit
lessons is due.

## Native catalogue breadth closeout — 23 October 2026

The bounded breadth change is verified in unmounted engineering scope. The
preflight above maps each added assertion to existing coverage. CP-013 also
applies: inspect the pinned dependency's actual representation before assuming
correlated edges enumerate physical topology. No web/HTTP/SQL migration/product
mount changes were needed. The existing browser parser still refuses a single
closed physical edge; this explicit downstream gap is not promoted by native
support or by historical selector proof.

`roadnative.Import` now permits an explicitly omitted selected direction while
requiring a unique native opposite with exact way/shape/direction/node context.
It preserves the stable physical-segment key and refuses missing/ambiguous
native evidence. Catalogue-only `/locate` uses `ignore_oneways=true`; normal
routing/path options retain `false`. This is topology inspection, not a route
permission. The actual native reverse tests require `ErrNoRoute`, not just any
error. Closed catalogue shapes require consistent coincident node/coordinate
endpoints and nondegenerate retained vertices. Full spans, canonical 0/1 seam
points and repeated occurrences remain distinct.

Observed failures and corrections:

- [First native run](../../../evidence/P10/native-road-runs/20261023T082125.349473Z/report.json):
  the car-correlated output omitted one-way opposites and the engine split the
  source loop into two curved edges. The corrected native test checks its actual
  node cycle; independent Go fixtures separately cover a single closed edge.
  The pinned upstream [locate serializer](https://github.com/valhalla/valhalla/blob/3.9.1/src/tyr/locate_serializer.cc)
  and local protobuf/profile options were inspected. CP-013 records the recurrence.
- [First durable run](../../../evidence/P10/road-runs/20261023T082327.140244Z/report.json):
  inserting one partial catalogue per road conflicted with the existing unique
  graph/profile registry. All fixture roads now share one combined catalogue;
  no schema/uniqueness rule changes. CP-001 records this fixture recurrence.
- A final provenance review found that the optional breadth files should be
  hash-checked before invoking the store fixture, alongside the original
  catalogue/path files. The wrapper now requires both breadth files and verifies
  their exact native report digests. Only that short wrapper was repeated;
  unchanged native graph, bounds and shared Go proof were reused exactly.

Executed current validation:

```sh
GOMAXPROCS=2 python3 scripts/roadnative/probe.py
python3 scripts/roadnative/bounds.py
python3 scripts/roadnative/validate.py
GOMAXPROCS=2 python3 scripts/implementation/probe_roads.py \
  --native-bridge evidence/P10/native-road-runs/20261023T082453.521482Z/results
```

The [current native run](../../../evidence/P10/native-road-runs/20261023T082453.521482Z/report.json)
passes existing curve/reverse/profile checks and forward-only, reverse-only and
closed-source-loop cases on one tiny owned graph. Native one-way fractions fall
within the independent quarter/three-quarter bounds. Actual native loop
traversal follows both directed curved edges. The [current road wrapper](../../../evidence/P10/road-runs/20261023T083254.810658Z/report.json)
passes **25** road/metadata/correction/native/HTTP inventories plus actual database
stop/start and a separate recovery process. Native canonical selections and
matches survive restart. Its [earlier pass](../../../evidence/P10/road-runs/20261023T082552.283634Z/report.json)
precedes the provenance-only wrapper strengthening and remains distinct.

The [shared Go gate](../../../evidence/P10/native-road-shared/20261023T082553.416027Z/report.json)
passes all **175** top-level race methods, vet and integration compilation in
56.780 seconds. The [independent bounds/byte oracle](../../../evidence/P10/native-road-bounds/20261023T082328.194485Z/report.json)
passes unchanged valid 8191/8192/8193 total-vertex fixtures and literal legacy
catalogue bytes. Native runs took about 12–13 seconds each; the first successful
store wrapper took 18.6 seconds. These are local measurements, not production
capacity or a controlled before/after consolidation benchmark. The earlier
980 browser executions retain historical scope; zero browser cases are newly
executed or counted. No full CI/lifecycle/provider/database migration inventory
is relabelled as a current runtime pass.

The first [composition receipt](../../../evidence/P10/native-road-breadth-acceptance/20261023T083047.115034Z/receipt.json)
versions **97** affected predecessor proofs with exact baseline/source diffs and
scoped continuation limits. The [second composition](../../../evidence/P10/native-road-breadth-acceptance/20261023T083413.007377Z/receipt.json) records the provenance-only
wrapper change against a fresh immutable baseline and versions eight affected
proofs; native graph/shared/bounds evidence is reused by exact hashes. The reusable composition command is:

```sh
python3 scripts/roadnative/record_breadth.py \
  --baseline evidence/P10/road-selection-baseline/20261023T083249.332765Z \
  --native evidence/P10/native-road-runs/20261023T082453.521482Z/report.json \
  --roads evidence/P10/road-runs/20261023T083254.810658Z/report.json \
  --shared evidence/P10/native-road-shared/20261023T082553.416027Z/report.json \
  --bounds evidence/P10/native-road-bounds/20261023T082328.194485Z/report.json
```

The idle-boundary [cleanup audit](../../../evidence/maintenance/cleanup-runs/20261023T083445.496261Z/report.json)
passes with zero directories/resources removed. The restricted first audit
could not inspect host `ps`; [its failure](../../../evidence/maintenance/cleanup-runs/20261023T083414.165594Z/report.json)
is retained separately from the permitted host audit. No apply/global prune was
needed. Original source documents/uploads, scenarios and active resources/releases
remain preserved. No new human resource or whole-unit lessons is due.

Final integrity reuses the existing native finalizer after document updates:

```sh
GOMAXPROCS=2 python3 scripts/roadnative/finalize.py \
  --baseline evidence/P10/road-selection-baseline/20261023T081622.970744Z
```

Its actual report is referenced by `native_road_bridge_final_evidence` in state
and checkpoint. It checks coverage/plan/contracts/execution, exact canonical
proof hashes, repository/doctor and preservation; it does not rerun browser or
native product acceptance. Original/full-unit/source/India/operator/device/
production gates, general graph enumeration and downstream composition remain
open. Next safe work is P10-W04 / OG21 live native selected-path creation and
rendered save/reload under exact P10-W01/P09-W05 maps prerequisites. Identity/
session and further source/language/corpus work remain deferred.
## 26 October 2026 — single closed physical edge browser continuation

Authority: finish independent engineering in the 35 ready packages, retaining
blocked gates. Re-read OG20 plan/checklist/validation, exact P10-W01/P02-W05/
P09-W04 prerequisites, OG01 observed lessons and CP-001/002/006/007/010/012/018/023.
The Go catalog already validates a closed edge with equal nodes/endpoints and a
nondegenerate explicit shape. The browser's `edge` guard still rejects every
closed edge. This is independent implementation work, not a source/device gate.

Coverage/reuse preflight: extend the existing curved clipping/model test for
closed shape/seam/reverse/point and malformed closure; preserve uint64 and limits.
Reuse the owning road HTTP/store/browser capture and database/process restart
fixture. A separately selected authored closed-edge variant and journey are
justified because the pinned tiny native graph splits its source loop into two
edges and cannot prove single-edge browser support. Explicitly label this
geometry self-authored; do not claim the native engine emitted it. Freeze the
variant in the report/command and keep the original native variant unchanged.
The rendered controls must save/reload actual domain bytes and retain complete
HTTP bodies, visible pixels, metadata and restart checks.

Selection: existing model/native road inventory and one bounded closed-edge
Chromium/Firefox journey at root/subpath; extend the ordinary curved journey
selection as a required affected smoke. Reuse the exact retained native bridge
after its hashes, rather than rebuild it. Expected 1–3 minutes per native/browser
selection, then one combined shared gate after all changes. No broad 980-cell
matrix is justified by this validator-only change; those original acceptance
scopes remain historical. Preserve failures; clean only owned fixtures.



## 26 October — retained native exporter capability review

Read-only inspection of the already pinned 3.9.1 runtime found headers and
`valhalla_export_edges`, but no configured C++ compiler/pkg-config. On the exact
hash-verified tiny G4 inventory, the exporter enumerates 138 directed edges and
emits 69 shape/name rows; it supplies no directed edge IDs, native node topology,
physical opposites or admission proof. The separate `valhalla_ways_to_edges` help
limits that tool to auto-drivable ways. Neither may be called a general trusted
catalogue export for all profiles. Commands, exact image/graph pin, output hashes
and complete stdout/stderr are retained in
`evidence/P13/durable-retention-development/20261026T101627.901772Z/native-enumerator-tiny.json`
and adjacent `native-*-help` / `native-sdk-*` files. The tool container was removed
by exact ownership label; graph bytes, services and inputs were unchanged.

General native enumeration and legality import remain unfinished engineering,
requiring an exact bounded native SDK/toolchain adapter and independent tiny graph
oracles. This is not a request for a human to implement code or supply another
source upload. Do not substitute shape/name proximity for native identities or
mark this scope complete because another exporter exits zero. Existing source,
operator, identity/device and full-package acceptance remain separately open.


## 26 October — bounded native SDK enumeration preflight

The prior exporter review does not finish general enumeration. Continue the
independent task with a small offline SDK adapter on the pinned engine image,
leaving application services Go/browser TypeScript. No regional/national export
or source admission is authorized by this tool. Re-read current pitfalls,
particularly CP-001/002/005/006/013/018/023/029/033. Reuse exact retained tiny graph
bytes and current bridge/grouping code. Enumerate all native tiles/nodes/directed
edges, retaining exact uint64 IDs, physical opposite/start/end topology, full
canonical shape and access masks. Do not derive durable road IDs or legality from
names or masks alone. Fail the complete output on quota/topology uncertainty.

Existing native bridge samples prove selected edges but cannot establish complete
enumeration. A separate bounded SDK inventory contract/native case is justified
for complete counts, missing/opposite/duplicate/native-ID/shape/pin refusal and
explicit grouping import. Reuse existing shape/fraction/path/storage tests and
native fixtures. No repeat full browser matrix for offline enumeration. Expected
3–8 minutes isolated compiler setup/build, under 1 minute tiny export, 1–2 minutes
focused Go/native checks. Freeze base-image, exact package/version/hash/toolchain,
source/binary/input/output hashes; retain first failures and remove owned builder
containers. Successful tool artifacts remain as pinned prerequisites.


## Verified inventory and closed-edge scope

The SDK exporter enumerates 24 directed edges across nine independently named
source ways and two tiles of the retained tiny graph. The Go importer verifies
reciprocal start/end/opposite identity, native forward/reverse access, complete
canonical shape and exact counts; unknown/duplicate/malformed/hash/cancelled/
unsealed input fails. Explicit groups reuse the existing catalogue validator and
both original native protobuf fraction oracles. Current native receipt:
`evidence/P10/native-enumeration-checks/20261026T114226.685030Z/report.json` (final
status is verified at session closeout). The previous sample API remains intact;
its smaller sample cap does not limit the new complete bounded inventory.

The closed-edge browser variant is explicitly self-authored. Chromium/Firefox
root and subpath, exact full/reverse intervals, distinct 0/1 seam points, visible
pixels/style restoration, real save/reload/metadata and complete DB/process
restart pass in the retained attempts. Final closed-subpath receipt is
`evidence/P10/road-runs/20261026T111813.257164Z/report.json`; root proof is
`20261026T110546.748770Z`. The ordinary retained-native curved selection/editor
journeys and all 29 native inventories/restart pass at root/subpath in
`20261026T105229.857772Z` / `20261026T105355.412490Z`.

First failures remain: UUID-order fixture selection, pre-browser breadth rows
misclassified as browser output, asynchronous cancelled-connection destruction,
and the C++17 SDK compiler. Corrected fixtures select the named native curve,
retain the exact complete pre-browser ID inventory, inspect every new UI-created
section and keep all original independent metadata/restart/authority assertions.
No original package/scenario, authenticated product, national/all-topology/device/
source/operator/production or whole-unit gate is promoted.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 17 to 16. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Larger/national/all-source-topology coverage, reviewed source/legality and operator road grouping/deployment, actual private identity/device integration and full original variants remain open. Bounded complete SDK enumeration and the single-closed-edge browser flow are verified.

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


## 27 October next100 durable grouping follow-up

CP-002/005/006/018/022/024 applied. Existing EnrichmentExactPartialPointDirectionAndDisagreement extended with whole_roadscope acrossallAphysicalsegments, sameMarketRoadnameBservice/flyovernegativeoracles and a privatelyretainednoisy candidate thatrefusespublishablemetadata creation. Native132923passes26groups andactualDB/processrestart. P10T008recordsstructuralpath/durablegroup procedureonly. P10T019remainsopen: structuralnoisyflag/provenanceguardpreparation isnotactualambiguousnative trace proof. Currentunit/source/operator/Java/wholeunit/production gates remainexplicit. Preflights/reviews evidence/acceptance/session/20261027T093122.960964Z.

## Repeated traversal/lossless binding continuation — 27October2026

Inprogress. Preflight `evidence/acceptance/session/20261027T093122.960964Z/wave-16-road-preflight.json` maps3missingcontracts toexisting2browserjourneys/nativepublishermatrix andcompletebrowser/restartcapture. Forward/reverse/forwardpreservesinitial2spanoracle thenaddsnoncontiguoussame-directed-edgeoccurrences0/2. Renderedlargeuint64bindingsroundtripviaactualnativeexport/import/retry; everynewimportaddedtorestartcaptureafterrealUIrecordcountguard. ExistingBeditorown-recordpublishdenial+forgedrolebodythenapprovedpublisherprojection. Rootx5profiles/2journeys10cells, exactretainedbridgeinputs, selfauthoredclosedloopindependentvariant, expected150seconds. CP001/002/005/006/013/014/018/022/023/025. Java/source/operator/productionremainopen.

Repeated/lossless/publishergrouppassed `evidence/P10/road-runs/20261027T151236.987026Z/report.json` +child`evidence/P10/road-selection-browser/20261027T151252.154040Z/report.json`:10rootbrowsercells(5profilesx2existingjourneys), exactforward/reverse/forwardoccurrences0/1/2, samedirectedID0/2; selfauthoreduint64stringlooprenders/save/reload plusactualnativeexport/import/retry/exportbyteexact, importedrecordincludedincompleteactualDB/processrestartcapture. CurrentBeditorownrecordpublish404, forgedrole400, distinctapprovedpublisherA200+auditedreason/publicprojection. P10-T016/018/024receipts. Firstsetup151020failedbeforebrowsertests onstaleolddefaultarchive; parentnowaccepts/forwards explicitarchive-report retainingchildhashchecks and075945reuse. Noextraarchivebuild. Declarednativecurve/selfauthoredloopscopes, Java/source/physical/operator/productiongatesremainseparate.


## 28 October 2026 level-separated crossing implementation

Maps-first user clarification is retained in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T014029.882602Z/sequence-decision.json`; no Java source/runtime changed. Coverage/runtime preflight `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T014029.882602Z/preflight-crossing.json` extends existing native source9001/9002, exact domain matching and browser selector rather than introducing another graph/dataset or mirrored assertions. Applicable pitfalls: CP-001, CP-002, CP-006, CP-010, CP-012, CP-013, CP-014, CP-018, CP-019, CP-025, CP-033. Runtime estimate300s for grouped owning native and focused10browser cells, then affected shared gates. No scenario advances before complete proof.


## 28 October 2026 crossing verification

P10-T015 passes `evidence/P10/scenarios/P10-T015/manifest.json`. Native source9001/9002, graph edges, levels and explicit road/segment identity remain distinct at their independently intersecting geometry. Current metadata follows flyover native paths and rendered feature clicks only; ground native/point projections have no transferred flyover record. One shared fixture runs10 root/subpath cells,31 mandatory native inventories and real database/process restart. New point selection operates only on a loaded directed graph feature and retains coordinate alternatives, style/cancel ownership, exact pins and bounded safe diagnostics. Existing pre-browser section IDs are joined by a frozen metadata-ID set so new native fixtures cannot satisfy the fresh-rendered-write gate. Eight existing/extended model methods and typecheck pass. First attempts `evidence/P10/road-runs/20261028T014950.851047Z` and `20261028T015306.331153Z` retain unnecessary auxiliary geometry/UUID fixture failures; the redundant row was removed, using owned result artifacts and existing actual domain rows. Final parent `20261028T015903.333326Z` and native `evidence/P10/native-road-runs/20261028T015716.411792Z` pass. No Java/source/India/whole-unit/production promotion.

###28October2026 — ambiguous parallel-road review obligation

Owner plan/checklist/P10-T019 validation and exact W01/P02-W05/P09-W04
engineering dependencies reviewed; those owners have no completed unit lessons.
Read current shared pitfalls and OG01 boundary/oracle lessons. CP001/002/006/018/
022/023/025 apply. Existing EnrichmentExactPartialPointDirectionAndDisagreement
already persists confidence999/noisy anchors, refuses metadata create and exact
Match. Extend that case with a common midpoint trace for both distinct parallel
roads, confidence1000 negative, unchanged audit/metadata counts and anonymous
public enrichment over both roads. No duplicate matcher, endpoint or browser
journey. The authored trace and source road identities are independently fixed;
confidence is never authority to choose a road. One existing road native/SQL/
HTTP/restart suite estimated35s, isolated owned fixtures, all original assertions
retained. No native noisy-matcher capability or Java integration is implied.

First attempt `evidence/P10/road-runs/20261028T025530.854531Z/report.json` retained: the new auxiliary count query incorrectly used spatial-style metadata_objects in routing. PostgreSQL42P01 identifies the actual cause; routing owns metadata_records. Correct only that count oracle, retaining target ErrReview/private provenance/public projection and all original inventories. No application data or authority schema was changed.

Final ambiguous parallel proof `evidence/P10/road-runs/20261028T025559.644704Z/report.json` passes26 required road inventories and actual database/process restart in19.341s. P10-T019 recorded with exact observed source edges/shared anchors/private candidate bytes and both public negative paths. Scope is explicit noisy-candidate review, not native matcher quality or automatic/human approval. Original source/operator/Java/private/whole-unit/production gates remain open;348/507 scoped passes,159unfinished.


## Private projection preintegration implementation — 3 November 2026

Road-section read rechecks, private selector/source cleanup and late-response fencing.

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


## 4 November 2026 — road access and uncertain save recovery (in progress)

Read current owner plan/checklist/validation, P10-W01/P02-W05/P09-W04 retained prerequisites and OG01 completed lessons. Apply CP-001/002/006/010/012/018/019/022/023/033. Five-hour delivery preflight and exact assertion-to-existing-coverage mapping: `evidence/acceptance/five-hour-maps/20261103T192905Z/road-preflight.json`. Extend the existing revocation contract and native save journey; separate fault/actor cases only where isolated diagnosis is necessary. Long validation and P13 timing stay deferred. This slice cannot close full Java-integrated original P12-T002/XC-T022.

### Road selection refusal, retry, native pixels and restart verified on 4 November 2026

The owned browser proved direct cleanup of both layers, exact retry with fresh catalogue and session checks, metadata authoring, and native curve and style/reload visibility. The first opaque-layer failure and the initially incomplete restart inventory are retained in the run evidence. [Run report](../../../evidence/P10/road-runs/20261103T202949.537992Z/report.json).
