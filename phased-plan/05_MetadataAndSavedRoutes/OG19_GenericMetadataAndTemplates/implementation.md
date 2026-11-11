# OG19 — Actual metadata/template implementation

## Small-agent batch 2 recorder assertions — 25 October 2026

Coverage/reuse preflight: reviewed the current owner plan/checklist/validation,
P10-W01/P06-W04 prerequisite observations, OG01 lessons, shared automation and
pitfalls CP-001/002/005/006/007/014/018. J03/J04 in the
[receiving-agent report](../../../docs/development/agent-handoffs/2026-10-24-small-jobs-batch-2/RESULTS.md)
extend the two existing recorder tests. The success test gains an independent
exact 2,097,152-byte JSON fixture; the existing overflow case remains unchanged.
The fault test gains literal exact counters for absent body, extra duplicate and
captured empty text. Existing smaller streamed/Unicode/precision, failed sink,
invalid UTF-8 and duplicate-preserving inventory assertions remain intact.
No recorder/browser/application behavior or response limit changes.

Run the existing `node --test tests/roads/client.test.mjs` entry point once with
J01/J02, using pinned Node v24.16.0. It imports the recorder tests, so a second
recorder invocation would duplicate execution. Expected under ten seconds,
unmeasured; then contract/plan/execution/proof consistency. No fresh browser or
native run is required for these pure test additions. Preserve exact prior
proofs and prepare explicit test-only source continuations; unchanged historical
commands retain their scope. Full package/scenario/product/source/device and
production gates stay open. Baseline:
`evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z`.

All four jobs are applied and pass in one Node invocation: six tests, zero
failures/skips, 0.260 seconds. The exact-boundary fixture leaves the fault test's
row indices and all prior assertions untouched. All seven receiving-agent source
hashes match at integration; 231 application runtime sources remain unchanged.
Three affected canonical proofs have test-only continuations with preserved
original bytes, source snapshots and exact historical commands. The full
150-manifest source/artifact audit takes 141.815 seconds; no native/browser
execution is added. [Node report](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/node-models.json)
and [continuation receipt](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/continuations/receipt.json).
Final plan/execution checks belong to the integration report. Broader gates and
the main transfer/correction continuation's next safe work remain unchanged.

Final consistency passes all 75 plan checks, execution/contract integrity,
whitespace and source/proof preservation. The [complete receipt](../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/report.json)
retains actual commands, elapsed time and preparation failures. No work/scenario,
active resource/release or main next-action status changed.


## Canonical recording — 24 October 2026

[Accepted HTTP/rendered receipt](../../../evidence/P10/road-template-http-acceptance/20261024T162454.141523Z/receipt.json)
passes, versioning 98 affected predecessor proofs and preserving their original
manifest/source bytes. All runtime gates are current; the corrected wrapper
reuses accepted children without a new matrix. The first recorder attempt stops
before canonical writes because a rendered hosting-prefix string shadows the
baseline Path. Rename that local to `hosting_base`; rerun recording only. The
[failed receipt](../../../evidence/P10/road-template-http-acceptance/20261024T162339.742827Z/failure.json)
and exact recorder source snapshot remain retained. Failure SHA-256: 2c91bbb78f977675fb9a901631205d5a4fbc5fa8ae4f563d8a2738703f685805;
source SHA-256: f7a64fb3c150db6778233515b148522ac6e7038cb235f17108ee63dda5b50cac. Final integrity status is linked from
`road_template_http_final_evidence` in execution state and controls final acceptance.
No whole-unit or original/product/source/India/device/operator/production gate is promoted.


## Routing-template HTTP/rendered verification passes — 24 October 2026

[Current verification](../../../evidence/P10/road-template-http-verification/20261024T162011.910673Z/report.json)
passes required selected gates after capacity recovery: twelve road and two
area-template Chromium/Firefox root/subpath checks retain exact-current proof;
four existing workflow checks pass. Owning native/database-process restart,
telemetry/privacy, 26-migration database/scoped domains, 179 Go race methods,
eight lifecycle and five packaging cases pass. Product routes remain unmounted;
full original/authenticated/source/India/device/operator/production, template-bearing
transfers and whole OG19 acceptance remain open.

The capacity-unblocked regression takes 254.876 seconds. Its first resume repeats
four workflows unnecessarily: stale unused candidates override newer nested
completed children. Correct CP-006 precedence without weakening closure/selection
checks. The actual corrected wrapper reuses all eight command slots (nine report
references include a roads alias), launches zero child runtime checks and selects
the latest completed workflows. The baseline retains old verifier bytes and
`resume-precedence-verification.json`; its first count control was corrected from
nine commands to eight plus the alias. All original failures/attempts remain.
Canonical/final integrity status is linked from execution state and controls that gate.


## Capacity recovery — explicit cleanup request, 24 October 2026

The user explicitly asked to delete unwanted data because the system had no free
space. Shared CP-006/009/018/023 and cleanup source/policy were reviewed. Existing
cache/image tests do not own atomic file replacement, rollback, native ACL/xattr
preservation or independent future writes. Five separate small APFS tests cover
those distinct destructive/isolation contracts; fourteen maintenance tests pass
in 0.047 seconds. No application source or rendered journey changed, so existing
runtime evidence is reused rather than rerunning browser/native suites.

The local SDK/manual and tiny owned preflight verify APFS cloning and atomic
swaps with independent inodes/writes. First tiny-fixture failures (no extended ACL
reported as ENOENT; Python missing macOS xattr bindings) and a conservative
provider/flag zero-action pilot are retained. The native libc implementation
preserves ACLs/xattrs, mode/ownership, UF_TRACKED and mtime. Unknown flags and
errors remain refused; exact external computer-use provider entry points are
excluded from build detection while real project jobs stay protected.

The 20-file pilot reclaims 213,794,816 observed free bytes. Its separately derived
remaining candidate inventory excludes those paths. The full 1,416-file run
reclaims 17,755,926,528 further observed bytes in 52.217 seconds. Combined: 1,436
redundant originals unlinked, 18,213,086,996 logical duplicate bytes removed and
17,969,721,344 observed additional free bytes. About 21.5 GB is free at independent
verification. Required paths remain separate copy-on-write files, with exact
hashes and independent later writes. This is physical storage reclamation, not
bulk deletion of evidence or runtime paths. The original narrow cache/Docker
allowlist remains unchanged.

[Preservation verification](../../../evidence/maintenance/build-reclaim-development/20261024T160310.040899Z/preservation-verification.json)
rehashes all 1,505 audited paths, checks no temporary replacements remain, and
verifies original documents, uploads/supplement, all 150 canonical manifest bytes,
active resources/releases and executing source/receipt hashes. It passes in
11.643 seconds. Actual capacity is now available; the earlier 5 GB refusal remains
historical. Required lifecycle-owned CI/packaging and canonical/final closeout are
next, reusing all passing exact-current HTTP/browser/domain children.


## Routing-template HTTP and rendered integration — 24 October 2026 (in progress)

Read current OG19 plan/checklist/validation, shared pitfalls/automation/telemetry,
P10-W01/P06-W04 owning implementation and actual prerequisite evidence, OG04/OG05
migration/revocation observations and completed OG01 boundary lessons. Full units
remain open. Applicable prevention: CP-001/002/006/007/009/010/015/018/022/023/024.

Mandatory coverage/runtime preflight: inspected shared metadata HTTP/template
transport, useMetadata schema builder and area template E2E, road editor native
HTTP/authority/pagination, template domain/restart and road response-capture
suites. Shared pure tests already own all type/size/numeric/presence validation;
retain them. Enable the routing-owned TemplateEditor through an error-mapping
adapter and reuse the shared rendered schema controls. Extend the existing road
native HTTP inventory with an isolated subject/template contract for strong
preconditions, exact pins, current grants, retirement and error responses. A
separate rendered road-template test is justified by its distinct routing namespace,
saved-section setup, typed forms and fault isolation; extending the existing
60-second authoring journey would mix contracts and exceed its measured budget.
Retain every earlier assertion. The prepared unavailable-UI patch is superseded
by the changed capability and must not be applied.

Planned selection: owning road native and actual restart; new template plus
existing authoring/recovery journeys in Chromium and Firefox at root/subpath;
existing area template journey in Chromium at both prefixes for shared-UI smoke;
current scoped database/domain/workflow/telemetry/lifecycle-owned CI/packaging.
Reuse recursively exact-current prerequisite children, binaries and artifacts;
changed HTTP/UI closures require fresh evidence. Expected 10–18 minutes command
runtime based on earlier ~90–120-second road compositions and 6–12-minute scoped
regression measurements; actual host/setup time is uncertain. No full browser/
original/product/authenticated/source/India/device/operator/production acceptance
or identity unlock. Baseline: `evidence/P10/road-template-http-development/20261024T150925.572857Z`.

### Retained development findings

The first native attempt `road-runs/20261024T151218.909073Z` caught noncanonical
wire expectations and HTTP fixtures polluting the prior exact owner-template list.
Independent canonical literals and a separate HTTP principal fix those fixture
mistakes without reducing assertions. The first HTTP/browser composition
`road-template-http-verification/20261024T151554.369768Z` passes all three Chromium
root journeys (60.614 seconds of browser time), then exposes the prior native
owner list running after the browser adds its own template. Native inventories
now finish before mutable browser work; exact original list assertions remain.
The separate ordering retry `20261024T152213.911741Z` is interrupted after 101.654
seconds for evidence tooling, without a product result: a failed wrapper did not
retain unused prerequisite candidates for its next resume. The verifier now stores
those candidates and checks each complete closure; fresh rendered results also
must match exact project/base/grep/count and zero skipped/flaky/unexpected cells.
The baseline's `prerequisite-reuse-preflight.json` proves database, permission,
control, metadata, area and saved-native children are current, while affected
road/workflow/telemetry/CI/lifecycle/packaging closures need fresh execution.
The interruption and its child cleanup/output remain separate from failures.

First formatting setup referenced an absent Go path; the retained transcript
identifies exit 127 and the corrected configured path. Cleanup initially refuses
active runners with zero mutation; the later idle audit/apply removes only two
allowlisted caches. Three individually audited unused old MapsService images are
removed by exact prior-audit IDs, without force or volume deletion. The idle/apply
receipts are `cleanup-runs/20261024T151355.870505Z` and
`cleanup-runs/20261024T151507.828652Z`; image audit/apply are
`image-cleanup-runs/20261024T151522.207649Z` and
`image-cleanup-runs/20261024T151540.434981Z`. About 4.4 GB remains at the observation;
unchanged 5 GB lifecycle/packaging gates may need additional capacity. The human
request and separate receipt/validation status are in
[HumanResponsibility](HumanResponsibility/human-responsibility.md). No passing
capacity or whole-unit claim follows from cleanup.

### Passing current children and capacity-blocked closeout

The current HTTP composition
`evidence/P10/road-template-http-verification/20261024T152417.301919Z/report.json`
takes 589.808 seconds of command work and stops only at the unchanged lifecycle
capacity gate. Four current road compositions take 86.195, 122.103, 54.547 and
50.178 seconds, pass twelve Chromium/Firefox root/subpath journeys, all 26 owning
inventories including the rendered fixture, and actual database/process restart
per composition. The new template journey is measured separately in the retained
Playwright JSON; it retains the existing 60-second bound. Two Chromium area-template
smoke checks take 54.043/55.612 seconds. Four existing workflow checks pass at both
prefixes. Seven exact-current native prerequisites (including this work's roads)
are reused; the safe telemetry/privacy harness passes in 22.279 seconds. The
baseline's independent response audit verifies all 280/280 raw UTF-8 bodies,
byte counts/SHA-256, complete multisets and no-store/page-error gates. The scoped
visual review inspects two current desktop viewports and states its limits.

Lifecycle refuses 4,100,792,320 available bytes against 5,000,000,000 required,
before CI, in `evidence/P03/lifecycle-commands/20261024T153403.480036Z/report.json`.
No assertion/resource gate is reduced and no direct extra CI run is substituted.
The later idle audit/apply (`cleanup-runs/20261024T153505.596429Z` /
`cleanup-runs/20261024T153534.444807Z`) removes only the allowlisted Go/npm caches;
about 4.83 GB remains. CI, packaging, canonical recording and final integrity stay
pending. The existing recorder/finalizer now support `--http` but have not recorded
or accepted this slice. All 150 baseline canonical manifests remain unchanged.
Static syntax/contracts/16 P00 methods/plan/coverage/diff checks pass separately;
they do not replace these runtime gates.

The post-documentation execution audit refuses 352 changed-input findings while the 150 canonical proofs deliberately retain their pre-change bytes. No other execution error category is observed. The baseline `static-closeout/` retains this expected pending-recording result separately from passing syntax/coverage/plan/diff checks.

The user replied with a size inventory and asked about unwanted data. Receipt
is provided; new capacity is not. The read-only
[storage audit](../../../evidence/maintenance/storage-review/20261024T154038.833427Z/report.json)
measures **18,588,678,256 duplicate logical bytes** in three generated groups;
two byte-identical binaries each have 423 copies. Packaging repeatedly retains
image exports/native build contexts and synthetic Git workspaces; browser runners
retain per-run binaries/builds. Some build paths/hashes are referenced by proofs,
so neither wholesale `.tools` deletion nor weakening closures is authorized by
this diagnosis. APFS extent sharing means these logical bytes are not guaranteed
physical reclamation. The 3.6 GiB planning-folder payload is primarily protected
OG02 original uploads. No data/evidence/build path is deleted by this read-only
review. Future storage work must use a verified reference-aware retention or
lossless deduplication policy, preserving bytes/paths/hashes required by proofs,
pinned tools and active resources. Current cleanup's narrow allowlist stays intact.

Resume after capacity is available:
`python3 scripts/roadtemplates/verify.py --http --resume evidence/P10/road-template-http-verification/20261024T152417.301919Z/report.json`.
The wrapper persists unused candidates and will reuse all exact-current passing
children while retrying lifecycle/packaging. Then run `record.py --http` with this
baseline and the passing verification, followed by `finalize.py --http` after
updating the owner/progress. Do not start another unit or create whole-unit lessons.

## Routing-owned template foundation — 24 October 2026 (bounded domain verified)

Current next work is routing-owned immutable template storage and road-record
admission. The shared optional typed-value contract is reused; no spatial template
or cross-domain capability is borrowed. This bounded foundation keeps the current
HTTP template backend nil and the rendered unavailability contract intact. Its
HTTP/schema-builder integration is the next separately verified slice.

Mandatory coverage/runtime preflight: reviewed shared `document_test.go` typed
validation, numeric/presence/boundary cases, metadata native template evolution/
retirement/concurrent retries, road editor/authority/pagination and restart suites.
Existing pure tests own field/type/bounds behavior; do not duplicate them. Extend
`TestNativeRoads` and its restart inventory with an isolated template helper for
routing ownership, exact definition pins across edits/publication/enrichment,
current-template authority before receipt replay, immutable SQL/role isolation,
retirement, concurrent edits/retries, cancellation and rollback. A separate helper
is warranted by routing storage/grants and fault isolation; reuse the existing
owned database/principals/catalogue and native runner. No new rendered flow is
exposed and no browser acceptance is inferred.

Relevant prevention: CP-001/002 independent fixture/oracle; CP-006/007 exact
closures and derived tracking order; CP-009 retained first failures; CP-015 narrow
row-lock privileges; CP-018 coverage/runtime review; CP-022 guard before replay;
CP-023 safe diagnostics; CP-024 no nested pool acquisition. Actual OG01 boundary
lessons and OG04 migration/OG05 revocation observations were reviewed. Those
prerequisite units remain open with no completion-only lessons file.

Planned checks: focused Go contracts plus integration compilation, owning native
roads and actual restart (~90–120 s baseline), database migration acceptance,
safe telemetry privacy, and lifecycle-owned CI/packaging. The additive shared
migration invalidates exact-current native closures; the existing scoped
saved-selection regression composition retains its required domain and workflow
gates (~6–12 min estimated, not yet measured here). Unchanged native curved input
artifacts are hash-checked by the runner. Prior full browser matrices remain
historical. Record first failures, actual runtimes and final source hashes below.
Baseline: `evidence/P10/road-template-development/20261024T142329.628310Z/report.json`.

### Implementation and actual verification

Migration 0026 adds routing-only template heads/immutable definitions and exact
record revision foreign keys, without rewriting prior SQL or document bytes.
`roads.Store` implements the existing optional `TemplateEditor` interface. Current
routing actors/grants authorize private create/revise/read/list. Retirement appends
a revision and blocks new content without losing prior definitions. Admission
locks current section/road/template authority before receipt replay and new effects;
active older explicit pins remain valid. Complete replacements can explicitly
change the pin; history/publication/public projections/enrichment preserve each
admitted definition and raw values. No spatial registry access is granted. Safe
operation/authority/read/insert/head/integrity logs use the existing finite stage,
SQLSTATE/context/correlation/privacy contract. The shared telemetry test is extended,
not duplicated. HTTP template backend and rendered schema controls stay disabled.
Template-bearing transfers remain refused; their portable/correction breadth is
not accepted by this foundation.

- Focused `go test -race -count=1 ./internal/roads ./internal/metadata ./internal/platform/httpapi ./internal/platform/database` passed in 12.415 seconds before final review changes. It is development proof; the final lifecycle-owned CI independently verifies the current sources.
- Integration compilation first caught a test-local `:=` redeclaration before native execution. The failed output and separate corrected compile are retained in the baseline; current CI also compiles every integration-tagged package.
- `python3 scripts/implementation/probe_roads.py --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results` passes [25 owning inventories and actual database/process restart](../../../evidence/P10/road-runs/20261024T143140.359252Z/report.json) in 19.608 seconds. Its six new template groups take 0.23 seconds, including four observed PostgreSQL blocker orderings for create/replace versus retirement. Retirement first has zero write effects; write first commits exactly one immutable value/definition snapshot, event, receipt and outbox, then refuses replay/fresh content. Earlier section/road/record barriers and all original assertions remain.
- [Current verification](../../../evidence/P10/road-template-verification/20261024T144921.799071Z/report.json) passes using `python3 scripts/roadtemplates/verify.py --resume evidence/P10/road-template-verification/20261024T144256.296167Z/report.json`. Its final wrapper takes 26.502 seconds and the remaining packaging command takes 25.925 seconds. Every earlier current child is recursively hash-checked; source/artifact/native binary and complete workflow child distinctions remain. Only the failed remaining gate reruns.
- [Scoped regressions](../../../evidence/P10/saved-selection-regressions/20261024T144921.994922Z/report.json) pass the 26-migration database, permission/control, shared metadata, road/area/saved-route and restart gates; four existing Chromium workflow executions pass at root/subpath. All 179 current cmd/internal Go race methods, integration compile/vet/types/build, 54 HTTP observations, eight lifecycle and five packaging cases pass. [Current telemetry](../../../evidence/P03/telemetry/20261024T143745.121016Z/report.json) passes five native/privacy inventories and all six new finite diagnostic stages. A prior telemetry pass is repeated only because its explicitly hashed guide changed; no other current prerequisite is repeated without a reason.

### Retained failures, cleanup and remaining scope

The first composition launch lacked the owning helper module path; that setup
failure and its corrected launch are distinct. The first workflow run then repeated
the documented restricted-context Chromium launch: SIGABRT/EPERM before any page
assertion, zero passes and one skipped case. The normal reviewed host retry passes
both prefixes with identical browser flags, sandboxing, assertions and deadlines.
This does not reactivate or diagnose the earlier deferred map-readiness timeout.

Lifecycle first refused its actual 4,095,332,352 free bytes against the unchanged
5,000,000,000-byte gate. Its retry passes after authorized cache cleanup. CI then
rebuilds the compiler cache; packaging separately refuses 4,803,198,976 bytes at
that same unchanged gate. A second idle cleanup and packaging-only continuation
pass. The four regression wrapper attempts take 217.887, 118.831, 254.130 and
25.925 seconds (616.773 seconds total), with child reuse explicitly recorded.
The initial 6–12 minute estimate covered the measured regression command work;
review/documentation/cleanup wall time is separate. No limit is reduced.

Cleanup's first restricted audit lacks process visibility; the reviewed host audit
passes. The first apply then passes the audit receipt where a root/items proposal
is required and refuses before mutation. The corrected exact-path proposals retain
their source audit hashes. [First apply](../../../evidence/maintenance/cleanup-runs/20261024T144234.726432Z/report.json)
and [second apply](../../../evidence/maintenance/cleanup-runs/20261024T144901.144097Z/report.json)
remove only allowlisted Go/npm caches, with zero Docker removals. Evidence,
canonical binaries, pinned tools/data/uploads/active resources are preserved.
The read-only old-image audit removes nothing. CP-006/009 are extended; the cleanup
guide's misleading example now shows the actual argument schema. The verifier's
bounded timeout/interruption path retains child output and safe stage completion;
sink failures fail evidence after owned commands complete. No application retry
or timeout is added.

The baseline's `retained-attempts.json` hashes first failures, early native proof,
separate retries and cleanup receipts. Canonical recording preserves previous
manifest/source bytes and labels continuations as current bounded proof, not fresh
historical browser passes. Final status is linked by `road_template_foundation`
and `road_template_foundation_final_evidence` in execution state. Full original
scenarios, template HTTP/rendered controls, authenticated product integration,
source/India, physical devices, operator/production and whole OG19 acceptance stay
open. No new human resource/action or completion-only lessons file is due. Next:
compose routing templates through the existing generic HTTP/schema-builder path
and verify its actual rendered controls after a fresh coverage/reuse preflight.


## Reviewed small-agent assertion integration — 24 October 2026 (bounded integration verified)

The user authorized integration after the other chat finished. Confirmed
`MapsService road response capture fix` is idle with completed closeout. Read
current owner plan/checklist/validation, P10-W01/P06-W04 dependencies and actual
OG04/OG05/OG09 prerequisite observations, completed OG01 lessons, shared automation
and current pitfalls. Applicable prevention: CP-001/002/005/006/007/018.

Mandatory coverage/reuse/runtime preflight: the existing metadata client test
checks snapshot identity, duplicate IDs and malformed cursors but lacks explicit
page-size and revision cases. Extend it with isolated 0/19/20/21 sizes and
positive/negative/fractional/unsafe/string revision cases. The existing road HTTP
inventory asserts status 422/no-store for unavailable templates; decode that same
response and assert its code. No extra test method, request, fixture, connection,
application behavior or browser source is added. Keep all original assertions.
S04 adds current scoped guide text while preserving historical paragraphs.

Selected commands: seven existing road/recorder/metadata Node model methods and
the existing native road runner with the hash-checked native bridge, ordinary
road race methods, integration compilation, all owning native inventories and
actual database/process restart. Expected scoped-test runtime is 1–3 minutes,
depending on compilation. Run contract/document consistency and whitespace checks
afterward. Prior browser and unaffected domain/CI evidence retains its original
scope; no runtime change warrants a fresh browser matrix or unrelated domain run.
Required full original/authenticated/source/India/device/operator/production gates
remain open. Preserve first failures separately from retry. The timestamped
`evidence/P10/small-agent-integration/` receipt retains exact pre-change bytes,
patches, the complete application-runtime hash inventory and actual commands.
Both reviewed patches are applied. Seven existing Node model/recorder methods
pass with no skips, including the new client cases. The [native road run](../../../evidence/P10/road-runs/20261024T134005.975644Z/report.json)
passes all 24 owning inventories, ordinary road race checks, integration/CLI
compilation and actual database/process restart. The unavailable-template JSON
code assertion runs inside the existing HTTP inventory. Native elapsed time is
92.505 seconds; Node subprocess time is 0.360 seconds. All 229 application runtime
files are byte-identical to the integration baseline. S04 is addressed by a
current scoped guide addendum and native-mode command; historical paragraphs stay
intact. The later rendered-mode documentation already addresses S04's third gap.

The first execution-integrity check is retained with 70 stale-input references
to the two changed test files. Plan checks pass (75), as does contract consistency.
This is proof-input drift after additive assertions, not a test or product failure.
Preserve exact prior manifests/source bytes and prepare explicit test-only source
continuations using the fresh owning native and Node reports. Do not relabel prior
browser/domain scenarios as newly executed. Canonical continuation passes: 98
prior manifests are preserved with explicit test-only compatibility records;
all 150 supported canonical proofs pass the existing manifest/record auditor.
All work/scenario statuses, active resources and active release are preserved.
Execution integrity passes after those continuations. The subsequent plan check
retains a stale derived-coverage failure: execution input hashes changed even
though scenario statuses did not. CP-007 records the recurrence; rebuild coverage
after the final state write and rerun plan validation without repeating tests.
Final execution/plan results belong in the [integration receipt](../../../evidence/P10/small-agent-integration/20261024T133934.581771Z/report.json).
Whole OG19 and full original/authenticated/source/India/device/operator/production
acceptance stay open; no whole-unit lessons file is due.

## Road response-body recorder correction — 24 October 2026 (verified in selected scope)

User authorized fixing the two retained capture gaps; earlier Chromium timeout
investigation is explicitly deferred unless it recurs. Read current owner plan,
checklist, validation, shared automation/pitfalls and actual P10-W01/P06-W04
prerequisite observations. Applicable pitfalls: CP-006/007/009/014/018/023.
Baseline: `evidence/P10/road-selection-baseline/20261024T125406.001501Z`.

Mandatory preflight: all nine road test bodies and the directions response-clone
recorder were reviewed. Existing authoring/stale-editor covers exact decimals,
reload, secondary-page teardown and 412 privacy; pagination covers hundreds of
record/history responses and the observed missing copies; lost acknowledgement/
late selection covers abort and current-target isolation. Extend their common
audit, retaining independent protocol no-store headers and original assertions.
Capture a bounded clone of the actual browser response as raw UTF-8 JSON text;
return the same original response only after handing the observation to the host,
so application-driven reload/page close cannot discard its copy. This is test
instrumentation and buffers the clone before fetch resolves; it does not change
application code, refetch requests or replace response objects. Add a separate
small recorder contract test for streaming precision, original-response identity,
read/size faults and completeness rejection: these are harness faults not covered
by application journeys. Reuse the existing Node road model entry point and keep
helpers within the road input closure. Explicitly drain late requests and the
secondary editor before closing; missing/extra/failed captures fail the audit.

Selected regression: the existing three journeys on Chromium/Firefox desktop at
root and `/maps-service/` (12 executions), owning 25 native inventories and actual
database/process restart per prefix, safe telemetry and scoped regressions.
Reuse database/permissions/controls/metadata/areas/saved routes/workflow/lifecycle/
CI/packaging only through exact current input/artifact/child/binary hashes.
No new UI journey or broader matrix. Expected road compositions 7–12 minutes
from prior 211-second Chromium and 408-second Firefox compositions, plus recording
and integrity checks. Existing deadlines, browser flags, unique assertions and
complete provenance remain unchanged. Separate first failures from retries.

First mechanism verification: Chromium passes all three journeys at root and
subpath with complete raw copies (145 at root; subpath separately retained).
Wrapper `evidence/P10/road-rendered-pagination-verification/20261024T125838.825169Z/report.json`
is intentionally canceled before acceptance after the aggregate resume proved
stale and its nested domain children were not forwarded to the regression
runner. Database and permissions repeated unnecessarily. Preserve those runs;
do not promote the canceled composition. Use the existing verifier's flat report
inventory in baseline `capture-reuse.json`, with each child recursively checked;
no input/acceptance gate is narrowed. This is a CP-006/018 orchestration lesson.
Before final source freeze, finish safe correlated diagnostics for inventory,
header and drain failures (operation/stage, run/request, elapsed and fixed cause),
and extend the same recorder fault test with invalid UTF-8. These source changes
require current browser verification; the earlier mechanism runs stay separate.

Final browser-source verification passes both engines/prefixes: Firefox
`20261024T130831.841962Z` and Chromium `20261024T131237.301100Z` under the rendered
pagination verification root. Finish the observed resume orchestration correction
by expanding nested prerequisite candidates in `verify.py`, preserving independent
current/engine/path/grep/count checks and safe fallback diagnostics. Since only
that orchestration source changes, refresh the two wrapper reports by reusing all
already-current child gates; no browser/native journey needs repetition. Their
receipt labels wrapper reuse separately from this work's 12 actual executions.

### Verified outcomes and actual commands

`node --test tests/roads/client.test.mjs` passes five contracts: two distinct
recorder tests and three existing road models; the owning probe reruns this
entry point with metadata models. Final browser-source compositions are Firefox
`evidence/P10/road-rendered-pagination-verification/20261024T130831.841962Z/report.json`
(114.137 + 95.917 seconds road commands, 1.035-second exact-reuse regression
wrapper), and Chromium `.../20261024T131237.301100Z/report.json` (162.927 + 143.085
seconds, other gates exact-current reuse). Total final road execution is 516.066
seconds, within the 7–12-minute preflight range. First mechanism runs and the
intentionally canceled regression are separate from these outcomes.

After the orchestration-only change, current wrappers are Chromium
`evidence/P10/road-rendered-pagination-verification/20261024T131951.626942Z/report.json`
and Firefox `.../20261024T131855.149212Z/report.json`. They reuse all already-current
browser/native gates. The Chromium wrapper deliberately resumes a stale aggregate
via baseline `stale-aggregate-reuse.json`: all 12 individual domain/CI candidates
are independently reused, with current owning roads supplied separately. Resume
expansion emits safe correlated status/fallback diagnostics and preserves the
engine/base/grep/count constraints. Baseline `orchestration-selection-check.json`
records Firefox rejected for a Chromium slot. No assertion or provenance gate is
weakened to save runtime; actual saved full-domain runtime is not newly measured.

Baseline `response-capture-audit.json` independently checks all 12 audit files:
580/580 bodies, exact raw SHA-256/UTF-8 byte counts, duplicate-preserving protocol
inventory, no-store headers and zero missing/extra/failed copies/page errors/
recorder diagnostics. Existing authoring/history/two-editor, pagination and
lost-reply/late-selection assertions all pass. Each prefix retains 25 owning
native inventories and actual restart. All 229 runtime files are unchanged.
The two old protocol gaps remain historical evidence; new captures are complete.

Recording command: `python3 scripts/roadlisting/record.py --rendered-pagination
--baseline evidence/P10/road-selection-baseline/20261024T125406.001501Z
--verification evidence/P10/road-rendered-pagination-verification/20261024T131951.626942Z/report.json
--peer-verification evidence/P10/road-rendered-pagination-verification/20261024T131855.149212Z/report.json`.
Then `python3 scripts/roadlisting/finalize.py --rendered-pagination --baseline
 evidence/P10/road-selection-baseline/20261024T125406.001501Z`. Execution state links
actual receipt/final report; final status controls that separate integrity gate.
Historical failures, uploads, sources, scenarios, active resources/releases and
supplemental scope remain preserved. No new human action or whole-unit lessons
file is due. Timeout follow-up is deferred by explicit user instruction unless
it recurs; routing-template ownership/admission remains the next main-plan slice.

## User-requested unchanged Chromium rerun — 24 October 2026 (passes)

The user explicitly requested another run after the retained diagnosis. Read the
current owner plan/checklist/validation and shared automation/pitfalls; reuse the
same P10-W01/P06-W04 prerequisite scope and actual prerequisite observations above.
Applicable prevention: CP-006/007/009/014/018/023. No tests, runtime source, browser
flags, assertions or deadlines change. Current observed host load is 7.03/9.22/
37.57, lower than the prior samples; this is an observation, not a causal finding.

Coverage/runtime selection: rerun the existing authoring/stale, pagination and
lost-reply/late-selection tests on pinned Chromium desktop at root/subpath (six
browser executions), owning native inventories and actual database/process restart
per prefix. Reuse the passing Firefox, telemetry and scoped regression reports
only after recursive exact input/artifact/child/binary checks. The resume selection
must reject Firefox children for the Chromium slots. Expected 5–10 minutes from
the prior healthy compositions; loaded-host failure time is not a runtime promise.
If the wrapper stops at a root failure, run the unchanged subpath selection
separately so the requested pair is observed. Preserve every previous failure.

Command: `python3 scripts/roadlisting/verify.py --rendered-pagination --resume
evidence/P10/road-rendered-pagination-verification/20261024T114320.894512Z/report.json`.
Fresh preservation baseline: `evidence/P10/road-selection-baseline/20261024T122626.765737Z`.
A pass can extend the accepted selected scope; it cannot establish the cause of
the earlier failures or close other browser/device/product/source/production gates.

### Actual rerun outcome

[Current Chromium composition](../../../evidence/P10/road-rendered-pagination-verification/20261024T122730.889432Z/report.json)
passes its first requested rerun: all six selected browser executions at root and
subpath, with 25 owning native inventories and actual database/process restart
per prefix. Road commands take 115.074 and 95.757 seconds (210.831 total), faster
than the 5–10-minute estimate; existing telemetry and scoped regressions are
recursively reused at exact current hashes. All six browser audits have zero page
errors. Each pagination audit retains one unavailable protocol response-body
capture (two total); missing bytes are not replaced or counted as captured.
Exact rendered values/page assertions and independent no-store headers pass. Each prefix restores 25 metadata
records, 54 revision/event counts and 53 historical documents. Oldest-page reads
remain rendered-before-restart proof; no new oldest-page recovery claim is made.

Runtime closure (229 files) and test SHA-256 are unchanged, as recorded in the
new baseline's `rerun-input-observations.json`. Observed load is 7.03/9.22/37.57
initially and 8.21/9.19/35.02 at the next sample; neither this comparison nor the
pass establishes the earlier failure cause. The previous seven failed
compositions and separate diagnosis retain their historical outcomes. The
rerun also preserves two Chromium protocol `Network.getResponseBody` failures
for HTTP-200 metadata record GETs (one per pagination case). The returned protocol
message mentions navigation, but no new navigation is established by that message.
Individual missing JSON bodies are not counted as captured evidence. Exact UI
page/order/history/value assertions and independent no-store headers pass; native
recovery evidence is separate. Baseline `chromium-rerun-capture-audit.json` binds
the raw audit hashes and marks complete protocol capture false. CP-014 is updated;
this unchanged rerun does not claim a capture-lifecycle fix. No further
browser rerun or broader matrix is needed without a changed risk or instruction.

Canonical recording combines this Chromium composition with the exact-current
Firefox composition: 12 selected road executions plus four existing workflow
executions, and their native/restart/scoped gates. Its receipt and final integrity
status are linked from execution state. Both selected engine/path gates now pass;
full browser/device/original/product/authenticated/source/India/operator/production
and whole-unit acceptance stay open. Next safe implementation remains P10-W03
routing-template ownership/admission. No new human action or whole-unit lessons
file is due.

### Combined canonical recording

[Combined receipt](../../../evidence/P10/road-rendered-pagination-acceptance/20261024T123537.368833Z/receipt.json)
passes with four exact historical source continuations and 16 accepted browser
executions: 12 selected road executions across Chromium/Firefox and both prefixes,
plus four existing workflow executions. This user-requested rerun contributes six
fresh Chromium executions; unchanged Firefox/telemetry/regression evidence is
referenced with recursive current input/artifact checks. Earlier failed runs are
not overwritten. Execution state records the later pass alongside the still
cause-unconfirmed diagnosis and two unavailable protocol-body captures. The next
safe action returns to routing-template ownership/admission. Final integrity
status is linked from execution state and controls that separate gate.

## Rendered road list/history pagination — 24 October 2026 (Firefox verified; Chromium open)

Selected the current next-safe P10-W03 slice. Read owner plan/checklist/validation,
P10-W01/P06-W04 maps prerequisites, OG04/OG05/OG09 actual observations, completed
OG01 lessons, shared automation/telemetry and the common pitfalls index.
Applicable prevention: CP-001/002/005/006/007/009/010/014/018/022/023/024.

Coverage/reuse review: inspected the existing road authoring/publication/two-editor
and lost-reply/late-selection journeys, spatial metadata journeys, shared
`useMetadata` controls, routing native pagination and existing recovery capture.
Native tests own 19/20/21 boundaries, hidden-row filtering, malformed cursors and
current authority; browser tests currently stop at one records page/seven history
rows. Spatial tests do not exercise routing transport. Extend the existing road
authoring journey with named pagination steps, reusing its saved section, original
record/seven revisions and UI helpers. Create only 20 additional records and 14
additional immutable revisions through rendered controls. Independent expected
ordering comes from UI-observed creation IDs sorted separately. Assert exact page
contents/cursors, reset controls, no skipped/duplicate IDs, tail record loading,
21 descending revisions, oldest immutable raw values, reasons, and retained local
draft/head while reading history. No state injection or duplicated fixture runner.

Selected verification: Chromium and Firefox desktop, the existing two editor
journeys at root and `/maps-service/` (eight browser executions), owning native
inventory and actual database/process restart per composition; existing telemetry,
scoped database/permission/control/metadata/area/saved-route/workflow and lifecycle/
CI/packaging gates reused only with recursively exact-current hashes. Keep the
existing 60-second per-journey deadline and all original assertions. Estimated
8–14 minutes from the preceding ~165–197-second browser compositions and scoped
regressions; added UI-write time is unmeasured. No other browser/device/full-original
gate is promoted. Freeze runtime/test inputs before verification. Baseline:
`evidence/P10/road-selection-baseline/20261024T111301.200047Z`.

First attempt `python3 scripts/roadlisting/verify.py --rendered-pagination --resume
evidence/P10/road-selection-baseline/20261024T111301.200047Z/reuse.json` is retained
at [failed composition](../../../evidence/P10/road-rendered-pagination-verification/20261024T111554.566623Z/report.json).
Chromium aborted at launch with SIGABRT/EPERM: zero passed, one launch failure,
one skipped journey. This is environment setup evidence, not a product result.
The wrapper retains native/restart outcomes separately. Retry the exact unchanged
suite through normal process permissions, without changing browser sandbox flags,
existing bounds or assertions. CP-009 updated; baseline retained-attempt hashes
preserve the first wrapper/native/browser material.

The [first permitted browser attempt](../../../evidence/P10/road-selection-browser/20261024T111847.497397Z/report.json)
failed a newly added test oracle: HTTP 200 and an exact revision-1 head were
followed by `Saved metadata revision 1. Current draft retained.`, while the test
expected no suffix. Current `useMetadata.load` advances the local version before
constructing that existing suffix. Use the existing success-prefix convention
plus independent exact head/raw assertions; no application behavior changed.
One protocol response capture error also remains in the failed audit; its cause
is unknown and no missing body is substituted. Preserve the full wrapper/native/
browser failure under baseline retained-attempt hashes; CP-002 updated.

Measured scope adjustment before retry: the old authoring journey consumed about
49 seconds before the new check (the entire failed test was 55.781 seconds).
A distinct isolated pagination test is necessary to preserve its 60-second bound
and useful failure diagnosis, rather than building a long combined scenario.
Reuse `open/add/preview/save`, owned store/HTTP audit and generic editor. The new
section creates 21 records and advances its own first record to 21 revisions
through UI actions; no existing mutation/authority assertion is removed. The
full road inventory increases from eight to nine tests, so the shared browser
runner's required count is updated. Select three journeys per project/path
(12 browser executions total). This shared runner source change also requires
fresh workflow browser parents at both hosting paths; other gates are recursively
reused only if current. Revised estimate 10–18 minutes; unchanged 60-second
per-test, 890-second browser-command and fixture budgets remain mandatory.

The [isolated test's first run](../../../evidence/P10/road-selection-browser/20261024T112229.988843Z/report.json)
passes the unchanged authoring journey in 59.449 seconds. Pagination creates all
21 records, passes exact 20/1 page IDs/cursor and loads the tail with exact values,
then hits its 60-second test limit at the refresh step. History steps did not
execute. This is partial bounded evidence, not complete pagination acceptance;
full screenshots/video/trace/native/wrapper bytes remain retained. No underlying
product latency cause is inferred from this observation.

Measured budget correction before the next run: assign only the new isolated
41-write pagination test a 180-second bound (roughly two measured 21-write
prefixes plus page/history assertions). Existing 60-second journeys, their action/
expectation limits, native fixture and product timeouts are unchanged. This
adjusts an initially unmeasured new fixture budget; it does not relax a product
acceptance contract. The 12 selected road executions and required fresh workflow
parents remain the selected inventory. Revised composition estimate remains
10–18 minutes for successful executions; earlier failed-attempt time is separate.

A later [unchanged existing authoring journey](../../../evidence/P10/road-selection-browser/20261024T112632.797505Z/report.json)
hits its original 60-second deadline before the concurrent winner save; both
pagination and lost-reply tests are unrun. Retained trace analysis in baseline
`chromium-deadline-diagnostic.json` observes map-ready waits of ~14.6/4.9/4.6
seconds and screenshots ~5.8/2.6 seconds; completed metadata HTTP calls return
200 in milliseconds. GPU ReadPixels warnings are observed, without claiming
they caused the delay. No page exception is reported. Underlying delay cause
remains unknown; preserve the existing deadline and retry unchanged separately.
Proceed first with the selected Firefox composition for independent progress;
Chromium acceptance stays open until its actual selected runs pass.

The [first Firefox root attempt](../../../evidence/P10/road-selection-browser/20261024T113033.390728Z/report.json)
also hits the existing 60-second authoring deadline while filling the second
editor's saved-section reference; pagination/recovery are unrun. Preserve all
first attempts independently. Baseline `host-observations.json` records actual
load averages 190.36/151.49/86.10, only 5,423 free 16-KiB pages, substantial memory
compression, and concurrent Java/compiler processes. These observations coincide
with slow browser actions; they do not prove the failure's causal chain. No
unrelated resource is stopped. Disk free dropped from ~11 GiB to ~6.3 GiB during
this interval. Audit the authorized cleanup allowlist at the idle fixture boundary,
then retry after independent source/evidence work; do not loosen existing browser,
HTTP or resource contracts. Firefox acceptance remains open.

Idle cleanup: [audit](../../../evidence/maintenance/cleanup-runs/20261024T113432.673165Z/report.json)
proposed only ~654 MB Go cache and a tiny npm cache, with no eligible old Docker
resource. I incorrectly supplied its receipt as an approved proposal despite the
existing CP-006 report-shape lesson; the [failure](../../../evidence/maintenance/cleanup-runs/20261024T113514.635329Z/report.json)
occurs before mutation. Read the actual `root/items[].relative_path` argument
contract and existing CP-006 recurrence. [Fresh allowlist apply](../../../evidence/maintenance/cleanup-runs/20261024T113654.234226Z/report.json)
passes all idle/reference/mount/allowlist checks and removes only those two
caches; no image, Docker resource, runtime binary, evidence or upload is removed.
Retain all three receipts and update the existing CP-006 entry, not a new one.

Because full selected attempts repeatedly stop before pagination, run only the
new Firefox pagination journey for independent diagnosis at its measured
180-second bound. This focused run cannot close the required selected authoring/
recovery/full-path composition or turn prior failed gates into acceptance. Full
selected verification stays open until its actual successful evidence exists.

The focused [Firefox pagination report](../../../evidence/P10/road-selection-browser/20261024T114018.026148Z/report.json)
passes in 45.748 seconds with no page/capture errors. Its [owning native report](../../../evidence/P10/road-runs/20261024T113757.796636Z/report.json)
passes 25 inventories and actual restart; 23 metadata records/45 revision-event
counts and 44 captured historical documents are restored. The oldest pagination
snapshot is read/rendered before restart; existing recovery captures only the
first bounded history page, so no oldest-page restart read is claimed. The
reviewed viewport capture shows the retained draft/reason and current revision 21;
the history panel is below its viewport, so this image is not visual proof of the
oldest snapshot. Exact rendered assertions own that result.

The unchanged [complete Firefox composition](../../../evidence/P10/road-rendered-pagination-verification/20261024T114320.894512Z/report.json)
passes six selected road browser executions across root/subpath, 25 native
inventories and actual restart per prefix, fresh telemetry and scoped regressions.
Each prefix restores 25 records, 54 revision/event counts and 53 captured historical
documents. Four fresh workflow browser executions pass because the shared runner's
road count changed. Current database/permission/control/metadata/area/saved-route,
lifecycle-owned CI and packaging are recursively reused at exact current hashes.
Commands take 125.692/100.739 seconds for the road prefixes, 32.938 telemetry and
148.863 regressions (~408 seconds overall). Original gates are not weakened.

The next [Chromium attempt](../../../evidence/P10/road-selection-browser/20261024T120149.347590Z/report.json)
fails before the road workflow: `Checking public map resources…` exceeds the
existing 25-second map-ready guard, followed by a six-second failure-screenshot
timeout. All road pagination/recovery journeys are unrun. Preserve its wrapper,
trace/video/logs separately; no readiness or capture timeout is raised. A new
host observation records load 98.59/118.90/123.26 (down from the earlier sample),
without establishing the cause. Retry this exact frozen Chromium composition once
more, with current Firefox/regression evidence available for safe reuse.

### Accepted scope and outstanding Chromium gate

The final [unchanged Chromium retry](../../../evidence/P10/road-selection-browser/20261024T120632.510545Z/report.json)
hits the original 60-second authoring deadline while reloading its saved section,
before the new pagination journey. Its [wrapper](../../../evidence/P10/road-rendered-pagination-verification/20261024T120531.295554Z/report.json)
remains failed, with both later journeys skipped. Seven failed compositions are
retained separately from the focused Firefox pass and complete Firefox selection.
Do not repeat or reinterpret these failed gates as passing. Their underlying
browser delay cause remains unknown despite the recorded host observations.

Accept only the actual pinned Firefox root/subpath slice: six selected road
executions plus four fresh existing workflow executions, 25 owning native
inventories/restart per prefix, fresh five-case safe telemetry, and recursively
exact-current database/permission/control/metadata/area/saved-route, lifecycle,
CI and packaging reports. The complete Firefox composition totals 408.231 seconds;
failed-attempt/native cold-build/diagnostic time is additional. Chromium, other
projects/devices, every full original scenario, product mounting/authenticated,
source/India/operator/production and routing-template ownership/admission remain
open. No required gate is dropped and no original scenario status is changed.

`road_rendered_pagination` records the selected accepted scope; its canonical and
final integrity references control those gates. The next safe action is the
retained Chromium composition under unchanged bounds when a workable execution
window exists, then routing-template ownership/admission. No whole-unit lessons
file or new human resource/action is due. All 229 application runtime files match
the baseline. The existing verify/record/finalize tooling gained the rendered
mode; no duplicate runner or application/response contract was introduced.

### Follow-up Chromium diagnosis requested by the user

After the user asked whether the cause was identified, inspect retained traces
instead of launching another unchanged run. [Trace analysis](../../../evidence/P10/road-chromium-diagnosis/20261024T121837.694529Z/report.json)
records exact trace/source/host-observation hashes. The map-readiness failure has
46 recorded requests, all HTTP 200, maximum 115.178 ms. Public styles/fonts/tiles
and the MapLibre worker resource complete. Source `Workspace.tsx` awaits
`verifyAssets` before MapLibre creation, and only its permitted `idle` callback
sets ready. Worker/tile requests therefore locate this failure after asset
verification; the initial status text alone does not mean downloads are blocked.
The next attempt has 99 HTTP-200 requests, a ~21.2-second map-ready wait and a
reported 3426.682-ms worker resource on reload before the cumulative journey
limit. The recorded resource duration is not proof of worker execution time.

This narrows the stage to map/worker/render/idle scheduling or readiness delivery.
Root cause is still unconfirmed: current evidence does not separate CPU scheduling,
memory pressure, software graphics or a lifecycle defect. GPU warnings and host
load are possible contributors only. The next discriminating diagnostic is a
controlled browser performance trace plus safe readiness-stage/event-loop timing;
keep original deadlines. Execution state links this non-acceptance analysis and
its SHA-256 separately from the accepted Firefox pagination scope. No application
runtime source or published response is changed by this inspection.

Canonical recording of the bounded Firefox scope passes with 16 exact source
continuations and ten accepted browser executions (six road plus four workflows).
Seven failed compositions and the separate focused Firefox pass remain preserved.
Final contract/plan/execution/proof-integrity checks follow; their actual status
controls final integrity rather than this recording receipt alone.

## Bounded road list/history pagination — 24 October 2026 (native runtime verified)

Selected from the current P10-W03 checkpoint with exact P10-W01/P06-W04
maps engineering prerequisites. Read owner plan/checklist/validation, current
tracker, shared automation/telemetry, OG04/OG05/OG09 actual observations and
completed OG01 lessons. Open predecessor units have no completion-only lessons.
Applicable prevention: CP-001/002/005/006/007/018/022/023/024.

Mandatory coverage/runtime preflight: inspected `runRoadMetadataEditor`, current
road list/history implementations, shared `PageWhereFor`, spatial
`MetadataPrivatePagesAndTemplateVisibility` and lifecycle history paging,
`useMetadata` next/older controls and existing rendered metadata/road journeys.
Road coverage currently has one-record lists, single-page history, malformed URL
encoding, denial, stale catalogue/section and resource/concurrency barriers.
Spatial paging is a separate domain contract; it does not exercise routing SQL.
The two retained cursor patches cover distinct missing HTTP parsing/domain
rejection paths and will extend the existing helper without replacing assertions.

Extend that same native HTTP inventory with an isolated child subtest for exact
19/20/21 list/history boundaries, sorted independent receipt IDs, complete
multi-page enumeration and empty terminal pages, hidden records before LIMIT,
current grants on the next page, stale catalogue/section cursor refusal and
immutable history reasons/raw precision. A separate subtest is justified by its
42-record/21-revision state, keeping prior count/authority assertions independent;
reuse the current store, identities, HTTP/no-store helper and owned DB fixture.
No new fixture runner, duplicated pure JSON bounds or browser matrix is needed.
This slice verifies native/HTTP pagination; rendered next/older-page acceptance
remains open. Application runtime code is expected unchanged.

Planned verification: integration compile, owning native road/restart once,
then `scripts/savedselection/regress.py` through the existing road-list wrapper,
with recursive exact-current reuse of database, permission/control, metadata,
area, saved-route/restart and workflow reports. Required fresh lifecycle-owned
CI/integration compilation and packaging reflect changed Go tests. Estimated
5–8 minutes from preceding 274-second test-only regression and ~20-second road
fixtures; additional case cost is unmeasured. No full browser/device/original
scenario gate is reduced or promoted. Baseline source/proof/upload snapshots:
`evidence/P10/road-selection-baseline/20261024T103451.590803Z`.

### Current native outcome

`python3 scripts/roadlisting/verify.py --pagination --resume evidence/P10/road-selection-baseline/20261024T103451.590803Z/reuse.json`
passes its first owning native attempt:
[road report](../../../evidence/P10/road-runs/20261024T103741.767336Z/report.json).
The 24 required native inventories and existing restart seed/recovery pass;
`BoundedRecordAndHistoryPagination` takes 0.57 seconds inside a 3.82-second
native inventory. Its 42 private records and 21 immutable revisions use the
existing owned store/HTTP fixture. Both retained cursor patches are applied and
pass alongside original URL-decoding/no-store/revision-count assertions. All
229 application runtime sources remain unchanged; no product defect was found.
The existing restart seed is owning-suite recovery, not a claim that every new
pagination fixture/history page was re-read after restart. Rendered next/older
pagination remains unexecuted. [Current verification](../../../evidence/P10/road-pagination-verification/20261024T103741.438599Z/report.json)
passes owning native/restart in 110.747 seconds and
[scoped regressions](../../../evidence/P10/saved-selection-regressions/20261024T103932.335930Z/report.json)
in 232.024 seconds: fresh lifecycle-owned CI (179 Go race methods, integration
compilation/vet/modules, generated types/web build, 54 HTTP observations), all
eight lifecycle and five packaging cases. Database, permission/control, metadata,
area/revision, saved-route/restart and four existing root/subpath workflow browser
executions are reused only after recursive exact-current input/artifact/binary
verification. No new browser execution or full original scenario result is claimed.
The native composition plus regressions takes 342.771 seconds, within the 5–8
minute preflight. Native compilation caches were rebuilt after prior cleanup;
no command deadline or acceptance assertion changed. No acceptance failure or
selective retry occurred in this continuation.

The existing `scripts/roadlisting/{verify,record,finalize}.py` workflow gained
`--pagination`; no duplicate runner was added. Recording requires its new native
subtest marker, current restart/regression gates and the complete unchanged
runtime closure, then retains predecessor manifests/source bytes. Canonical and
final integrity reports are linked by `road_pagination` /
`road_pagination_final_evidence` in execution state; their actual statuses control
those gates. All original scenario statuses/resources/source documents/uploads
and the separate supplemental plan remain preserved. Next: rendered road
next/older-page verification and routing-template ownership/admission. Whole OG19,
product mounting/authenticated/source/India/device/operator/production acceptance
remain open; no completion-only lessons file or new human action is due.

## Road stale-editor comparison — 24 October 2026 (selected Chromium/Firefox runtime verified)

Checked other chats before selection: `Small MapsService tasks for another agent`
(01a16c85-b329-7d42-be76-44417dfc21ea) is reviewing a read-only pagination coverage
report; `MapsService — road metadata mutation and revocation checks` is idle after
verified closeout. This continuation leaves pagination implementation/review alone.
Read owner plan/checklist/validation, exact P10-W01/P06-W04 dependencies, OG04/OG05/
OG09 implementation observations and completed OG01 lessons; open prerequisites
have no whole-unit lessons. Applicable pitfalls: CP-001/002/005/006/007/009/010/
014/018/019/021/022/023/024. Baseline:
`evidence/P10/road-selection-baseline/20261024T065613.797910Z/`.

Mandatory coverage/runtime preflight: read the shared `useMetadata` hook and
transport, area metadata two-editor/late-load/denial tests, road authoring and
lost-acknowledgement/selection-fencing journeys, and native authority barriers.
Area tests already verify the generic compare/reload behavior. The road adapter
has a different subject/authority/transport, but its existing rendered authoring
journey does not exercise two editors. Extend that journey using its existing
owned section/record; no separate test, fixture or application change is needed.
Add second-page console/network/response observation to the existing audit helper.
Assert real stale 412, raw decimal/null draft retention, independent source/UTC/
reason fields, current winner comparison, unchanged original If-Match after
comparison, a second 412, explicit reload/reapply to the next revision, exact
subject/record and immutable winner history. No fixture state injection or
HTTP mutation replaces the rendered workflow. Existing lifecycle and late-read
assertions remain unchanged. Full browser matrices keep their historical scope.

Reuse existing road-list verify/record/finalize tools through `--stale-editor`;
recording requires unchanged complete application runtime sources and the retained
412/412/200 precondition observations. Selected runs: the two existing road
metadata journeys on Chromium desktop at root/subpath (four fresh executions),
including owning native inventories and actual database/process restart. Audit
current telemetry and scoped native/domain/workflow/CI/lifecycle/packaging reports
recursively; rerun only invalidated reports. Expected runtime about 10–15 minutes,
including cold caches/setup and integrity recording. Measure actual runtime and
retain every first failure separately from retry. No product mounting, original
scenario promotion, full browser/device/authenticated/source/India/production or
whole-unit completion is claimed. No new human resource is required.


### First launch failure

The first selected run `evidence/P10/road-stale-editor-verification/20261024T065857.942851Z/report.json`
fails before any page/journey assertion. Its road child
`evidence/P10/road-runs/20261024T065858.283029Z/report.json` and browser child
`evidence/P10/road-selection-browser/20261024T070055.221213Z/report.json`
retain SIGABRT and EPERM during browser launch; the second selected test did not
run. Model/unit/native builds and database startup pass. The session incorrectly
used the restricted launch context despite the existing macOS guide. Follow its
prescribed reviewed host execution path for the selective retry; keep browser
pins, sandbox settings, budgets and all assertions unchanged. This is a launch
failure, not evidence of a map-page or stale-comparison defect.

The first permitted-host retry (`evidence/P10/road-stale-editor-verification/20261024T070246.211527Z/report.json`)
launches successfully but times out in the pre-existing post-reload selector click,
before the added stale-editor sequence. Browser report
`evidence/P10/road-selection-browser/20261024T070310.359233Z/report.json`
retains screenshots/video/trace/network; the screenshot displays Checking public
map resources, with no page errors. The exact cause of that startup delay remains
unconfirmed. Reuse the existing opening helper's 25-second map-ready assertion
after reload and before the second page's controls, without changing any action,
assertion, test or application timeout. Preserve this harness failure separately
from the corrected selected run and the initial launch failure.

During review of the next in-flight attempt, the new comparison oracle was
found to assert numeric `subject_revision: 1`. The frozen metadata-record schema
requires a string reference. Stop only the positively
identified owned verifier (PID 74159) through its existing SIGTERM cancellation
handler, retaining `evidence/P10/road-stale-editor-verification/20261024T070457.834513Z/report.json`
and `evidence/P10/road-runs/20261024T070458.071846Z/report.json`. The latter confirms
owned client/stack cleanup exit 0. This is an interrupted invalid test expectation,
not a passing run or observed application failure. Correct the literal to
`"subject_revision":"1"`; retain raw high-precision attribute checks without
round-tripping them through JavaScript Number. No runtime source or timeout changes.

The next current attempt (`evidence/P10/road-stale-editor-verification/20261024T070638.801568Z/report.json`)
fails the unchanged initial 25-second map-ready gate, before any editor action.
Its browser child `evidence/P10/road-selection-browser/20261024T070714.471004Z/report.json`
retains trace/video and HTTP/service logs. [evidence/P10/road-stale-editor-development/20261024T071025.939361Z/report.json](../../../evidence/P10/road-stale-editor-development/20261024T071025.939361Z/report.json)
extracts the hash-checked trace's observed successful assets/tiles and GPU warnings;
neither establishes the missing-idle cause. Host process inspection finds no new
owned leftover test browser; old unrelated processes remain untouched. Retain
unknown cause, record runtime expansion due to these failures, and make one
unchanged selected retry with all original budgets and assertions.

The unchanged Chromium retry (`evidence/P10/road-stale-editor-verification/20261024T071028.990146Z/report.json`)
reaches the existing post-reload capture step, then times out before the new
comparison sequence. Keep its Chromium failure open. Revised bounded selection:
same two journeys and all assertions/budgets on pinned Firefox desktop at both
prefixes, to distinguish engine-specific execution while continuing independent
verification. No full matrix, Chromium, or original scenario acceptance is claimed.
`--project firefox-desktop` is confined to `--stale-editor`; the recorder requires
matching selected projects at both prefixes and records that engine explicitly.
Expected additional execution about five minutes plus integrity recording. Existing
exact-current telemetry/domain/workflow/CI/lifecycle/packaging reuse stays strict.

The first selected Firefox attempt (`evidence/P10/road-stale-editor-verification/20261024T071938.811840Z/report.json`)
reaches the added two-editor sequence: the stale save is refused and local draft
is retained. Comparison fails only because the test expected input property order,
while the response canonicalizes attributes (`decimal` before `note`). The raw
decimal and current revision in the observed response are exact. Keep browser
report `evidence/P10/road-selection-browser/20261024T072039.033918Z/report.json`,
screenshots/trace/video and original test bytes. Use independently written
canonical-order fixture literals for the exact-text comparison and explicit
reload; preserve high-precision raw checks and all other assertions. No runtime
fix or timeout change is needed. This is a test-oracle correction; rerun the same
selected Firefox inventory before any verification claim.

### User-requested Chromium rerun and current combined scope

After asking about network issues, the user explicitly requested a Chromium rerun.
The retained traces use localhost assets/tiles; successful HTTP responses do not
establish a WAN cause. [Fresh Chromium root/subpath composition](../../../evidence/P10/road-stale-editor-verification/20261024T073957.993710Z/report.json)
passes unchanged assertions/budgets: root browser execution 57.574 seconds,
subpath 43.890 seconds; parent runs 106.224/90.430 seconds. Each prefix passes the
two selected journeys, 25 native inventories, 30 existing authority barriers and
actual database/process restart. The earlier failures stay failed/interrupted;
the underlying Chromium delays remain unknown. Current selected Chromium coverage
now passes, alongside the four Firefox executions below: eight fresh browser
executions total, not a full project/device matrix. No runtime source change.

Source review of the new project option found that an exact source hash alone
would allow the resume helper to reuse a different engine's browser selection.
The requested Chromium invocation explicitly omitted prior browser parents, so it
was fresh. Add a strict engine/base/grep/count/restart check to reuse, and verify
it with 12 actual-report positive/cross-engine/cross-prefix assertions:
[selection checks](../../../evidence/P10/road-stale-editor-development/20261024T074334.124653Z/selection-checks.json).
[Current Chromium composition](../../../evidence/P10/road-stale-editor-verification/20261024T074334.199075Z/report.json)
and [current Firefox composition](../../../evidence/P10/road-stale-editor-verification/20261024T074408.785031Z/report.json)
then pass using only exact matching current child reports; zero extra browser
executions. The recorder accepts `--peer-verification` under stale-editor mode,
checks the same gates/precondition observations for each selected engine and
counts distinct browser children. This preserves the required engine/path
boundaries rather than making a cross-engine reuse claim.

The first Firefox-only [canonical receipt](../../../evidence/P10/road-stale-editor-acceptance/20261024T073516.168573Z/receipt.json)
passes, preserving four previous proofs. Baseline for the combined continuation:
`evidence/P10/road-selection-baseline/20261024T074201.293010Z/`; it preserves that
recording and all six earlier failed/interrupted attempts. Combined canonical/
final status is linked by `road_stale_editor` / `road_stale_editor_final_evidence`
in execution state. The remaining scope is bounded list/history pagination,
routing-template ownership/admission and unexecuted browser/device/full original
acceptance. Selected Chromium no longer has an open current failure gate.

### Current verified result and remaining scope

`python3 scripts/roadlisting/verify.py --stale-editor --project firefox-desktop
--resume evidence/P10/road-selection-baseline/20261024T065613.797910Z/stale-editor-resume.json`
passes: [composition](../../../evidence/P10/road-stale-editor-verification/20261024T073104.239135Z/report.json).
The [root](../../../evidence/P10/road-runs/20261024T073104.354689Z/report.json)
and [subpath](../../../evidence/P10/road-runs/20261024T073207.195765Z/report.json)
each pass 25 owning native inventories, 30 existing transaction barriers, actual
database/process restart and the two selected Firefox journeys (four fresh browser
executions total). Browser execution takes 20.779 and 24.694 seconds; parent runs
62.526 and 65.128 seconds. Each browser captures exactly two 412 writes with
ETag revision 5, followed only after explicit reload by one successful revision-6
precondition producing revision 7. Exact raw decimal/null values, sources, UTC
intervals/reason, record/subject/revision, seven-row immutable history and preserved
winner revision pass. Second-page HTTP, console and network events join the shared
audit. The extended suite keeps all original publication/recovery/fencing assertions.
All 229 application runtime sources remain unchanged.

Fresh [telemetry](../../../evidence/P03/telemetry/20261024T073312.565861Z/report.json)
passes at original budgets (35.929 seconds). The
[scoped regression audit](../../../evidence/P10/saved-selection-regressions/20261024T073348.518411Z/report.json)
takes 1.300 seconds: database, permission/control, metadata/area, saved-route,
root/subpath workflow, lifecycle-owned CI and packaging are reused only after
recursive input/artifact/binary checks. The fresh root road report is reused once.
Those unchanged reports retain 179 Go race methods, eight lifecycle/five packaging
cases and four workflow browser executions; they are not new executions here.
The complete successful composition takes about 165 seconds. Six earlier failed/
interrupted attempts and 1,805 immutable files are enumerated with hashes in the
baseline `retained-attempts.json`. Restarts/user interruptions and retained setup/
Chromium/oracle failures explain wall-clock expansion beyond the initial estimate.

The retained Firefox capture was visually inspected: the local fields and old
revision remain visible alongside the ready map. Comparison content is below that
viewport; its exact value is asserted by the rendered journey and retained trace,
not inferred from this screenshot. No physical-device/accessibility or full-matrix
visual acceptance follows. The earlier Chromium initial/reload/capture failures retain their historical
status and unknown cause; the later requested Chromium rerun above passes. No
runtime bug/fix was found. Canonical and final integrity status will be linked by
`road_stale_editor` / `road_stale_editor_final_evidence` in execution state.
Next independent work: bounded list/history pagination, routing-template ownership/
admission, and unexecuted browser/device acceptance. Full original/
product/authenticated/source/India/device/operator/production gates stay open.

### Combined recording and idle cleanup

[Combined canonical recording](../../../evidence/P10/road-stale-editor-acceptance/20261024T074503.133764Z/receipt.json)
passes with both selected engines and four preserved previous proof versions.
The receipt distinguishes eight fresh Chromium/Firefox browser executions from
four exact-current reused workflow executions (12 distinct accepted browser
executions total). Original scenario statuses, sources/uploads, release/resources,
main-plan scope and 229 runtime sources remain unchanged. Full project/device/
original/authenticated/source/India/operator/production gates remain open.

At the completed-build/fixture idle boundary, the
[cleanup audit](../../../evidence/maintenance/cleanup-runs/20261024T073655.420753Z/report.json)
proposed only two disposable caches and no Docker resources. The reviewed
[exact-path proposal](../../../evidence/P10/road-stale-editor-development/20261024T074334.124653Z/cleanup-approved-paths.json)
retains its audit hash. The initial automatic permission review timed out before
launch; its one permitted retry launched normally. The
[passing apply](../../../evidence/maintenance/cleanup-runs/20261024T100720.895277Z/report.json)
removes `.tools/go-cache` (737,353,728 allocated bytes) and `.tools/npm-cache`
(40,960 bytes), with zero Docker removals. Evidence, historical/runtime binaries,
original resources/uploads and other projects remain preserved. No global prune.
Final integrity status is linked by `road_stale_editor_final_evidence` in state.

## Current-section mutation and revoke barriers — 24 October 2026 (bounded runtime verified)

Selected from the checkpoint after the verified single-transaction listing slice.
Read owner plan/checklist/validation, current source and prerequisite observations
in OG01/OG04/OG05/OG09. Applicable pitfalls: CP-001/002/005/006/007/008/009/015/
018/022/023/024. Baseline: `evidence/P10/road-selection-baseline/20261024T062759.127196Z/`.
Preserve all existing changes, original scenarios, uploads, releases and resources.

Mandatory coverage/runtime preflight: reviewed `runRoadMetadataEditor`, road
selection/enrichment/correction barriers, access `Mutate`/`Apply`/`Grant`/`Revoke`,
and area `RevocationSerializesBeforeAndAfterSaveAndReplay`. Current editor tests
cover sequential related-road denial/replay, stale section/catalogue, strong record
preconditions, exact values, lifecycle/history and small-pool lists. Area barriers
cover spatial saves, not routing section/road/head locks. The gap is actual
serialization of each routing editor mutation against current section revision,
section grant, durable-road grant and (for existing records) record grant changes.
Extend the existing editor inventory with a distinct native barrier subtest for
diagnosis; reuse fixture identities/catalogue/selection/document and access APIs.
Use independent owned mutable resources per case and real PostgreSQL blocker PIDs.
Pause the transaction at commit only in the native test wrapper; add no product
hooks. Verify both authority-first rejection with zero effects and write-first
single commit followed by refusal of exact receipt replay and a fresh command.
Original JSON/publication/browser assertions remain with their current owners.

Planned commands: integration compilation, existing `probe_roads.py` native and
actual restart, lifecycle-owned CI and packaging; reuse exact-current prerequisite
reports recursively where the existing harness supports it. Start with the native
inventory (prior native execution ~12 seconds plus setup/cold compilation), then
scope regressions to changed closures. Expected complete checks ~10–15 minutes;
measure actual execution. No browser UI or runtime source change is planned, so
unchanged rendered matrices retain their original scope rather than being rerun
or relabeled. If a runtime defect is found, revise this preflight before expanding
the affected gates. Full original/authenticated/source/India/device/operator/
production acceptance remains open. No whole-unit lessons file is due.

### Observed results and exact reuse

The first [native inventory](../../../evidence/P10/road-runs/20261024T063238.316130Z/report.json)
passes all **30** new cases and the existing 24 top-level native inventories,
including the owning native curved catalogue and actual database/process restart.
The new barrier group takes **0.58 seconds**, the complete native inventory
**1.76 seconds**; the wrapper takes **77.925 seconds**, including build/setup and
restart. Each case owns independent roads, catalogue, section, records and grants.
The fixture reuses current catalogue/selection/document helpers and actual access
Grant/Revoke/ReviseSection methods; an outer owned transaction and a test-only
commit wrapper force both real lock orders. Exact PostgreSQL blocker PIDs must be
observed within two seconds, below the unchanged three-second application lock
timeout. Context cancellation, rollback and worker completion bound fixture cleanup.

For create/replace/publish/withdraw, section-revision and section/road-grant changes
are independently tested; existing-record actions also cover record-grant changes.
Authority-first operations return the owning stale/not-found error and empty
receipt with no domain/authority/event/receipt/outbox changes. Write-first operations
commit one exact document/head/lifecycle and joined event/receipt/outbox, then both
the original command and a fresh key are refused under the changed authority.
These are native transaction assertions, not rendered editor or authentication
journeys. The existing restart assertions pass; they do not enumerate all new
barrier-created rows after restart. Prior authoring/browser-specific restart
evidence retains its own original scope. No application defect was found or runtime
fix made. The recorder requires all **229 application runtime sources** to match
the baseline, including detection of added/removed runtime files.

`python3 scripts/roadlisting/verify.py --authority --resume
evidence/P10/road-selection-baseline/20261024T062759.127196Z/authority-resume.json`
passes: [verification](../../../evidence/P10/road-authority-verification/20261024T063523.947597Z/report.json),
[scoped regressions](../../../evidence/P10/saved-selection-regressions/20261024T063524.061759Z/report.json).
Recursive input/artifact/binary checks reuse exact-current database, permission,
control, metadata, area, saved-route and root/subpath workflow reports. The fresh
road report is reused once rather than launched twice. Four existing workflow
browser executions remain exact-current reused evidence; **zero new browser
executions** are claimed. Earlier broad matrices retain their historical scope.
Lifecycle/CI and packaging are freshly executed because their source closures
include the changed native test. Current CI passes **179 Go race methods**, nine
foundation runner tests, integration compilation, vet/module verification,
generated types/web build and 54 HTTP observations. Eight lifecycle and five
packaging cases pass. Scoped regression time is **274.097 seconds** (lifecycle
262.117 seconds, packaging 11.127); verification including reuse audit takes
274.760 seconds. No acceptance failure or retry occurred in this slice; expected
lifecycle negative controls remain labelled controls. Prior failures remain intact.

The existing road-list verifier/recorder/finalizer gain `--authority`, preserving
their original listing mode instead of duplicating runners. Recording checks all
30 named cases and required current gates before canonical writes. Canonical and
final integrity status are linked from `road_authority` / `road_authority_final_evidence`
in execution state after closeout. Next is bounded list/history pagination,
explicit stale-editor comparison and routing-template ownership/admission. Full
original/authenticated/source/India/device/operator/production acceptance stays open.

### Idle cleanup

After builds finished, the [audit](../../../evidence/maintenance/cleanup-runs/20261024T064012.298281Z/report.json)
proposed only `.tools/go-cache` (971,427,840 allocated bytes) and `.tools/npm-cache`
(39,858,176 bytes). Following CP-006's report-shape prevention, the
[exact-path proposal](../../../evidence/P10/road-authority-cleanup/20261024T064012.298281Z/approved-paths.json)
uses the inspected `root` / `items[].relative_path` schema and retains the source
audit hash. The [passing apply](../../../evidence/maintenance/cleanup-runs/20261024T064045.459998Z/report.json)
removes those two disposable caches and zero Docker resources. Evidence, pinned
tools, original uploads/data, runtime binaries and other projects remain preserved.
Recorded allocated bytes are not a guarantee of physically reclaimed APFS space.

## Single-transaction road metadata listing — 24 October 2026 (bounded runtime verified)

Selected from current checkpoint under exact P10-W01/P06-W04 maps prerequisites.
Read current owner plan/checklist/validation, common pitfalls, OG01 completed
lessons and OG04/OG05/OG09 actual prerequisite observations. Applicable prevention:
CP-001/002/005/006/007/008/009/015/018/022/023/024. Existing unrelated native-PostGIS
and road-authoring edits are preserved. Product mounts and identity remain deferred.

Mandatory coverage/reuse/runtime preflight: reviewed access `PageWhere`/`Apply`,
road editor `ListRecords`, selection HTTP/editor native inventories, enrichment
pagination/cancellation and access policy/telemetry privacy tests. Existing listing
opens PageWhere inside Apply, holding one pool connection while acquiring another.
A distinct native small-pool/concurrent-list subtest is justified by that resource
fault and diagnostic isolation; use the existing owned database/catalogue/identities.
Extend existing editor HTTP list assertions for record/section/road grants and
stale catalogue/section filtering. Preserve generic value and publication owners.
Extend the existing telemetry diagnostic privacy case for code-owned page stages.
No new browser journey or repeated generic JSON-boundary test is needed.

Plan: share access authorization and page projection inside one transaction,
retaining actor/section/road/head/catalogue/record locks through commit. Verify
one-connection success, concurrent calls on a constrained pool, cancellation and
subsequent recovery; retain current grants/revocation and exact list items.
Run existing focused Chromium authoring/recovery journeys at both hosting paths
(~2 minutes each based on native rollout), owning native/restart proof and serial
affected native permission/control/metadata/area/saved-route, lifecycle-owned CI
and packaging gates (~8–12 minutes). Reuse only exact-current recursively verified
reports and binaries, including unchanged native curved catalogue inputs. Earlier
full browser matrices remain historical; this change adds no UI behavior. Required
full original/authenticated/source/India/device/operator/production gates stay open.
Baseline: `evidence/P10/road-selection-baseline/20261024T043554.941977Z/` retains
all canonical proof/input versions, scenario state and upload/supplement hashes.
The first wrapper (`road-runs/20261024T043739.678881Z`) timed out in Go contract
setup before any native assertion. A separate prior-source reproduction
[`road-runs/20261024T043931.044217Z`](../../../evidence/P10/road-runs/20261024T043931.044217Z/report.json)
reaches native tests: MaxConns=1 single-list and MaxConns=2 concurrent lists both
fail with `authority unavailable` at their unchanged three-second test context.
Native runtime is 12.33 seconds, with the resource cases taking 6.03 seconds.
Exact old editor bytes were restored only for this reproduction, then the fixed
source was restored before current acceptance. Ordinary access/roads/httpapi race
checks pass (2.425/2.949/2.097 seconds reported test execution; cold compile was
additional). Shared pool/API, diagnostic and privacy changes now require the fresh
scoped verification below. CP-024 records the observed nested-checkout mistake.

The first corrected native/browser wrapper
[`road-runs/20261024T044248.425462Z`](../../../evidence/P10/road-runs/20261024T044248.425462Z/report.json)
passes all resource cases (0.37 seconds total; pool 1: 0.16, pool 2: 0.21),
then Chromium aborts at launch with SIGABRT. Its first browser test fails at setup,
the second is unrun; no rendered acceptance is claimed. The exact body/trace and
native outputs remain retained. The first requested elevated retry did not execute
because automatic approval review hit the usage limit, rather than determining
that the action was unsafe. After the user reported the reset, the same authorized
isolated runner resumed with required permission. No test limit or assertion changed.
The first permitted browser run
[`road-selection-browser/20261024T044901.343058Z`](../../../evidence/P10/road-selection-browser/20261024T044901.343058Z/report.json)
then timed out at unchanged map readiness (25 seconds), before road authoring.
Retained screenshot shows a rendered map with the checking status; trace records
successful asset/tile responses and no JavaScript errors. The logs do not prove
why idle/readiness did not complete. A separate unchanged retry keeps the same
pinned browser/dependencies, fixtures, bounds and assertions; it is not an automatic
acceptance retry or a relabeling of this failed run.



### Current selected runtime verification

The separate unchanged retry passes both selected Chromium authoring/lost-reply
journeys at root and subpath, with 25 owning native inventories and actual
PostGIS/process restart per prefix:
[root](../../../evidence/P10/road-runs/20261024T045121.586903Z/report.json),
[subpath](../../../evidence/P10/road-runs/20261024T045359.258116Z/report.json).
The one/two-connection native cases pass in 0.16/0.11 seconds per prefix; each
runs eight concurrent lists per pool, cancellation and recovery, exact record ID/
revision/lifecycle and no leaked acquired connection. The existing HTTP inventory
now independently covers hidden/current-granted records, revoked road access,
changed trusted catalogue and current-section revision filtering. Restart
recovers four metadata records with eleven exact historical revisions/events
per prefix, including two browser-authored records and two inspection seeds.

Wrapper elapsed times are 157.445 seconds root, 62.735 seconds subpath;
selected browser execution itself took 1.6 minutes / 22.3 seconds. This is bounded
execution observation, not a rated capacity claim or proof of the prior readiness
failure's cause. The [five-case telemetry/privacy harness](../../../evidence/P03/telemetry/20261024T045501.942597Z/report.json)
passes (14.272-second wrapper), extending the existing cause/privacy assertions to
all eight code-owned authority-page stages without private resource/cursor/SQL
values in diagnostics. Current scoped regressions pass as recorded below; earlier full five-browser
matrices remain historical. Canonical recording passes; the final integrity report is linked from execution state.

### Current scoped regressions and remaining acceptance

The [verification composition](../../../evidence/P10/road-list-verification/20261024T045121.357764Z/report.json)
and [serial regressions](../../../evidence/P10/saved-selection-regressions/20261024T045516.167030Z/report.json)
pass. Ten permission and ten control cases, owning metadata/area/saved-route
inventories and restart, four existing Chromium privacy workflow executions,
eight lifecycle cases and five packaging cases pass. Current lifecycle-owned CI
passes 179 Go race methods, nine foundation runner tests, integration compilation,
vet, modules, types/web build and 54 HTTP schema observations. The metadata schema
observation method retains its owning native-harness execution rather than CI.
Database proof is reused at exact current input/artifact/binary hashes; fresh root
road native/browser/restart proof and lifecycle-owned CI are reused once. No broad
five-project browser matrix is relabeled current or rerun without a changed UI risk.

Actual scoped regression time is 588.927 seconds (9.82 minutes), within the
preflight's 8–12 minute estimate. Workflow root/subpath wrappers take 67.247/72.150
seconds; lifecycle including CI takes 220.293 seconds; packaging takes 12.213.
The complete successful verification composition takes about 13.7 minutes including
both road wrappers and telemetry. First setup, prior-source resource, sandbox and
map-readiness failures remain separate with exact input/artifact hashes in the
baseline's `retained-attempts.json`; the passing retry does not diagnose the prior
map-readiness failure.

This completes the selected bounded listing resource slice. Next is current-section
mutation/revoke barriers, bounded list/history pagination, explicit stale-editor
comparison and routing-template ownership/admission. Product metadata handlers
remain unmounted. Full original/authenticated/source/India/device/operator/
production acceptance and whole OG19 stay open; no whole-unit lessons file or new
human resource is due. Canonical recording passes with 101 predecessor proof continuations and eight current browser executions. The final integrity report is linked from `road_listing_final_evidence` in execution state; its status controls that gate.

### Retained recording failure

The first [recording preparation](../../../evidence/P10/road-list-acceptance/20261024T050608.318712Z/failure.json)
failed on a Python path-indexing typo while auditing historical artifact paths.
Its receipt records `canonical_writes_started=false` and retains the executing
recorder source. Correct path composition uses the Path `/` operator. No runtime
source/test or canonical status changed; the next full preparation still verifies
every input, historical artifact, report and binary before publication.

### Canonical recording

The [corrected canonical receipt](../../../evidence/P10/road-list-acceptance/20261024T050644.681119Z/receipt.json)
passes with 101 exact predecessor proof continuations and eight current browser
executions. All previous manifests/artifacts and original source/scenario/resource
state are retained. The current P10-W03 canonical manifest remains below the
existing repository size limit; no hashes, assertions or source gates were dropped.
`road_listing_final_evidence` in execution state points to the final scoped report.

### Idle-boundary cleanup

The [audit](../../../evidence/maintenance/cleanup-runs/20261024T060041.540318Z/report.json)
proposed only `.tools/go-cache` (1,248,219,136 allocated bytes) and
`.tools/npm-cache` (39,882,752 bytes). The first apply supplied that run receipt
where `--approved-report` requires a `root`/`items[].relative_path` exact-path
proposal. The [format failure](../../../evidence/maintenance/cleanup-runs/20261024T060149.424145Z/report.json)
stopped before mutation. After inspecting the owning CLI, the corrected proposal
retained the audit's SHA-256 and only those same two paths. The
[passing apply](../../../evidence/maintenance/cleanup-runs/20261024T060534.124717Z/report.json)
removes both caches and zero Docker resources. Existing reference, idle, mount and
allowlist checks remain intact; all evidence, runtime binaries, pinned tools,
original data/uploads and volumes remain. The observed free-space increase is
1,802,956,800 bytes; this can include APFS/concurrent changes and is not a guaranteed
physical saving. CP-006 records the report-shape recurrence; its documentation-only
source continuation and cleanup receipts preserve prior canonical bytes separately
from runtime acceptance. No application/test source changes or runtime acceptance rerun is implied by this documentation-only continuation; final integrity checks remain mandatory.

## Live road-section metadata authoring — 24 October 2026 (bounded runtime verified)

The current checkpoint selects this P10-W03 continuation. Read OG19 plan,
checklist/validation and W01 evidence, OG04/OG05 actual prerequisite observations,
OG09 public-map observations and completed OG01 lessons. OG19 and those open
prerequisite units have no completion-only lessons file. P10-W01/P06-W04 exact
tracker dependencies and additional OG20/OG22 current selector/inspection contracts
apply under maps-first policy. Default product mounts and identity remain deferred.
Baseline and original/canonical hashes are retained in
[evidence](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/baseline.json).
Applicable prevention: CP-001/002/005/006/007/008/009/010/011/012/018/021/022/023. No new human
resource, source admission, national build or paid provisioning is needed.

### Current verified runtime and closeout

Current post-logging proof passes **80 road and 90 area browser executions**, five
pinned configurations at both hosting prefixes, plus **four existing workflow
checks**. Each road prefix passes 25 native inventories and actual database/process
restart, recovering 45 browser-created sections and 12 metadata records (ten
browser-authored, two inspection seeds), with 39 exact historical documents/events.
Exact raw values, immutable history/reasons, independent publisher actions,
strong preconditions and related-authority checks before receipt replay are covered.
The opt-in routing adapter shares the existing generic editor/transport; product
private routes remain unmounted. Routing templates are explicitly unavailable.

[Verification composition](../../../evidence/P10/road-authoring-verification/20261024T022423.340246Z/report.json) retains current reports,
commands, elapsed times and exact-current reuse; [scoped regressions](../../../evidence/P10/saved-selection-regressions/20261024T023647.440837Z/report.json)
passes database (25 migrations), permission/control, metadata, road, area,
saved-route/restart, lifecycle-owned CI, packaging and both workflow hosting paths.
Current CI passes 179 Go race methods, compile/vet/types/web build and 54 HTTP
observations. Eight lifecycle and five packaging cases pass. Safe correlated
stage/SQLSTATE/duration diagnostics pass the five-case telemetry/privacy harness
and three fixture readiness/stage tests. Failure logs, first attempts and separate
retries are retained; no original timeout or assertion was relaxed.

The AMD64 warning is an actual architecture mismatch on ARM64 Docker. Identical
controlled ARM64/AMD64 metadata/restart/SQL diagnostic checks pass, without proving
the earlier timeout's cause. At this earlier road-authoring checkpoint, default image pins were unchanged.
The subsequent local native rollout is recorded in OG03 and current progress. No unrelated job or resource was stopped.

Next: single-transaction road listing with small-pool/concurrent-list verification,
current-section mutation/revoke barriers, bounded list/history pagination, explicit
stale-editor comparison and routing-template ownership/admission. Full original
scenarios, authenticated product integration, source/India, physical devices and
operator/production acceptance remain open. No whole-unit lessons file is due.

[Canonical recording receipt](../../../evidence/P10/road-authoring-acceptance/20261024T024328.064797Z/receipt.json)
passes with 174 browser executions and 100 source/proof continuations, preserving
their exact previous manifests and artifact bytes. The full original scenario
statuses remain unchanged. The final integrity checker is linked by
`road_authoring_final_evidence` in [execution state](../../../execution/STATE.json).
It verifies default-route isolation, contracts/plan/execution and preservation;
its report status, rather than this text, controls that final result.
Earlier development entries retain their chronological pending/failure statements;
those describe the prior checkpoints, with original failures preserved.

### Mandatory coverage/reuse/runtime preflight

Reviewed existing `tests/e2e/roads/selection.spec.ts` (six isolated selector
journeys), `tests/e2e/metadata/metadata.spec.ts` (area raw/template/lifecycle,
stale edits, lost reply, invalid values, late/denied loads, inspection),
`tests/metadata/client.test.mjs`, `internal/roads/metadata.go`, road selection HTTP,
enrichment and correction native tests, and metadata lifecycle/HTTP tests.
Existing generic boundary/type/raw-value tests stay the owners of duplicate,
unsafe-number, byte/depth and template rules. Extend the existing raw client
assertion for road subject serialization and the selector save/reload journey for
road authoring/publication/history. A separate selector fault journey is justified
by a committed-response retry and selection-switch fencing boundary. Extend the
existing native selection HTTP inventory for road lifecycle, separate publisher,
record+section+road authority, exact current graph/revision, immutable history,
strong preconditions, payload identity and rollback; do not duplicate generic
value limits or existing route matching assertions.

Planned incremental gates: Go/client/web compile first; focused Chromium road
journey; complete affected selector inventory at both prefixes across five pinned
projects, existing area metadata matrix for the generalized editor/transport,
owning native/restart proof, database migration, permission/control, CI/lifecycle/
packaging gates. Reuse hash-verified native curved catalogue prerequisites and
unchanged native/browser proof within historical scope; do not present historical
shared 920 cells as fresh. Existing whole-web hash differences need explicit
continuation evidence, not silent hash substitution. Estimate 3–6 minutes per
road wrapper, 3–5 minutes per area matrix and 8–12 minutes for serial scoped native/
CI/lifecycle/packaging composition, based on recent owning runs; compile/debug
and canonical artifact audit time are additional and unmeasured. Do not launch a
broader shared browser matrix without a risk/runtime update. Preserve browser
projects, both base paths, exact input closure, independent state and first failures.

### Current-authority receipt replay review

Source review during the first full matrix found that `access.Mutate` rechecked
record/actor permission for a committed receipt but skipped the domain callback.
The road callback's related section/road guards therefore did not run on retries.
The owned matrix was stopped and retained, before acceptance. A trusted read-only
`Mutation.Guard` now runs inside the same authority transaction before either
receipt replay or a new effect. Road create/edit/publish/withdraw use this hook
for current section/road/head/catalogue validation. Existing callers retain nil
guards. The guard is excluded from serialized command bytes; durable receipt
fingerprints remain compatible. The existing native road HTTP inventory now
commits a B-owned record, revokes its related road permission, and refuses both
same-command replay and a fresh create without changing committed rows.

The existing access matrix covers permission decisions, not durable command-byte
compatibility. One separate pure contract test in the same test file is justified
by that distinct version-compatibility risk: it compares nil/non-nil guard commands
against frozen pre-change bytes. No new fixture or broad suite is introduced.
The restart capture also records every retained raw historical road document, in
addition to current snapshots, history/reasons and independent row/event counts.
[Interrupted matrix receipt](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/matrix-interruption.json)
records the review-driven stop. Shared permission/control/domain/CI regressions
remain mandatory for this access-layer change. Source behavior and full original
acceptance limits remain separate.

### Capture-only diagnostic correction

The post-guard full matrix retained its
[first root failure](../../../evidence/P10/road-selection-matrix/20261024T003839.773395Z/report.json):
all current native authority assertions reached the browser fixture, but a second
canvas element screenshot waited for stable layout until the unchanged six-second
action deadline, before Save road section/authoring. The earlier focused pass
established no permanent capture reliability. The helper now scrolls the stable
Public map region and clips a CSS-pixel viewport capture to the visible canvas
intersection, independently requiring at least 50 pixels in each dimension.
The >30 orange-pixel predicate, graph/scope/style assertions, deadlines and
failure traces remain unchanged. This is an evidence-capture correction and
requires fresh affected verification; it does not claim a renderer bug or a
measured general screenshot speedup.

### Measured test isolation adjustment

The [next full root attempt](../../../evidence/P10/road-selection-matrix/20261024T004339.581576Z/report.json)
completed every selection and authoring assertion, then exhausted the existing
60-second test budget at its final viewport capture. Extending the selector's
already broad save/style/reload journey made it fragile under the measured host
runtime. Before the next expansion, the coverage decision is revised: restore
that journey's original scope and put the distinct metadata create/publication/
correction/history/reload contract in one isolated test. It reuses the existing
open/add/preview/save helpers and owns a new section; no assertion, deadline,
negative case, browser or prefix is removed. Lost-reply/selection-fencing remains
an independently isolated fault journey. Eight tests × five projects × two bases
is 80 road executions (ten more than the initial selection); existing area/editor
regressions remain unchanged. Additional selection setup costs are unmeasured;
source assertions, screenshot failures and both full attempts remain retained.

### Current focused capture and journey verification

The isolated three-journey Chromium diagnostic passes after waiting for current
map readiness and capturing a centered visible canvas clip up to 450 CSS pixels
per side. Captures retain CSS-pixel resolution and the >30 orange-pixel predicate;
minimum visible canvas dimensions and existing deadlines remain. The
[retained-image independent oracle](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/capture-clip-oracle.json)
finds the same 3,408 orange pixels inside this clip as in the complete original
viewport. [Diagnosis](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/capture-diagnosis.json)
keeps renderer ReadPixels stalls, current trace evidence and host uncertainty
separate. No unrelated process or browser setting was changed.
[Current three-journey browser proof](../../../evidence/P10/road-selection-browser/20261024T005254.876383Z/report.json)
retains captures measured at 1,180/327/1,256 ms, full original selection/style/
reload assertions, isolated lifecycle/history/reload and lost-ack/selection-fencing
checks. Three tests pass in 1.9 minutes; this is a diagnostic, not the full matrix.

### Retained development attempts

The first [owned wrapper](../../../evidence/P10/road-runs/20261024T002449.000836Z/report.json)
correctly rejected the reused section's old revision (412); its separate browser
failure was the unchanged canvas screenshot stability action, before authoring.
The next [diagnostic](../../../evidence/P10/road-runs/20261024T002939.616372Z/report.json)
reached all lifecycle/authority assertions before exposing an incorrect anonymous
401 expectation (the shared private history contract conceals records with 404).
Its browser reached Save metadata and exposed the owned proxy's missing new
namespace: it forwarded to the default edge, which correctly returned NOT_FOUND.
The fixture proxy now routes only the opt-in road-metadata namespace to the owned
road fixture. No product mount or identity behavior changes. Both attempts retain
native outputs, exact old source, trace/screenshots/network and separate outcomes.
The complete suite cardinality guards now require eight road journeys per project.

### Pre-logging matrices and outstanding current regression gate

The [complete road matrix](../../../evidence/P10/road-selection-matrix/20261024T005622.776362Z/report.json)
passes all 80 executions (eight journeys, five pinned configurations, both hosting
prefixes). Both wrappers pass 25 native inventories and actual database/process
restart, each recovering 45 browser-created sections, 12 retained metadata records (ten browser-authored and two inspection seeds),
39 exact historical documents and 39 metadata events. The generalized editor also
passes the existing area inventories: [root](../../../evidence/P10/editor-browser-runs/20261024T010223.274049Z/report.json)
and [subpath](../../../evidence/P10/editor-browser-runs/20261024T010717.065844Z/report.json),
45 executions each. These 170 executions passed before the shared logging change below; they now
retain historical source scope. They are not current final or original full
scenario or production acceptance. Three retained desktop/Android/iOS-emulated
images received [visual review](../../../evidence/P10/road-authoring-visual-review/20261024T005958.436500Z/report.json).

The subsequent shared regression gate has not passed yet. Database migration
verification passes, including all 25 migrations. Permission unit/race tests and
vet pass, but the [first provider setup](../../../evidence/P05/permission-runs/20261024T011327.452663Z/report.json)
and [separate unchanged retry](../../../evidence/P05/permission-runs/20261024T011549.271968Z/report.json)
both exceed the existing 75-second discovery deadline while Keycloak is still
initializing its database. No native permission case ran. Keep both setup failures
separate from application assertions; do not increase the deadline or count unrun
checks. Multiple other Java builds, 98% disk usage and current host pressure were
observed later; none establishes the root cause. Current matrix evidence can be
reused only after recursive input/artifact/binary verification. Independent native,
workflow and lifecycle checks continue before selective permission retry.

Earlier sessions covered area-owned authoring and road inspection using prepared
metadata. They did not execute this new road-authoring transport or a successful
receipt replay after revoking its related road grant. The missing proxy namespace,
revised-section test fixture and overlong combined journey arose in this session's
new integration. Existing passing inventories therefore do not establish these new
contracts. The related-authority replay guard is a coverage gap found by source
review, and its new native negative case now owns that assertion. Past setup passes
also do not guarantee a future provider starts within its fixed budget.

Remaining breadth includes current-section mutation/revoke barriers, bounded
list/history pagination, explicit stale-editor comparison and routing template
ownership/admission. Source review also finds the current record list nests a
record-authority checkout inside a section-authority transaction. Small-pool and
concurrent-list capacity are unverified; the next continuation must use one
transaction and cover that risk. This bounded slice does not claim that capacity
or whole-unit acceptance. Product private routes remain unmounted.

### User-requested actionable diagnostics and new coverage

On 24 October the user required proper system logs to avoid assumptions. The
[mandatory logging preflight](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/logging-preflight.md)
reviews existing HTTP telemetry privacy/fault/cardinality and geometry/native
coverage. The existing HTTP fault/privacy test is extended with safe dependency
classification, SQLSTATE/stage/elapsed fields, correlation and hostile private
error fields. Three separate small Python tests own distinct readiness deadline,
response preservation and live retained-stage contracts, outside HTTP coverage.
No old privacy assertion, resource limit or deadline is removed.

Area validation now logs configuration/context, transaction/settings, coverage,
topology, measurement, encoding, round-trip and repair failure stages. HTTP calls
share server-generated IDs; native JSON stderr belongs to the isolated run.
Only code-owned stages, allowlisted SQLSTATE and safe error classes are logged;
raw SQL/arguments, credentials and private values are excluded. Permission/control
runners share live stage events and bounded provider-readiness diagnostics.
The root AGENTS policy and [telemetry guide](../../../docs/development/TELEMETRY.md)
carry this requirement into subsequent work.

The [current five-case telemetry harness](../../../evidence/P03/telemetry/20261024T013725.231167Z/report.json)
passes actual HTTP/process, private canary, correlation/cardinality and preservation
checks, including the new nested diagnostic assertions. Three Python tests pass
with ResourceWarning treated as an error. The first telemetry wrapper rejected
its old exact inventory after the new nested subtest passed; the inventory now
explicitly requires that subtest and preserves the original three top-level
inventories. [First attempt](../../../evidence/P03/telemetry/20261024T013316.156478Z/report.json)
and the separate corrected current pass remain retained.

The [instrumented permission attempt](../../../evidence/P05/permission-runs/20261024T013358.688082Z/report.json)
records 231 discovery attempts in 75.001 seconds, ending with a connection error
before any native permission case. The [current metadata failure](../../../evidence/P10/contract-runs/20261024T013536.934802Z/report.json)
now logs `area_validation`, `geometry_measurement`, `statement_timeout`, SQLSTATE
57014 and an active request context. PostgreSQL's unchanged 750 ms statement
budget expired. This establishes the failure point; it does not establish why
execution was slow. Generic responses, transaction rollback and original limits
remain intact. Keep all failures and unknown causal factors visible.

These shared Go changes invalidate exact-current use of the earlier road/area
matrices. Refresh owning native, affected browser and required shared gates after
prerequisites are usable. Current telemetry alone is not road-authoring or full
unit acceptance. No whole-unit lessons file or new human resource is due.

### Current independent closeout and retained failures

The current [CI](../../../evidence/P03/ci-runs/20261024T014834.160347Z/report.json)
passes 179 top-level Go race methods, integration compilation, vet, generated
contract types/web build and 54 HTTP observations. All nine foundation runner
tests, [eight lifecycle cases](../../../evidence/P03/lifecycle-commands/20261024T014508.697402Z/report.json),
[five packaging cases](../../../evidence/P03/repository-hygiene/20261024T015151.473631Z/report.json)
and [15 saved-route native inventories/restart](../../../evidence/P10/saved-route-runs/20261024T014033.201581Z/report.json)
pass. All commands use existing bounds; scoped runners use `GOMAXPROCS=2`.
These passing gates do not replace the separate failed native prerequisites.

[The current three helper tests](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/fixture-diagnostics-check/report.json)
also verify a failed log-file sink: the safe sink name is emitted to stderr,
logging does not prevent owned command/cleanup execution, and the runner records
sink failures as evidence failures. Earlier helper bytes used by the instrumented
provider failure remain in `logging-v1/` snapshots. No native provider pass is
claimed for the subsequently hardened helper.

The [area native run](../../../evidence/P08/revision-runs/20261024T013834.917607Z/report.json)
fails inclusive vertex validation at the unchanged topology statement deadline.
The [root workflow wrapper](../../../evidence/P12/workflow-runs/20261024T014231.329971Z/report.json)
fails an existing five-second HTTP unit request before browser execution. The
[subpath wrapper](../../../evidence/P12/workflow-runs/20261024T014315.835519Z/report.json)
fails native geometry measurement at SQLSTATE 57014 before browser execution.
Neither contributes a fresh browser pass. The first metadata failure predates
logging changes; added diagnostics report failures after the query has already
returned. Slow-execution causes remain unconfirmed, and no timeouts are raised.

The continuation stays in progress. Canonical proof bytes, original scenario
statuses, uploads, active release/resources and the two original source documents
are preserved. Current code has pending source changes against historical proofs;
strict canonical continuation/final checks have not run. The pending checkpoint
requires actual current permission/control/metadata/area/workflow gates, then
fresh affected road/area matrices and proof closeout. Do not proceed to the next
breadth slice or claim full original, India, product identity/device or production
acceptance. Current plan/coverage, syntax and formatting checks pass separately.

### Current permission recovery and architecture comparison

The [current permission retry](../../../evidence/P05/permission-runs/20261024T015454.829275Z/report.json)
passes all ten native cases. Provider discovery required 194 attempts / 60.336
seconds inside the unchanged 75-second limit. The following separate control
fixture again [timed out at startup](../../../evidence/P05/controls-runs/20261024T015631.712392Z/report.json),
with 235 attempts / 75.003 seconds; its configuration augmentation consumed
52.223 seconds before server/database/realm startup. No control case ran.
The user confirmed another agent is doing independent work; leave it untouched
and diagnose from actual stage logs, without attributing failures to local load.

The user-reported Docker warning is verified: ARM64 Docker runs the pinned
AMD64 PostGIS through emulation, while Keycloak is native ARM64. P02 already
recorded the compatibility limitation. The [supporting architecture comparison](../../../evidence/P02/postgis-arm64-comparison/20261024T021016.339451Z/report.json)
built an isolated official-package ARM64 candidate and ran identical current
metadata binaries, original resource/time bounds and frozen SQL fixtures against
both databases. Both pass 15 native inventories, restart and SQL oracles. This
attempt does not reproduce the earlier timeout or establish emulation as its
sole cause. No default pin, active data/release or other job was changed.
[OG03](../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md)
owns the supporting diagnostic; it is not production or native candidate admission.

After limits reset, the [current composition](../../../evidence/P10/road-authoring-development/20261024T001942.700413Z/current-composition/report.json)
refreshes 80 road / 90 area browser executions and owning native/restart checks,
then required scoped regressions. Passing exact-current permission, telemetry,
CI/lifecycle/packaging/saved-route/database inputs/artifacts are reused; old
pre-logging matrices retain historical scope. Default image pins and every
application/native/test deadline remain unchanged. Acceptance stays pending
until this composition and strict canonical/final checks pass.

## P10-W03 maps editor/lifecycle slice — 21 October 2026

**State:** verified in maps engineering scope. Full P10-W03/OG19 and every
original scenario remain open. The historical W01 sections below describe their
earlier checkpoint; this section is current. W01/P06-W04 owner plans, checklists,
validation and actual prerequisite observations were read, alongside OG01's
observed boundary lessons and the automation/macOS launch rules. The open
prerequisite units have no whole-unit lessons. Identity/private/session work stays
deferred and source/corpus/language follow-up stays parked.

Migration 0017 adds immutable lifecycle/reason data and a coherent authority-head
guard without changing migrations 0001–0016 or existing private drafts. The
spatial-owned repository supports complete explicit replacement, immutable
history, UTC `[from,to)` effective selection and separate publication/withdrawal.
Corrections require fresh publisher approval. The HTTP adapter enforces current
Go authority, strong ETags, exact-key retries, bounded pages and plain/gzip wire
and expanded limits. Public projection approves the whole record, sources,
subject reference and pinned template; it omits actor/reason/history and never
exposes private area geometry or other records. Product routes remain unmounted.

The saved-area studio now composes arbitrary raw JSON and optional typed forms/
schema building. Raw token editing preserves decimals, Unicode and absent/null/
empty/false/zero semantics. Units/labels remain pinned to historical template
revisions. Effective dates, sources/unverified values, immutable history and
publication are visible. Stale comparisons and exact retry bodies survive lost,
cancelled, late and denied responses; a denied read clears protected views while
retaining the draft's original PUT target. URLs/scripts/prototype-looking values
remain inert. See [the contract/API/runner guide](../../../docs/development/METADATA-EDITOR.md).

### Actual verification

- `python3 scripts/implementation/probe_metadata_editor.py`: [current native proof](../../../evidence/P10/editor-native-runs/20261021T110147.341550Z/report.json). Fourteen inventories plus a separate process after actual PostGIS stop/start pass. Eight ordinary metadata methods include ten actual Go/schema observations.
- `python3 scripts/implementation/probe_metadata_browser.py`, repeated with `--base /maps-service/`: [root 35](../../../evidence/P10/editor-browser-runs/20261021T110213.581556Z/report.json) and [subpath 35](../../../evidence/P10/editor-browser-runs/20261021T110636.195646Z/report.json) pass across pinned Chromium, Firefox, WebKit and Android/iOS emulation. These include two Node raw-client checks and area/native fixture regressions.
- `python3 scripts/implementation/verify_metadata_editor.py`: [first full regression](../../../evidence/P10/editor-verification/20261021T110147.242027Z/report.json) retained its search-subpath audit failure after earlier groups passed. After the audit-only correction, `--resume evidence/P10/editor-verification/20261021T110147.242027Z/report.json` produced the [passing current verification](../../../evidence/P10/editor-verification/20261021T121119.649885Z/report.json). Every reused report's nested inputs and artifacts were checked; only the failed search/directions group and pending native/CI groups reran.
- All 720 current browser cells pass: 70 metadata, 120 saved, 100 editor, 120 map, 80 postal, 70 foundation, 80 search and 80 directions. No unexpected, flaky or skipped browser cell is counted as a pass.
- [Current CI](../../../evidence/P03/ci-runs/20261021T122722.062678Z/report.json) passes 131 active cmd/internal top-level Go race methods and four retained-baseline methods. The schema observation method is explicitly skipped in CI and passes in the native metadata harness. Six database cases/seventeen migrations, nine road inventories/restart, twelve saved-revision cases/restart, permission/control, eight lifecycle and five packaging inventories pass.
- [Viewport visual review](../../../evidence/P10/editor-visual-review/20261021T110733.720653Z/report.json) inspects three retained screenshots: Chromium optional schema, WebKit history/withdrawn record, and Android-emulated stacked form controls. These are functional-run scrolled viewports, not complete-page, physical-device or assistive-technology acceptance.
- `python3 scripts/implementation/record_metadata_editor.py --verification evidence/P10/editor-verification/20261021T121119.649885Z/report.json --baseline evidence/P10/editor-baseline/20261021T104421.262964Z --visual evidence/P10/editor-visual-review/20261021T110733.720653Z/report.json`: [passing receipt](../../../evidence/P10/editor-acceptance/20261021T123718.122786Z/receipt.json). [Canonical W03 proof](../../../evidence/P10/P10-W03/manifest.json) preserves exact sources/builds/artifacts and 87 predecessor versions, reviewed diffs and original bytes.

The closure command is `python3 scripts/implementation/finalize_metadata_editor.py --baseline evidence/P10/editor-baseline/20261021T104421.262964Z`. Its current report is linked by `metadata_editor_final_evidence` in [execution state](../../../execution/STATE.json). It checks actual default-service isolation, plan/contracts/execution and source/resource preservation without rerunning passing runtime matrices.

### Retained failures and narrower evidence

The initial native pool-accounting assertion checked before pgx completed release;
a bounded one-second wait corrected the assertion and the native matrix/restart
reran. A test import conflicted with an existing helper; the alias correction
compiled and passed. Its original tool diagnostic is honestly marked as a
transcription, not a standalone raw log. Node strip-only loading rejected a
parameter property; explicit fields passed. Exact UI labels required explicit
textarea/select labelling. The second diagnostic browser run also became
input-invalid during a subsequent correction. Focused Chromium seven-cell
success preceded, and is separate from, both complete 35-cell matrices.

The first full search subpath regression saw a delivered HTTP 200 but its
requestfinished audit did not capture the body. The search fixture now starts
capture at response headers using the existing directions audit pattern. Cookie,
body and selected-identity assertions remain intact; capture failures are logged.
Both search and directions root/subpath matrices subsequently passed. Product
search/routing code did not change.

The first recorder attempt encountered a valid JSON number while traversing
failed diagnostic stdout and called `.get` on it. [Retained failed attempt](../../../evidence/P10/editor-acceptance/20261021T123400.472578Z/failure.json)
contains the exact script and transcribed tool diagnostic. Read-only preservation
checks initially used incorrect path assumptions, then resolved the actual STATE
evidence paths and confirmed all 87 proofs, tracker and checkpoint unchanged.
The recorder now accepts only object results for nested evidence traversal and
retains failed recorder attempts. No runtime test was repeated for this
recording-only fix. Original failures, logs, traces, screenshots and source
snapshots remain separate from selective retries in the canonical artifact list.

### Remaining scope and next work

The fixed publisher and injected 401 are fixture transport/domain evidence,
not authenticated session expiry or recovery. Product identity/private overlays,
all original subject/representation/export variants, road/saved-route metadata
adapters and enrichment/rebinding, actual-source/India, physical-device/assistive-
technology and production acceptance remain open. Historical effective-time
selection is not an as-known-at query. No new human resource is required; existing
deferred responsibilities carry forward. Original documents/scenarios, active
release/resources and uploads remain preserved. No whole-unit lessons file is
due. Next safe maps work is P10-W04 / OG21 saved-route identity, immutable selected
paths and path-specific annotations under P10-W01/P09-W05 engineering prerequisites.
This continuation starts no next package.

## P10-W01 maps/domain slice — 21 October 2026

**State:** verified in the unmounted engineering scope. Full P10-W01/OG19 and
original scenarios remain open; W03 is not started. The maps-first P03-W04
override is used. Current OG04/OG05 prerequisite observations and completed OG01
boundary lessons were read; the two open prerequisite units have no whole-unit
lessons file. No source or identity scope was expanded.

`internal/metadata` implements shared, strict three-kind subject/record contracts
and optional immutable typed templates. No contractor/project/source is required.
The spatial adapter stores private area records under the existing current actor,
resource and grant controls, verifies validated area revisions, pins exact template
definitions and appends template revisions/retirement. Retired templates reject
new references; existing records retain their original units/labels/types. Bytea,
JSONB and SHA-256 preserve and check exact decimal/Unicode/presence values. Numeric
safety precedes lossy conversion. URLs/scripts/prototype/formula-looking values
remain inert and are never fetched or compiled into routing controls.

Migration 0015 adds only new spatial-owned metadata objects/revisions with coherent
private heads, immutable revision privileges and domain isolation. Migrations
0001–0014 and all existing area/browser code are unchanged. Area embedded fields
stay area-owned. Road/saved-route subject types are shared contracts; runtime
binding/persistence adapters belong to W02/W04. Metadata HTTP remains unmounted.
See [the reusable contract/API guide](../../../docs/development/METADATA.md).

## Verification and retained evidence

- `make metadata-test`: [current native run](../../../evidence/P10/contract-runs/20261021T100836.999750Z/report.json). Seven ordinary methods, ten Go/schema observations, nine native inventories and actual database/process restart pass. The earlier passing pre-schema version is retained separately.
- `python3 scripts/implementation/regress_metadata.py`: first regression retained at [failed run](../../../evidence/P10/contract-regressions/20261021T100901.883970Z/report.json). Database passed; CI found copied baseline .go tests inside the evidence tree being recursively compiled as an application package.
- The exact baseline bytes were renamed with .snapshot suffixes, with a relocation receipt in the baseline. The first CI logs remain intact. The selective resume reuses only the passing database run after checking every input/artifact hash; CI and the remaining regressions rerun.
- The first evidence recorder attempt then failed on relative/absolute path handling after preparing proof updates. Its exact source, uncommitted proof and previous manifest backups remain retained under `evidence/P10/contract-acceptance/20261021T101548.708103Z/`. Owner-checked restoration recovered all 85 predecessor proofs before the corrected recorder resolved paths up front and succeeded. Application/native inputs did not change and tests were not rerun for this recording-only correction.
- Current CI passes 123 active cmd/internal top-level Go race methods and four methods in a pre-existing retained baseline package. The output-only schema observation method is explicitly skipped in CI and passes in metadata-test. Database (six cases/fifteen migrations), permission (ten), control (ten), canonical area (six draft/nine geometry/twelve revision plus restart), lifecycle (eight) and packaging (five) pass.
- [Browser-source preservation](../../../evidence/P10/browser-preservation/20261021T101150.800216Z/report.json) verifies 67 unchanged retained inputs. No new UI or rendered journey was introduced or run.
- [Canonical proof](../../../evidence/P10/P10-W01/manifest.json) retains all commands, input/artifact/binary/image hashes, first failures, source snapshots and versioned predecessor proof continuations. Only two database test catalogues advance counts/injected versions; Makefile appends metadata-test. Original source documents, scenarios, active releases/resources and user drafts/uploads remain preserved.

The native inventories cover untemplated values/private ownership/atomic effects;
typed snapshots and pinned evolution; concurrent identical retries/body conflicts/
actor and operation scopes; missing/stale/concurrent template edits and retirement;
current actor/subject/grant denials; immutable SQL/domain/head guards; rejection/
rollback/cancelled SQL and recovery; failed outbox delivery; and restart seeds/pool
release. Pure tests include all adopted L−1/L/L+1 byte/field/depth/string/key/array
boundaries, duplicate decoded keys, malformed Unicode, exact numeric tokens,
noncoercing template types and invalid UTC intervals. The fixture keeps independent
limits valid when measuring each boundary, following OG01's observed lesson.

## Remaining scope and next work

Fixed in-process principals are domain fixtures. Product sessions/private overlays,
road and saved-route binding adapters, metadata rendered forms, record edits/
publication/effective-time selection, original complete scenarios, actual source/
India, physical devices and production acceptance remain open. HTTP compression
handling belongs to a future exposed adapter, not the uncompressed domain reader.
Existing metadata can be unsourced; fixtures establish no real populated coverage.

No new human upload/action is required. Existing deferred responsibilities carry
forward; source/corpus/language follow-up stays parked and identity remains last.
No whole-unit mistakes_and_improvements.md is due while W03/full OG19 is open.
Next safe maps work is P10-W02 / OG20 road-section identity and exact graph-release
bindings after its owner and actual prerequisite evidence are read. This
continuation starts no next package.

The [cleanup documentation closeout](../../../evidence/P10/road-list-cleanup-closeout/20261024T060534.124717Z/receipt.json)
passes four documentation-only proof continuations, preserving exact old index and
manifest bytes. Current runtime inputs and accepted browser evidence are unchanged.


## Complete history-page restart recovery — 25 October 2026 (in progress)

Source review resolves the latest checkpoint's “saved-path history-page” wording:
saved paths already read exact revisions across restart; the outstanding bounded
page belongs to routing-owned road metadata. Read OG19 plan/checklist/validation,
actual P10-W01/P06-W04 engineering prerequisites and OG01 completed lessons. Open
prerequisites have no whole-unit lessons. Relevant prevention rules: CP-001/002/006/
007/008/009/014/018/022/023/024, with current editor, authority, recorder and retained
pre-restart/restart evidence inspected.

[Immutable baseline and mandatory coverage/runtime preflight](../../../evidence/P10/road-selection-baseline/20261025T053622.145763Z/preflight.json)
maps every assertion to the existing capture/restart helper and unchanged real-UI
pagination journey. Extend those helpers; add no second journey or fixture. Capture
every page with independent head/SQL cardinality checks; after actual database and
process restart compare exact HTTP pages, oldest raw values, terminal cursor and
private headers. A separate isolated reader checks record/section/road revocation
on a retained cursor and the oldest snapshot. Existing first-page/count checks
remain. Application/runtime, UI, input hashing and deadlines are unchanged.

Selected scope: one existing 21-record/21-revision journey in Chromium and Firefox
at root/subpath (four executions), owning native/restart per prefix, lifecycle-owned
current CI and packaging. Expected 5–8 minutes plus measured integrity recording;
reuse unchanged prerequisites only at exact hashes. No new post-restart rendered
journey, full matrix, original/product/authenticated/source/India/device/operator/
production or whole-unit acceptance is implied.

### First launch and source-review correction

The first [sandbox attempt](../../../evidence/P10/road-runs/20261025T053951.792417Z/report.json)
passes owning ordinary/native pre-browser checks but stops when Chromium closes
during launch. Its browser report records zero completed, one skipped and one
unexpected journey; no rendered writes are created, and the capture fixture
correctly refuses an empty result. The cause below browser launch remains
unconfirmed. Host execution is separately authorized for the same isolated
fixtures; no browser flag, assertion or deadline is weakened.

Before the host retry, source review removed an unexecuted new `Vary` assertion:
the owning metadata handler guarantees `private, no-store` and `nosniff`, while
`Vary: Cookie, Authorization` belongs to the separate saved-route handler.
The new test now checks the actual editor contract. This was a test-development
near miss, not an observed runtime regression or failed header assertion. The
first attempt's exact source snapshot and diff remain retained.

The [root host retry](../../../evidence/P10/road-runs/20261025T054147.429121Z/report.json)
passes two selected Chromium/Firefox journeys, 28 owning native groups, actual
restart and independent no-duplicate counts. Both UI-created 21-revision records
retain two pages; all 44 records/86 revisions/46 pages recover exactly. The
restart helper independently exercises current record/section/road read-grant
revocation on each retained second-page cursor and oldest document. This is
post-restart native HTTP verification, not a new post-restart rendered journey.

### Current bounded runtime and reusable commands

The [subpath proof](../../../evidence/P10/road-runs/20261025T054315.277167Z/report.json)
also passes. Four unchanged UI pagination journeys run across Chromium/Firefox
and both prefixes, with zero skips/flaky/unexpected results. Owning 28 native
groups pass per prefix; each independent restarted fixture recovers 44 records,
86 exact historical documents and 46 pages, including two 21-revision records.
The root and subpath compositions take 70.659 and 73.759 seconds; browser-only
inventories take 38.008 and 39.229 seconds. Original first-page and independent
revision/event-count checks remain alongside complete page/oldest-document HTTP
checks and isolated reader grant revocation/re-admission. Shared CI/lifecycle/
packaging and canonical/final status are linked from execution
`road_history_recovery` / `road_history_recovery_final_evidence`.

Reusable selected runtime commands (owned disposable fixtures, no automatic retries):

```sh
python3 scripts/implementation/probe_roads.py --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results --browser --project chromium-desktop --project firefox-desktop --grep 'road metadata pagination'
python3 scripts/implementation/probe_roads.py --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results --browser --project chromium-desktop --project firefox-desktop --grep 'road metadata pagination' --base /maps-service/
python3 scripts/releasepool/regress.py --job lifecycle --job packaging
```

`scripts/roadhistory/record.py` validates selected reports, their complete source/
artifact/binary closures, immutable baseline, retained first attempt and every
supported historical proof before any canonical write. Its default is no-write;
`--apply` publishes only reviewed test/documentation continuations while retaining
original sources, commands and scenario statuses. `scripts/roadhistory/finalize.py`
checks plan/contracts/execution, every canonical closure and preservation.

No runtime/UI code changed. The broader native catalogue/correction and product
integration work remains open, as do post-restart rendered UI, full original/
authenticated/source/India/device/operator/production and whole-unit acceptance.
This bounded continuation does not create completion-only lessons.

### Shared gates and recording control

[Current shared regression](../../../evidence/P13/pool-regressions/20261025T054507.811953Z/report.json)
passes lifecycle-owned CI, all eight lifecycle cases and all five packaging cases
without another browser run. This test-only change requires the current shared
compile/race/vet/build gates; unchanged application prerequisites are not rerun.
The recorder's intentional
[wrong-path control](../../../evidence/P10/road-history-recording/20261025T054759.006617Z/report.json)
refuses the swapped root/subpath reports in 0.341 seconds before canonical writes.
[Independent preservation check](../../../evidence/P10/road-selection-baseline/20261025T053622.145763Z/recorder-refusal.json)
confirms all 150 canonical hashes remain unchanged. Exact report hashes alone
never substitute for requested browser/path/journey selection.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 35 to 30. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Authenticated publisher/product integration and complete original subject/template/publication variants, the unexecuted device/stale-editor matrix and rendered UI after database/process restart remain open. Native complete-history restart, routing templates and bounded catalogue/correction are verified.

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

## 27 October 2026 — current metadata acceptance boundary review

Target P10-T002/T004/T005/T049/T054. Existing parser/unit and native lifecycle bodies were reviewed; extend the same native HTTP case for exact duplicate/numeric/interval/null codes, fields/depth bounds and independent atomic table/head non-effects. Retain all fifteen native inventories and actual restart, using one owned bounded fixture. Expected 1–3 minutes; full browser/Java/subject UI rows remain open. CP-001/002/006/009/018/023/033 apply. Baseline, commands, first failures and review decisions: `evidence/acceptance/session/20261027T053759.450866Z/metadata-preflight.json`. No entire unit closeout or lessons file is due.

## 27 October 2026 — exact metadata transfer and inert-value procedure extension

Read current owner plan/checklist/validation, exact prerequisite records and OG01 lessons; CP-001/002/006/009/014/018/023/033 apply. Extend existing native wire/store exact-value and transfer tests with one shared typed-value document, explicit replacement/removal history, publication versus separate private record, export/import bytes and a local backend URL canary. Extend existing arbitrary rendered journey with full missing/null/empty/precision/Unicode/URL scheme values and public inspection. Keep existing parser numeric faults and publisher lifecycle assertions; no new duplicate suite. Selected current native run then ten browser executions (two existing journeys in five profiles) should take 3–6 minutes, serial mutable fixtures and unchanged limits. `evidence/acceptance/session/20261027T053759.450866Z/metadata-transfer-preflight.json` records scope; no generic three-subject, Java, field ACL, source or production acceptance.

The first extended native run `evidence/P10/editor-native-runs/20261027T073057.984261Z/report.json` failed in fixture setup: the old grant helper hardcodes revision1 after the new record had advanced to2. Use the actual returned current revision for the publisher grant, retaining the first refusal and all atomic/permission assertions. Add the existing public/private conflicting-record inspector journey to the browser selection because the two initial journeys do not inspect a separate private record in the public UI. Fifteen executions in five profiles are selected, expected combined 4–7 minutes; no duplicate test is added.

## 27 October 2026 — metadata concurrency and precondition acceptance

Re-read CP-001/002/006/018/022/023/033 and current owner/prerequisite records. Existing domain idempotency/template barriers and sequential stale-form browser checks are reused. Extend the current HTTP/store subtest for simultaneous identical creates and differing If-Match edits, independently joined audit/outbox/receipt counts, conflict bytes and missing/null/stale tag non-effects. Native template concurrency/historic retirement checks remain unchanged. Run current native once plus ten selected optional-template/two-editor five-profile cases, expected 2–4 minutes at existing limits. Exact preflight: `evidence/acceptance/session/20261027T053759.450866Z/metadata-concurrency-preflight.json`. Do not repeat the already-passing value/public/URL suite or claim Java/session/full-unit acceptance.

Concurrency first attempts remain retained: `20261027T074403.269814Z` failed compilation (test variable redeclaration); `20261027T074443.411841Z` compared input key order with canonical stored bytes; `20261027T074514.539472Z` expected400 for the existing ParseETag null-header contract, which returns412. Fix only test setup/oracles: compare original stored bytes before/after a rejected body, retain the independent literal value check, and assert invalid tags cannot mutate under documented412. No product/parser/precondition or resource contracts change.


## 27 October 2026 — unrelated metadata and lifecycle completion

Read owner plan/checklist/validation, current metadata native/browser suites, exact maps-first prerequisites and OG01 lessons. CP-001/002/006/010/018/023/028/033 apply. Preflight `evidence/acceptance/session/20261027T053759.450866Z/metadata-lifecycle-preflight.json` extends existing arbitrary/publisher journeys with four unrelated no-template records, exact API/UI reload and empty unverified provenance; existing native lifecycle adds independent recorded-versus-effective timestamps. Preserve prior exact data/privacy/history/assertions. Native then10 selected five-profile browser cells, expected2-3minutes, serial unchanged limits. Java/product identity and full original package/production acceptance remain open.

First lifecycle browser attempt `evidence/P10/editor-browser-runs/20261027T083235.742504Z/report.json` refused before browser execution: its shared map helper hardcoded the stale20October archive build wrapper. Preserve the failed setup. Add confined explicit --archive-report plumbing to the existing metadata/map helper, reuse the fully hash-verified current27October archive, and capture the complete Go build closure/inert source snapshots. No archive/source validation is removed, no reimport/build required and no browser timeout changes.

The first executing browser retry `evidence/P08/editor-browser-runs/20261027T083539.970760Z/report.json` caught a new test expectation error: the existing editor explicitly serializes an unused optional template as null, permitted by the contract, rather than omitting the field. Assert that exact null instead; all category attributes/API/UI equality and no-template semantics remain. First failure and9 unrun cases retained; no runtime behavior changes. CP-002 recurrence.

Final lifecycle native `evidence/P10/editor-native-runs/20261027T084112.278126Z/report.json` passes the source-bearing immutable record, controlled before/at/after both effective boundaries and independently later recorded clock. The exact-current browser child `evidence/P08/editor-browser-runs/20261027T083804.555286Z/report.json` passes10cells, fiveprofiles; later changes affect native test assertions only, with runtime/browser equality and native rerun recorded in the session reuse receipt. Four declared rows completed; original Java/product/private/full-unit gates remain open.

### 27 October2026 — distinct-editor template transport preconditions

Read owning plan/checklist/T048 procedure, current shared mutation transport and
actual OG01 lessons; CP-001/002/006/013/018/020/023 apply. Existing native template
race used two commands from A. Extend that same setup with B's explicit current
read/edit grant and actual handler updates from separate A/B identities sharing
one ETag. Missing/null/stale HTTP preconditions retain all durable counts; one
current update wins and the other returns412. Native verification is pending;
Java/session composition, retirement overlap orders and full original/unit
acceptance remain separately open. No duplicate template or identity service.


## 27 October next100 immutable template interpretation

CP-002/005/006/018/022/024: existing native TypedTemplateSnapshotAndPinnedEvolution extended with explicitvisiblelabelrename, alongsideunit/enumchange. Native132635passes15groupsandactualDB/processrestart: oldrecordandtemplate1byteexact, revision2oldenum422noeffects; explicitoldpin/retirementunchanged. P10T003recordsboundednativeprocedure only. ReusedfullGo/nativehelpersandcappedGOMAXPROCS2/-p2. NoJava/product/source/wholeunit/production admission. Exactreview/preflight evidence/acceptance/session/20261027T093122.960964Z.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
Metadata161848 passes native/restart. An acknowledged record survives failed delivery and subscriber effect followed by lost acknowledgement; EventID deduplication keeps one subscriber effect through actual Dispatch retry and explicit duplicate, with attempts2, delivered state, backlog0 and unchanged domain revision/audit/outbox rows. Private values remain inaccessible anonymously. This is an owned subscriber fixture, not a deployed worker claim.


## Actual outbox crash and reverse-delivery fixture — 1 November 2026

The current nine-original batch extends the existing real metadata native/lifecycle suite with `OutboxWorkerCrashReverseDeliveryAndCurrentWithdrawal`. The earlier failed-sink check remains unchanged; it did not prove an actual worker kill or reversed create/update/withdraw delivery. The added owned child runs real `access.Dispatch`; the parent kills it after a separately committed fixture subscriber effect and before source acknowledgement. Native create/edit/publish/withdraw, reverse duplicate deliveries, visible failed attempt and pending backlog, current-state tombstone convergence and fresh-process/database recovery pass in `evidence/P10/contract-runs/20261101T080505.221825Z/report.json`. The subscriber is explicitly isolated fixture projection infrastructure, not a mounted production/private-search consumer. No migration, Java or application service changed. CP-001/002/006/018/023 apply; existing store/receipt/lifecycle assertions and setup are reused, ~0.06s added native time. Full owner/product/source/Java and production acceptance remain open; no whole-unit lessons are due.

The final additional independent equality check records exact authority head/epoch/visibility/publication, domain revision count, audit count and receipt count before and after every reverse/duplicate delivery. Final native/restart continuation is `evidence/P10/contract-runs/20261101T081825.625264Z/report.json`; it passes without a duplicate source mutation. The original passing run remains retained. Only the shared integration-compile gate is refreshed after this integration-only helper change; ordinary test/build applicability is proved by the pinned Go package inventory excluding the helper.


## Private projection preintegration implementation — 3 November 2026

Hidden metadata drafts retain exact bytes only for same-account, schema-checked resource recovery; account changes/sign-out discard the prior mutation target and private fields.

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


## Direct metadata failure and owner recovery preflight — 3 November 2026

Read OG19 plan/checklist/validation, OG24/OG29 original criteria, current metadata
store/receipt interfaces, prior saved-area fixture/session repair and completed
OG01 lessons. CP-001/002/006/007/018/022/023/033/037/042/044 apply. Existing component
checks hide on session polling but do not enforce immediate direct-denial cleanup;
the first7second test was masked by the5second poll, so a500ms direct check
reproduced the actual visible-field gap before the fix. Preserve both receipts.

Direct read or malformed current-projection failures and denied mutations now
use the existing synchronous scope cleanup; private draft/command bytes stay
hidden only for their current owner. Hidden scopes compare retained owner with
new verified subjects after offline gaps; account changes discard state. Fresh
session plus current resource checks precede reopening. Mutation commands are
cleared only after committed snapshot identity/revision checks pass. This is a
Maps browser repair, not identity/gateway implementation or policy adoption.

Two distinct new component cases extend the existing fixture; four focused
Chromium metadata cases pass. The initial fixed direct-case fixture changed
mock access before refusal settled; it now waits for the safe reopen diagnostic
before permitting/rechecking. Final six affected contracts run3browsers/root+
subpath (36cells), serially with one selected native metadata browser case.
The existing native case now asserts hidden denied reads and writes, current
resource reopening and exact PUT body/key retry with persisted PostGIS state.
Current tiny archive is reused at exact hashes; no native map/image rebuild,
source download, long workload or P13 timing attempt. Expected component about
1minute/base and native2-4minutes. Shared short checks run once after grouped
changes; no duplicate native suite or optional research scope is introduced.

Evidence:`evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/`. Original P12-T002/XC-T022 and whole-unit acceptance remain
unfinished for actual Java-derived product and all original representations.
No completion-only lessons file or new human input is due.


## Direct metadata hiding and owner recovery verified — 3 November 2026

Coverage/runtime and current prerequisite review are `evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/coverage-runtime-preflight.json`.
CP-001/002/006/007/010/018/022/023/033/037/042/044 apply. Direct read/schema/identity
failure and denied mutation reuse existing scope cleanup. Hidden draft/pending
commands are same-account bound even after offline session loss; fresh session/
resource checks precede reopening. Requested/committed resource identities are
checked before response projection and pending-command removal.

36 selected component cells pass over3 pinned browsers/root/subpath;2 new
metadata contracts and4 distinct prior regressions.70 client model methods pass;
final build/compiler and shared contracts/doctor pass, with test-only native
sequence changes separately compiled. The native PostGIS/metadata selected
browser journey passes with16 area race methods/8 schema-save cases and1 browser
cell. Fixed principals/mocked transport remain explicit and distinct from Java.
Native recovery now reopens parent saved-area access after every shared clear
before child metadata checks. Earlier missing-button traces did not establish a
session cancellation cause; all initial observations and correction are retained.
The final exact draft/PUT body/key and persisted revision2 are asserted, with a
reviewed actual studio result image. No automatic mutation retry was added.

Proof:`evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md`. Final inputs/artifacts have zero drift; successful
owned servers/database/client/map fixtures/runtimes/exports are cleaned, while
failed/intermediate evidence is retained. Originaldelta0;407/507scoped,68/168delivery,
36Mapsremain. P12-T002/XC-T022 actual Java/product and full original variants,
whole-unit and production acceptance remain pending. No completion-only lessons
file, new user input, source/release activation or P13 timing retry is due.


## 4 November 2026 — typed metadata denials before body consumption (in progress)

Read current OG19 plan/checklist/validation, retained subject/template/current-authority prerequisite records and OG01 lessons. Shared pitfalls CP-001/002/006/018/023/044 apply. The previous direct-read checks clear any failure; mutation classification can still lose a known denial when response byte/stream validation fails first. Extend existing transport and rendered editor suites, with distinct area/road namespace refusal diagnosis; current road native success/restart is retained separately. Preflight: `evidence/acceptance/five-hour-maps/20261103T192905Z/metadata-denial-preflight.json`. Actual Java/full-original gates stay open.


### 4 November 2026 — discard permanently denied retained work (in progress)

Read current owner plan/checklist/validation and current same-account command/quarantine evidence; retain actual prerequisite and OG01 lesson boundaries. Shared CP-001/002/006/010/018/022/023/044 apply. Exact original P12-T002/XC-T022 acceptance is unchanged. Coverage/preflight: `evidence/acceptance/five-hour-maps/20261103T192905Z/explicit-discard-preflight.json`. Add explicit local-only discard while keeping private fields hidden; fresh checked reopening must not reissue the discarded operation or claim its server outcome rolled back.

### Explicit abandonment of hidden uncertain metadata commands verified on 4 November 2026

The native browser verified discard and fresh checked opening with a new record. A local discard makes no assertion about the server outcome of the prior command. Oversized direct refusals clear all visible private projections before response parsing. [Run report](../../../evidence/P10/editor-browser-runs/20261103T204322.053432Z/report.json).
