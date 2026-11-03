# OG22 — Metadata enrichment implementation

## Continuous curved binding review preflight — 25 October 2026

State: bounded repository native/restart, scoped regressions, canonical recording and final integrity verified.
The concurrent small-agent batch in chat `01a16ebb-1f94-7243-8773-36037096d3e9`
completed before any repository runtime, canonical or shared tracker mutation.
All eight destination hashes matched the prepared baseline. Its test files and
OG19/OG20 records remain untouched. The initial planning baseline is
`evidence/P10/road-selection-baseline/20261025T000704.394991Z`; the post-concurrency
recording baseline is `evidence/P10/road-selection-baseline/20261025T001509.940208Z`.

Read owner plan/checklist/validation, exact P10-W05 and transitive W02/W03/W04
maps prerequisites and observed records, OG01 completed boundary/oracle lessons,
common pitfalls, automation and telemetry guidance. Applicable CP-001/002/005/
006/007/009/018/023/025; no open predecessor has completion-only lessons. Full original
acceptance and deferred identity/source/language/corpus gates remain unchanged.

Coverage/reuse: `corrections_test.go` already covers straight identity, scope,
direction, road, carriageway/grade, anchor and noisy refusal. `curve_test.go`
covers arc fractions, clones and closed topology; neither checks reviewed curve
interiors. A distinct pure trace-compatibility test isolates that geometric
contract from reason validation. Independently authored bends, chords, split
trace/gaps, crossings, partial/reverse/closed/point and two-metre cases retain all
existing assertions/helpers. Extend the existing native bridge's fixture and
restart with one isolated correction group using its exact native geometry and
explicit synthetic graph aliases; no second database fixture or engine build.
The original straight split/merge/authority/retirement/transfer tests stay intact.

The retained scratch reproduction accepts a same-endpoint bend shortcut with
old code. Scratch road race tests pass after the fix (1.832 seconds reported Go
package time); the first integration compile used the wrong getter name and an
unused import. The corrected extension reuses `roadEditor.GetRevision` and
compiles; both outputs remain separate. Scratch proof does not claim repository
or native acceptance. Exact sources, patch and commands are retained under
`evidence/P10/curved-correction-development/20261025T000743.911582Z`.

Implementation clips every selected native polyline at its arc-length fractions,
then requires continuous segment coverage in both directions with matching grade,
carriageway and traversal direction. The angular Euclidean corridor is a
conservative upper bound on spherical distance within two metres: uncertain
near misses at high latitudes may require review, never wider admission. Existing
anchor limits remain. Review dependency/cancellation failures use the existing
finite `road_metadata_review` diagnostic and privacy/correlation sink.

Planned gates: current road native/race/actual process-database restart, transfer
schema and safe telemetry, exact-current domain reuse, four existing workflow
checks, lifecycle-owned CI and packaging. Estimate 5–10 minutes from prior
24-second native and 262-second scoped composition plus build/setup; no UI change
justifies a full browser matrix expansion. Reuse unchanged prerequisite inputs,
artifacts, binaries and children only at exact hashes. Historical proofs retain
their original source/scope; graph aliases do not establish an actual engine
upgrade, general native correction catalogue, source/India or production result.

## Template-aware transfer/correction preflight — 25 October 2026

State: bounded implementation/runtime and canonical recording verified; final
integrity status is linked from execution state. Read OG22 and OG19 owning
plan/checklist/validation, current W02/W03/W04/W05 records and canonical proofs,
OG01 completed boundary/oracle lessons, shared automation and telemetry rules.
Open prerequisites have no completion-only lessons. Applicable prevention rules:
CP-001/002/005/006/007/009/015/018/022/023/024. Baseline and exact prerequisite
audit: `evidence/P10/road-selection-baseline/20261024T201928.063209Z/`.

Current import explicitly refuses every template reference. Binding correction
copies template pins without checking current template authority/retirement;
related-resource validation also occurs only in effects, after receipt replay.
No current production exposure is claimed: these domain tools remain unmounted.

| Assertion/gap | Existing coverage and decision |
| --- | --- |
| Exact transfer and private draft | Extend `runCorrections` with one isolated template-specific subtest; existing untemplated split/merge/quarantine, malformed transfer and source-key assertions stay unchanged. Reuse `roadTemplate`, canonical transfer and snapshot helpers. A separate subtest isolates template ownership/grants from the existing exact template inventory. |
| Immutable template revision/units/values through correction and restart | Reuse existing immutable definition registry and shared validator. Extend correction recovery with a dedicated template-bearing seed; do not serialize a caller-owned definition or import approval/history. |
| Current subject/template authority before replay | Use trusted mutation guards for both import and correction. Extend native revoked grant, retired/missing/mismatched template and no-effect assertions, including exact-command replay. |
| Retirement serialization, rollback and cancellation | Reuse the real PostgreSQL commit/blocker helpers and effect-count oracle; cover import/correction independently because they previously bypassed template admission. |
| Actionable private diagnostics | Extend the existing telemetry fault/privacy test for finite transfer/correction stages. No raw content, SQL, resource IDs or exception strings enter logs. |

Planned verification: existing road native inventory/restart with exact retained
native catalogue prerequisite; focused Go race/integration compilation; transfer
schema, safe telemetry and existing scoped saved-selection regressions. Reuse
unchanged database/permission/control/area/metadata/saved-route prerequisites only
when the complete input/artifact/binary closure remains exact. Current four
workflow checks and lifecycle-owned CI/packaging remain required. Estimate 8–15
minutes for runtime gates from prior 92-second roads and 5–10-minute scoped
regressions, excluding diagnosis/recording. No browser code or user flow changes;
no new rendered transfer journey/full matrix is claimed. Oldest-page recovery,
public release mounting, authenticated/source/India/device/operator/production
and whole-unit acceptance remain separate open work. Identity/source/corpus/
language and the supplemental plan remain deferred/inactive as recorded.

### Implementation and observed attempts

`ImportMetadata` now resolves only the existing routing-owned exact template
revision and invokes shared typed validation in its current-authority guard.
`CorrectMetadataBinding` uses the original immutable record revision, verifies
its digest and accepted current subject, validates its template pin and appends
the corrected private draft in the same authority transaction. Related guards
run before receipt lookup as well as new effects; serialized command identities
are unchanged. Current subject/catalogue/template locks remain held through commit.
No migration, browser source, default product mount or original scenario changes.
Finite `road_metadata` export/import/correction/read/review/integrity diagnostics
share existing correlation, safe cause classification and privacy limits.

Actual commands:

```sh
python3 scripts/roadselection/baseline.py
GOMAXPROCS=2 python3 scripts/implementation/probe_roads.py --native-bridge evidence/P10/native-road-runs/20261023T020329.367850Z/results
GOMAXPROCS=2 python3 scripts/roadtemplates/verify.py --transfer --resume evidence/P10/road-selection-baseline/20261024T201928.063209Z/reuse.json
GOMAXPROCS=2 python3 scripts/roadtemplates/verify.py --transfer --resume evidence/P10/road-template-transfer-verification/20261024T202749.091975Z/report.json
```

The [first road run](../../../evidence/P10/road-runs/20261024T202603.465502Z/report.json)
passes all **26** required native inventories and actual database/process restart
in **23.942389 seconds**. Its new isolated template group takes **0.43 seconds**,
including both actual PostgreSQL blocker orders for import and correction versus
retirement. Exact history/units/decimals, source-key conflict, missing/type-denied
templates, current related-grant fresh/replay refusal, event-fault rollback,+canceled lock acquisition and pool recovery pass. Existing untemplated cases
stay unchanged. The correction-specific fixture is synthetic straight-edge
engineering; the shared inventory's native curved bridge does not turn it into
actual-source/India or general native-catalogue correction acceptance.

The 15-group shared-area metadata native inventory passes in **19.757124
seconds**, transfer schema passes **18** cases, and five safe telemetry/privacy
inventories pass in **12.781681 seconds**. Existing telemetry fault canaries
cover all six new finite stages. Current controls, areas and saved-route native
regressions pass; unchanged database/permission and the new road/area-metadata
superset are reused after complete input/artifact/binary checks.

The [first aggregate](../../../evidence/P10/road-template-transfer-verification/20261024T202749.091975Z/report.json)
is retained failed: its root Chromium launch aborts with SIGABRT before any
journey runs, and process cleanup reports EPERM. The second selected test is
skipped, not passed. This is not application-journey failure proof, and the
underlying launch cause is unconfirmed. The retry uses the same code, browser
flags/assertions and deadlines in a separately permitted execution context.
Exact-current passing children are reused. All **389** first-attempt files,+including browser traces/logs and input snapshots, are hash-retained by the
baseline's `retained-attempts.json`. CP-009/CP-022 record the applicable recurrences.
Canonical/final recording waits for completed current regression gates.

### Current verified runtime and recording

The separately permitted unchanged [verification](../../../evidence/P10/road-template-transfer-verification/20261024T203252.770191Z/report.json)
passes. Its [scoped regressions](../../../evidence/P10/saved-selection-regressions/20261024T203253.114951Z/report.json)
finish in **261.599337 seconds**, including all four selected existing Chromium
workflow checks at root/subpath (zero skipped/flaky/unexpected cases), current
lifecycle-owned Go race/vet/integration/build/API CI, eight lifecycle and five
packaging cases. Unchanged database/permission and already-current road, area,
control, saved-route and metadata editor children are reused with full closures.
The 15-group metadata editor inventory covers the nine primitive groups and area
transfer once; no duplicate metadata fixture is launched. The small schema gate
is fresh in each wrapper attempt and all first-attempt outcomes remain separate.

`python3 scripts/roadtemplates/record.py --transfer --baseline
evidence/P10/road-selection-baseline/20261024T201928.063209Z --verification
evidence/P10/road-template-transfer-verification/20261024T203252.770191Z/report.json`
passes in the [canonical receipt](../../../evidence/P10/road-template-transfer-acceptance/20261024T203824.178934Z/receipt.json).
It versions **101** predecessor proofs, exact source diffs and prior artifact
bytes while retaining original statuses, sources, resources/releases and uploads.
The `--transfer` mode reuses the existing routing-template verifier/recorder/
finalizer with OG22/P10-W06 ownership; no duplicate orchestration suite is added.
Final integrity/plan/contracts/preservation status is linked by
`road_template_transfer_final_evidence` in execution state. Whole-unit completion
and original scenario statuses remain open; no completion-only lessons file is due.

The [first final audit](../../../evidence/P10/road-template-transfer-final-checks/20261024T204532.893485Z/report.json)
passes all 150 canonical proof checks and the syntax/plan/contracts/execution/
repository/doctor commands, but retains a failed `Final input drift` result:
three accidental inline plus signs in the new documentation were corrected
during its run. Exact prior document bytes and before/after hashes remain in
the baseline's `final-document-formatting/` receipt. No application/test/canonical
manifest changed. The final-only command is rerun against the corrected notes:

```sh
python3 scripts/roadtemplates/finalize.py --transfer --baseline evidence/P10/road-selection-baseline/20261024T201928.063209Z
```

Next inspect oldest-page restart recovery, native correction/catalogue breadth
and public release wiring against exact current prerequisites. No new human
resource, paid provisioning, all-India build, identity/session or supplemental
activation is needed for this verified bounded slice. Existing actual-source,
authenticated/product/device/operator/production acceptance remains open.


## Explicit map-section inspection preflight — 23 October 2026

State: bounded section implementation and required runtime gates verified; full
unit remains open. Read owner plan/checklist/validation, exact
W02/W03/W04 maps prerequisites and actual owner observations, OG01 completed
lessons, current common pitfalls and mandatory automation preflight. Applicable
CP-001/002/005/006/007/009/010/014/018/021. Open prerequisites have no whole-unit
lessons. Baseline: `evidence/P10/road-selection-baseline/20261023T170411.179492Z/`.

| Assertion | Existing coverage and decision |
| --- | --- |
| Exact point, interval, ordered/repeated and disconnected whole-road targets | Existing route matching requires positive continuous paths. Add a distinct pure selection-matching contract test; share identity/intersection logic with current path matching and preserve every path assertion. |
| Fresh section/road authority, exact selection revision and catalogue | Extend existing SelectionHTTPAuthorityPinsExactScopeAndStrictWire inventory; no duplicate native fixture. Hold section/road authority through bounded projection. |
| Current published records, provenance, exact inert fields, budgets/cursors | Reuse existing enrichment batch, publication/head barriers and signed inspection handler; extend existing selection HTTP inventory for target pinning/withdrawal. |
| Rendered inspection, reload, point/whole/ordered scopes and late/denied clearing | Extend existing selector journeys and owned native fixture; no separate browser suite or publisher journey claim. |
| Restart | Extend existing independent browser-created section recovery to reproject exact metadata after real database/process restart. |

Planned gates: focused ordinary race/TypeScript and integration compile; existing
road selector at both bases/five projects (60 executions), all native inventories
and real restart using the hash-verified retained native catalogue; existing
saved-selection scoped regressions with exact-current prerequisite reuse and
current lifecycle-owned CI/packaging/workflow gates. Estimated validation 15–25
minutes, excluding diagnosis/recording. Old shared browser matrices retain
historical scope. No all-India work, identity integration, paid provisioning or
supplemental scope. Original scenarios remain open; product handlers stay unmounted.

### Implementation and first attempts

`MatchSelection` shares exact identity/intersection rules with path matching but
validates two immutable explicit selections. Target points remain zero-radius;
whole-road targets need no path continuity; actual opposite directions and target
sequence preserve repeated visits. The common bounded publication batch returns
`road_selection` occurrences and deduplicates exact record/occurrence keys.
`EnrichSection` holds current section, road and selection-head locks through
configured catalogue restoration and public projection. It rejects old revisions,
missing/mismatched catalogues and review-required selections. The opt-in reader
uses `road-sections/{id}/{revision}` with the existing signed cursor handler.
The road panel clears and fences inspection on edit/load/cancel/close/denial.
No product service mounts change.

The first native attempt (`road-runs/20261023T170917.087147Z`) incorrectly reused
expired 21–22 October records for a current 23 October selection. The empty page
was correct; separate evergreen fixture records now isolate this selection test.
Chromium independently aborted at sandbox startup (SIGABRT/EPERM), so a separately
permitted attempt retains that environment failure. The next native attempt
(`road-runs/20261023T171207.971964Z`) verified the new authority barrier but left
B's temporary road read grant active before an unchanged predecessor denial.
The helper now restores the prior grant state. Its already-failed wrapper was
stopped through its owned cancellation handler after three rendered journeys
passed; the partial run/input drift remains unaccepted. CP-001 records both fixture
recurrences. No effective-time, permission or predecessor assertion was weakened.
Existing cursor coverage now checks all public/private/section/revision crossover
pairs. Focused current race checks pass; full current verification is running.

### Current section/native/browser verification

`GOMAXPROCS=2 python3 scripts/roadselection/matrix.py --native-bridge
evidence/P10/native-road-runs/20261023T020329.367850Z/results` passes in the
separately permitted owned-browser context. [The current matrix](../../../evidence/P10/road-selection-matrix/20261023T171435.835341Z/report.json)
contains **60 browser executions** (all six extended existing journeys, five
projects, both prefixes), zero skipped/flaky/unexpected cells and **25 native
inventories per prefix**. Root/subpath wrappers took **378.779 / 385.447 seconds**.
Each real database/process restart independently reconstructs the configured
catalogue and compares the exact metadata projection for all **35 browser-created
sections** against the captured pre-restart body, excluding only the intentionally
fresh effective-at clock. No staging or recalculation is involved. The owned
publication fixture is pre-seeded; no rendered publisher/real account proof is
claimed. Three actual current desktop/Android/iOS-emulated captures were inspected;
physical device/assistive-technology and whole-product visual acceptance stay open.

`GOMAXPROCS=2 python3 scripts/directions/probe.py --saved-selection --reuse-graph
.tools/P09/directions/20261023T151110.492595Z/g4 --grep 'native metadata
inspection|native alternatives switch'` passes all **20 affected route browser
executions**, **90 native legality cases**, all four native routing/HTTP inventories
and real saved-path/database/process restart. The [current report](../../../evidence/P09/directions-runs/20261023T172816.985450Z/report.json)
took **422.529 seconds**. Calculated/persisted public-road records and separate
private notes retain their original scopes, exact metrics/paths and current
permission guards. This run is fresh affected regression proof; the old 920 shared
browser cells retain their historical scope.

The regression reuse map explicitly selects the current root road wrapper as a
superset of the required owning road inventories; full input/artifact/native-binary
checks remain mandatory. Existing unchanged database, permission, control,
metadata and saved-native proofs are reused only when the verifier accepts their
complete exact closure. Fresh areas, four existing workflow executions and current
lifecycle-owned CI/packaging are running. Actual validation is longer than the
initial estimate because the affected route probe took 7.0 minutes rather than
its prior 4.3-minute baseline; scope, deadlines and all assertions are unchanged.

### Scoped workflow timeout diagnosis

The first current regression aggregate is retained failed at
`evidence/P10/saved-selection-regressions/20261023T173533.515358Z/report.json`.
Its root two-case workflow passed; the subpath first case exceeded the existing
35-second whole-test deadline and its second case did not run. The trace,
screenshot/video/console/network and independent timing diagnostic are retained
at `evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-timeout-diagnostic.json`.
Initial map readiness took 13.14 seconds and the final public-link readiness
completed around teardown in 6.59 seconds, within their individual 25-second
map bounds. Prior saved-path/metadata/style/reload/storage/privacy assertions
completed. This does not establish a root cause or erase the whole-test failure.
CP-008 records the observation. The unchanged focused subpath retry is running;
a separate unchanged full two-case subpath gate remains required. Application,
fixture, assertions and deadlines are unchanged. Already passing selector/route
matrices and exact-current domain/root-workflow children remain reusable.

### Next maps adapter after this slice

Current source review of `apps/web/src/metadata/useMetadata.tsx` and
`docs/development/METADATA-EDITOR.md` confirms the generic rendered editor still
accepts canonical area subjects only. Road `PutMetadata`/`PublishMetadata` domain
methods exist, while the road HTTP adapter currently exposes selection only.
After this W05 slice's remaining gates close, the next concrete maps step is
**P10-W03 / OG19 live road-section metadata authoring and separate publication**,
reusing the generic values/forms and exact current section/road/catalogue authority.
This is an unblocked adapter gap from the owning record, not a duplicate domain
implementation. Native correction/transfer composition remains open under W06;
identity/session and product mounting stay deferred. No new unit starts here.

### Reuse review and execution-budget trial

A 60-second case-only execution-cap trial was applied with byte-proven unchanged
actions/assertions, but its full attempt then reached the unchanged six-second
saved-route request limit. The trial is **reverted and unaccepted**; the workflow
source is byte-identical to the original 35-second-cap source. Both the review and
restoration receipts are retained. Read-only host sampling found concurrent
unrelated Java test processes using substantial CPU; no unrelated process was
stopped and this observation does not establish root cause. No application,
map/action/request deadline or final accepted test cap is relaxed.

The regression runner's shallow `current()` check incorrectly offered the old
workflow root parent for reuse after its child browser source changed during that
trial. Final recursive recording would refuse that child, so no canonical proof
was admitted. Current source review found the existing recursive verifier in
`verify_metadata_editor.current`; reuse it while preserving the saved runner's
native-binary and parent hash checks. Coverage review inspected
`tests/contract/test_prerequisite_audit.py` (canonical proofs, raw run reports
rejected) and `tests/testing/test_runner.py` (selection/execution/report shape).
Neither covers raw parent/browser-child reuse. Extend that existing runner test
file with distinct child-source, child-artifact and retained native-binary faults;
no separate test suite/fixture is needed. Preserve a failing-before-fix result,
then run the nine current runner tests. This test-only/tooling correction leaves
all Go/web sources and accepted selector/route matrices unchanged. Fresh/resumed
regressions must use recursive child verification and retain all prior attempts.

### Current workflow pass and lifecycle wrapper correction

The original-deadline full two-case subpath workflow passes at
`evidence/P12/workflow-runs/20261023T180526.184574Z/report.json`. The root's exact
original source/child/binary closure passes the new recursive reuse verifier.
All four required workflow executions therefore pass with the original workflow
cap; the rejected 60-second trial remains reverted and separately retained.
Nine existing runner tests pass, including the three added reuse faults.

The next aggregate, `saved-selection-regressions/20261023T180525.354705Z`, retains
a lifecycle failure: seven inventories pass, then its outer `validate` wrapper
stops at 210 seconds despite the CLI's existing 240-second CI allowance. Partial
CI has 178 passing top-level race methods, vet/integration compile and 54 HTTP
observations, with no final build/report; it is not accepted as completed CI.
Read OG04 owning plan/checklist/validation and actual source before the bounded
harness fix. Expose the unchanged inner 240-second cap; derive outer 270 seconds
including cleanup/evidence. The actual CI/per-command/scanner limits and every
assertion remain unchanged. Existing foundation tests and the native
DocumentedValidateRunsCurrentCI inventory cover this wiring; no duplicate test is
added. Current lifecycle/CI/packaging verification remains required. CP-008 records
the recurrence; the owned fixture cleans up and unrelated resources are preserved.

## Persisted saved-path public-road inspection preflight — 23 October 2026

State: persisted saved-path public-road composition and canonical scoped recording verified in bounded maps engineering. Reviewed current OG22 plan/checklist/validation,
P10-W02/W03/W04 manifests and actual owner observations, OG01 lessons, shared
pitfalls and mandatory automation preflight. Applicable CP-001/002/005/006/007/
009/010/014/018/019/021. Immutable baseline:
`evidence/P10/persisted-enrichment-development/20261023T160641.017693Z/`.

| Assertion/gap | Existing coverage and extension decision |
| --- | --- |
| Persisted native path, current authority through projection | Extend the existing saved-route enrichment helper and its snapshot/projection revocation barrier; use a trusted bounded callback, never browser geometry. Both note and public-road projections need the same current-path guard. |
| Exact native corridor, current publications, private separation and missing graph | Extend the existing live enrichment HTTP inventory; reuse the native catalogue/graph fixture and two independent corridors. Saved references do not require an unexpired staging token. |
| Explicit path replacement, historical refusal, reload without calculation | Extend the existing alternatives/save/note browser journey; add public-road checks before/after replacement and reload, keeping independent panels and budgets. Existing native inspection cancellation/late/denial journey remains an affected smoke. |
| Revocation after snapshot, current revision changes and locked projection | Extend the existing domain barrier case for both projection types; preserve the owning 15 native inventories and real restart. |
| Separate cursors/scopes | Extend the existing inspection cursor test to reject public-road/private-note target crossover. |

Scope decision: finish persisted saved-path public-road composition as this
bounded slice. Explicit point/whole-road map-section inspection is the next
independent slice and is not claimed by treating a section as a continuous path.
No new standalone browser test or duplicate setup is needed.

Planned gates: focused ordinary race/inspection tests and integration compile;
existing directions probe with the hash-verified sealed graph, 90 native legality
cases, affected two journeys across five configurations and root/subpath, actual
database/process restart; saved-selection scoped regression runner with exact
current prerequisite reuse, current saved-native/affected workflow/lifecycle-owned
CI/packaging; five existing model tests and final contracts/plan/preservation/default
mount gates. Expected 12–18 minutes using the previous 214.641-second matrix and
579.576-second regressions; diagnosis/recording excluded. Old 920 shared cells
remain historical. Full original/authenticated/source/India/operator/device/
production acceptance and identity/source/language follow-up remain open/deferred.
No human upload, paid resource or whole-unit lessons file is due.


### Persisted-inspection runtime verification

`routeinspection.SavedRoads` resolves `saved-route-roads/{id}/{path-revision}`
from the exact durable saved path. It does not need a staging token and does not
calculate another route. `savedroutes.Store.ProjectPath` shares the current-path
snapshot/authority guard with existing note enrichment. It reacquires current
route authority after loading, refuses a changed revision and holds authority
through the trusted read-only native verification and bounded public projection.
Archived/replaced/historical paths and denied current reads cannot provide geometry
as an implicit capability. A cancelled projection discards its result.

The existing native bridge verifies every accepted directed native walk, shape,
graph/profile and configured catalogue. Missing native capability is unavailable,
not an empty successful page. Published records and contradictory provenance retain
exact numeric tokens and `road_interval` occurrences. Private notes retain their
own `saved_path` scopes; neither projection merges IDs or budgets with the other.
The UI labels each panel independently, clears both across edits/history/replacement,
and fences a held old response while replacing the path. Signed cursor targets
refuse public-road/private-note crossover. Default product mounts are unchanged.

Actual commands:

```sh
GOMAXPROCS=2 python3 scripts/directions/probe.py --saved-selection \
  --reuse-graph .tools/P09/directions/20261023T151110.492595Z/g4 \
  --grep 'native metadata inspection|native alternatives switch'
GOMAXPROCS=2 python3 scripts/savedselection/regress.py \
  --resume evidence/P10/saved-selection-regressions/20261023T162104.552465Z/report.json
python3 scripts/savedselection/models.py
```

- [Current native/browser/restart report](../../../evidence/P09/directions-runs/20261023T161229.177668Z/report.json): **20 affected browser executions**, 90 native legality cases and all four extended native routing/HTTP inventories pass. The complete run took **259.781426 seconds**. Real database/process restart independently reprojects public records for two dedicated persisted-inspection routes with no staging store and the same exact native catalogue. The existing 12 recovery seeds retain 34 paths, 56 annotation rows and 101 historical snapshots, with unchanged replay/event/receipt assertions. The separate scratch route proves replacement/historical/archive refusal.
- [Saved-domain native/restart report](../../../evidence/P10/saved-route-runs/20261023T161819.525999Z/report.json): all 15 owning inventories pass. Its existing projection barrier now covers private notes, public-path callbacks and a changed route revision. Revocation/changes between snapshot and reauthorization refuse projection before the callback runs and leave no acquired connections. The completed child was reused after exact checks when the account-limit interruption stopped its aggregate.
- [Independent native closure](../../../evidence/P10/persisted-enrichment-development/20261023T160641.017693Z/native-closure.json) matches all 172 linux/arm64 integration compile inputs to the frozen current runner. [Five existing model checks](../../../evidence/P10/saved-selection-models/20261023T161117.072860Z/report.json), focused ordinary race checks, integration compilation and TypeScript checking pass. [Three actual captures](../../../evidence/P10/persisted-enrichment-development/20261023T160641.017693Z/visual.json) were inspected on desktop and Android/iOS emulation; physical-device acceptance remains open.

[Current scoped regressions](../../../evidence/P10/saved-selection-regressions/20261023T162248.491009Z/report.json)
pass in **500.346985 seconds** after the test-only locator correction: all four
existing workflow executions, eight lifecycle and five packaging cases, with
current CI (**177 Go race methods**, integration compile, vet, locked modules,
generated types/web build and 54 HTTP observations). Road/area/saved-native
children from this session and unchanged database/permission/control/metadata
children are reused after complete input/command/artifact/binary checks. The
original interrupted aggregate and the failed workflow aggregate remain separate;
no application/native matrix rerun was needed for the test-only selector fix.
The [canonical proof](../../../evidence/P10/P10-W05/manifest.json) and
[recording receipt](../../../evidence/P10/live-enrichment-acceptance/20261023T163207.677647Z/receipt.json)
pass with 24 fresh browser executions and **97 exact predecessor proof versions**.
All first-failure/interrupted artifacts, exact source diffs and the original W05
proof/artifacts remain bound without promoting old shared matrices. Final
plan/contracts/default-product refusal checks pass. Final proof: evidence/P10/live-enrichment-final-checks/20261023T163613.904265Z/report.json.
The historical
920-cell shared matrix retains its original scope; this continuation does not
invent a new execution for it. Explicit map-section point/interval/ordered/whole-road
composition remains next; it must respect section identity and need not be a
continuous native route. Multi-catalogue/profile deployment, complete original/
authenticated/source/India/operator/device/production acceptance remain open.
Identity/session and source/language/corpus follow-up remain deferred. No human
upload/action or completion-only whole-unit lessons file is due.

### Persisted-inspection observed attempts

The first browser run aborted at sandbox Chromium launch before reaching the
app; retained at `evidence/P09/directions-runs/20261023T161022.403089Z/report.json`.
The separately permitted unchanged native/browser/restart run passes at
`evidence/P09/directions-runs/20261023T161229.177668Z/report.json`. CP-009 records
the environment recurrence. The account-limit interruption stopped the first
regression aggregate after road/area completion; its saved native child completed
independently with all 15 inventories/restart. Exact-current child hashes/binaries
were checked before resuming; the incomplete parent remains unchanged.
The first resumed workflow check exposed an ancestor-wide inspection-button
locator that became ambiguous with the two separate panels. CP-010 records the
failure and exact-region correction. This extends the existing test without
changing its assertions, application bytes, or the separately passing 20-cell
native/browser matrix. A new affected workflow/regression attempt is required.

## Live native enrichment preflight — 23 October 2026

Preflight state: implementation in progress. Read the owner plan/checklist/validation,
current tracker and OG19/OG20/OG21 actual prerequisite records (including the
current native bridge, calculation-time pin and path-specific removal fix),
OG01 boundary/oracle lessons and the mandatory automation preflight. These
predecessor units remain open and have no completion-only lessons files.
Applicable pitfalls: CP-001/002/005/006/007/009/010/014/016/018/019/021.
The immutable baseline is
`evidence/P10/live-enrichment-development/20261023T150205.407560Z/`.

Coverage/reuse decision before adding tests:

| Assertion/gap | Existing coverage | Decision |
| --- | --- | --- |
| Exact staged calculation and alternative, expiry and caller immutability | `TestSelectionSnapshotsBoundsAndExpiry` | Extend its existing cases for read-only inspection lookup and immutable native values; the opaque token pins the complete timestamp-bearing snapshot. |
| Native fractions/curved shapes/profile/catalog matching | `roadnative` bridge tests and native OG20 proof | Extend the bridge to an accepted multi-leg Direction; compare its directed walk to fresh exact native evidence, retaining occurrence order. No recalculation or browser edge input. |
| Current published metadata, provenance/deduplication, withdrawal and bounded pages | Existing road enrichment native inventories | Reuse these semantics; extend the live directions native fixture with an explicitly grouped tiny alternative-road catalogue and a real HTTP reader. |
| Live selected-path notes, replacement and current authority | Existing live saved selection/native restart and saved enrichment tests | Extend the live HTTP inventory for inspection, denial, withdrawal and restart; reuse its database setup and exact path/history oracles. |
| Rendered native route/annotation inspection and target switching | Existing directions alternatives/save journey; area inspector cancellation/denial journey | Extend alternatives for saved-note inspection; add one distinct native-road inspection journey for alternative-specific matching, cancellation/late reply and publication removal. Its native catalogue/route target differs from area coverage. |

Selected gates: focused ordinary race/bridge/inspection tests and integration
compile; the existing directions runner with one sealed graph reused after its
current verification, fresh 90-case legality/native HTTP checks, affected browser
journeys across five pinned configurations and both bases, then actual database/
process restart; current CI, lifecycle and packaging; plan/coverage/contracts
integrity. Expected runtime: roughly 6–12 minutes for affected native/browser
gates, plus 2–4 minutes for shared checks, excluding diagnosis/recording. The
previous full directions root/subpath browser wrappers measured 282/543 seconds;
we select affected journeys instead of automatically repeating all ten. Existing
unmodified road/metadata/permission/control gates may be reused only after full
input/command/artifact checks; no new historical browser pass or full acceptance
is inferred from reuse. The old 920-cell shared matrix retains historical scope.

Identity/session, source/corpus/language, operator/device/production and complete
original scenario acceptance remain open. Private product handlers stay unmounted.
No new human upload/action or whole-unit lessons file is due.

## Live inspection runtime and regression verification — 23 October 2026

The current bounded live slice passes. `Selections.Inspect` resolves an exact
server-staged calculation and selected alternative; `Path.Native` returns a deep
copy. `roadnative.Bridge.Direction` checks each accepted leg against fresh exact
native trace evidence, then reuses the existing fraction/catalogue matcher. It
retains occurrence order and refuses missing catalogue/profile coverage. The
literal calculation timestamp is hashed into a valid road-path revision pin,
including RFC3339 zero-offset spellings. No route is recalculated during inspection.
`routeinspection.Native` then projects only current published road records;
`routeinspection.Saved` projects current private path notes under current authority.
These projections remain separate and default services do not mount either one.

The rendered native route panel now identifies the exact staged alternative.
Saved-note inspection resets after every saved-route revision, is locked during
pending edits and is absent for historical selection. The existing alternatives/
save/annotation journey now verifies exact inert note values, edit invalidation,
path replacement and history. The distinct native metadata journey verifies two
independent contradictory records on each different native corridor, exact values,
late selection replies, cancellation, denied refresh and recovery. The owned
HTTP/native fixture proves current publication withdrawal and private-note denial;
these are integration actions, not authenticated or rendered publisher journeys.

Actual commands and immutable evidence:

```sh
GOMAXPROCS=2 python3 scripts/directions/probe.py --saved-selection \
  --reuse-graph .tools/P09/directions/20261023T125625.545474Z/g4 \
  --grep 'native metadata inspection|native alternatives switch'
GOMAXPROCS=2 python3 scripts/savedselection/regress.py \
  --resume evidence/P10/saved-selection-regressions/20261023T131133.729536Z/report.json
python3 scripts/savedselection/models.py
```

- [Native/browser/restart report](../../../evidence/P09/directions-runs/20261023T151110.492595Z/report.json): all 20 affected browser executions, 90 native legality cases and the four extended native HTTP/routing inventories pass. Actual database/process restart preserves 12 created routes, 34 paths, 56 annotation rows, 101 historical snapshots and the exact public native-road metadata IDs. Lost-reply command replay/count assertions retain their existing native scope. The complete run took **214.641 seconds**.
- [Scoped regressions](../../../evidence/P10/saved-selection-regressions/20261023T151713.971784Z/report.json): all 15 owning saved-route inventories/restart, nine affected area inventories/restart, four existing private-workflow browser executions, eight lifecycle and five packaging cases pass. Lifecycle owns one current complete CI run: **177 Go race methods**, vet, integration compilation, locked modules, generated types/web build and HTTP/contracts. Database, permission, control, metadata and road reports are reused after every declared input, artifact and native binary matches. Actual regression composition took **579.576 seconds**; lifecycle recovery/cancellation/CI and fixture setup dominate this run. No historical shared browser count is claimed fresh.
- [Five model checks](../../../evidence/P10/saved-selection-models/20261023T152332.494651Z/report.json) pass in 0.4 seconds. [Independent native-arm64 closure audit](../../../evidence/P10/live-enrichment-development/20261023T150205.407560Z/native-closure.json) matches all 172 native integration compile inputs to the frozen runner declarations. [Three retained captures](../../../evidence/P10/live-enrichment-development/20261023T150205.407560Z/visual.json) were reviewed on desktop and Android/iOS emulation; physical devices remain open.

First attempts are preserved separately. The [first browser run](../../../evidence/P09/directions-browser/20261023T150832.414828Z/report.json)
failed at sandbox Chromium startup before reaching the app. The [permitted next
run](../../../evidence/P09/directions-browser/20261023T151003.557864Z/report.json)
exposed duplicate React sibling keys shared by SaveSelection and Inspector:
alternative switches left four save-name controls in the DOM. A component-specific
key prefix fixes the identity collision; the original exact accessible-name
assertion remains. CP-010 records this recurrence. Current root/subpath matrices
pass without retries, skipped/flaky cells or choosing a duplicate control.
Earlier passing native results keep their pre-correction source scope.

The [canonical scoped proof](../../../evidence/P10/P10-W05/manifest.json) and
[composition receipt](../../../evidence/P10/live-enrichment-acceptance/20261023T152719.485120Z/receipt.json) pass. The recorder preserves 97 exact predecessor versions and binds all
24 fresh browser executions without promoting the old shared matrices. Final
plan/contracts/default-product refusal checks pass. Final proof: evidence/P10/live-enrichment-final-checks/20261023T154120.809343Z/report.json. The remaining next slice is persisted saved-path public-road
and explicit map-section inspection composition, preserving separate public-road
and private-note authority/scope/pagination. Multi-catalogue/profile deployment,
complete original/authenticated/source/India/operator/device/production acceptance
remain open. Source/corpus/language and identity/session work remain deferred.
No new human responsibility or whole-unit lessons file is due.

## P10-W06 maps engineering — 21 October 2026

**State:** verified in unmounted maps/domain engineering. Full P10-W06/OG22,
original scenarios and authenticated product acceptance remain open.

Read the owner plan/checklist/validation, exact W05 canonical proof, W02/W03/W04
actual implementation observations, shared P10/architecture contracts, automation
and OG01 boundary/oracle lessons. Open prerequisite units have no whole-unit
lessons. Identity remains deferred; source/corpus/language follow-up stays parked.

`roads.Store.ReviewRebinding` records an explicit current-editor accept/quarantine
decision and reason with an immutable section revision, exact target catalog,
authority/audit/receipt/outbox transaction. Reviewed split/merge mappings preserve
durable identity, scope, direction, carriageway/grade and bounded trace agreement.
Deleted, ambiguous, realigned and reused-ID associations remain quarantined on
the source scope. Ordinary section edits cannot bypass a graph review.
`CorrectMetadataBinding` moves the same record to the accepted current subject as
a private draft; publication requires a separate current publisher action.
No record or saved-path annotation follows a new graph implicitly.

The enrichment batch rechecks the current section head and locks it through
projection. A native barrier changes the section after candidate selection and
observes no stale binding in the response. Current publication/access checks,
private no-store HTTP inspection and absent shared response caches carry forward.

`metadata.Transfer` freezes a bounded single-record schema, actor-scoped source
key, exact record and domain context. Routing/spatial adapters export only current
permitted records/notes and import into existing permitted subjects. Road catalog
context, area geometry/coverage summary and saved-path hash/scope must match.
Exact decimal tokens, Unicode, null/presence, sources and effective dates survive.
Unknown/duplicate members, forged owner/approval/context and changed-path notes
are refused. Exact source-key retries return a durable acknowledgement without
new rows/events. No ownership, ACL, publication or history is imported. Current
authority is held through export construction and commit. Source/target/context
limits and domain rules are documented in [the reusable guide](../../../docs/development/METADATA-CORRECTIONS.md).
Migration 0020 adds append-only routing review/correction tables; earlier migrations,
existing authority rules, browser sources and default mounts remain unchanged.
P13-W04 retains operator release/job orchestration ownership.

### Current evidence and preserved attempts

- [Native composition](../../../evidence/P10/correction-native/20261021T164625.997117Z/report.json): 22 road, 15 area-metadata and 15 saved-route inventories, database/process restart, current race/contract checks and 18 JSON Schema cases pass. Road restart explicitly exports an imported record and verifies review history. Area/saved-route restart retains their existing persistence scope.
- [Required regressions](../../../evidence/P10/correction-regressions/20261021T164615.838934Z/report.json): twenty-migration database, CI (145 top-level Go race tests, including four retained-baseline methods), permission/control, area/restart, eight lifecycle and five packaging cases pass. The metadata schema observation method is skipped by ordinary CI and passes in its owning native harness. Selective reuse verifies exact source/artifact hashes.
- [Fresh final foundation matrix](../../../evidence/P03/foundation-e2e/20261021T165408.973840Z/report.json): all 70 cells pass with zero failures, skips or retries. The 76 unchanged browser inputs retain the 670 non-foundation W05 cells in their historical scope; no rendered transfer/review journey is claimed.
- [Canonical proof](../../../evidence/P10/P10-W06/manifest.json) and [recording receipt](../../../evidence/P10/correction-acceptance/20261021T165620.485925Z/receipt.json) retain exact inputs/artifacts/binaries/images, fourteen reviewed existing-file diffs, original failures and 90 predecessor proof versions.

The first native build caught a test field-name error (`Records` versus `Items`).
The next run caught an obsolete oracle that treated a quarantined source binding
as a target-graph binding. Both complete failed runs remain retained under
`evidence/P10/road-runs/20261021T153727.260063Z/` and
`evidence/P10/road-runs/20261021T153755.133222Z/`.

Final review found the section-head race above and a lossy float comparison in
import context validation. Projection now holds the current head, and sorting
catalog JSON preserves numeric tokens. A forged coordinate that rounds to the
same float is refused. Both fixes have fresh native/current CI proof. The first
regression composition correctly failed after compiled inputs changed during
lifecycle/CI; it remains retained at
`evidence/P10/enrichment-regressions/20261021T162748.802069Z/report.json`.
Later passing native/browser/regression attempts before the final numeric fix
retain their historical scope; the final exact-current composition is linked
above. The baseline omitted saved-route snapshots; exact W05 retained bytes were
hash-verified and recorded separately in its supplemental receipt.

### Remaining acceptance and next work

Product transfer/review endpoints remain unmounted. Actual-engine curved-edge/
fraction catalog/path bridging, authenticated/private product UI and HTTP
session/disconnects, distributed cache orchestration, full original procedures,
operator release/rebinding jobs, actual source/India, physical devices and
production remain open. The synchronous domain review is not the operator job.
Existing sources, scenario statuses, releases/resources and uploads are preserved.
No new human upload/action or whole-unit lessons file is due.
Next safe maps work is P10-W07 / OG23 typed authorised routing controls under
its maps-first P02-W08/P09-W04/P10-W02 engineering prerequisites. It has not
started. Identity and source/corpus/language follow-up remain deferred.


## P10-W05 maps engineering — 21 October 2026

**State:** verified in maps engineering scope. Full original P10-W05/OG22 and
authenticated product acceptance remain open.

Read the owner plan/checklist/validation, shared architecture and P10 milestone,
exact P10-W02/W03/W04 engineering proofs and actual implementation observations,
automation rule and OG01 boundary/oracle lessons. The prerequisite units remain
open and have no whole-unit lessons file. Identity remains deferred; source,
corpus and further language follow-up stay parked. This work activates no
supplemental feature, actual source import or paid infrastructure.

`metadata.SpatialStore.EnrichArea` projects current published records on the
explicit selected canonical area revision. `roads.Store.Enrich` matches current
published road records against exact graph/profile/catalog-pinned paths. Existing
W02 point/direction/partial/carriageway/level rules remain authoritative. Identical
record/occurrence/edge/fraction matches deduplicate, while repeated path visits
retain sequence identity. Contradictory records, optional source strings, effective
dates, exact arbitrary JSON and pinned area templates remain independent.
Private subject geometry, labels, author and history are excluded.

Routing-owned road records add immutable revision snapshots, separate publisher
approval and private corrections/withdrawal. Current actor/resource/subject grants,
retry identity and atomic audit/outbox use the existing authority transaction.
Migration 0019 adds routing tables and coherence guards without changing previous
migrations or authority rules. Routing template references remain refused until a
routing-owned registry exists. Unpublished road/area records stay editor-only.

Saved-path enrichment independently checks current route authority even when the
geometry was read before revocation, then reacquires authority and holds it through
projection. It refuses a concurrently changed route snapshot and returns only
current active path notes.
Private notes cannot become public road facts. The companion projection runs
after calculation and cannot supply engine options or modify geometry/ETA.

`inspection.Handler` is an unmounted Go adapter with trusted identity/readers,
selection/time-bound HMAC continuations and fresh publication/access checks on
every page. It rejects browser actor/SQL/routing inputs and uses private no-store
responses. The TypeScript inspector renders generic fields and exact scopes,
keeps numerical tokens exact, displays decoded strings as inert React text,
replaces bounded pages, clears denials/cancellation/changed targets and ignores
late responses. The owned browser fixture mounts only selected-area inspection
with a fixed publisher. The route panel uses the same inspector; an actual-engine
route-to-catalog resolver and product mounting remain open.

See [the reusable guide](../../../docs/development/METADATA-ENRICHMENT.md) for
commands, adopted bounds and response semantics. The maximum 128-span fixture
returned 20 records / 260,868 bytes in 12.520042 ms under a 5-second / 262,144-byte
engineering policy. This is not a production capacity measurement.

## Retained evidence and observed attempts

[Canonical P10-W05 proof](../../../evidence/P10/P10-W05/manifest.json) and
[recording receipt](../../../evidence/P10/enrichment-acceptance/20261021T151906.734660Z/receipt.json)
pass with exact current sources/artifacts, reviewed diffs and **89 versioned
predecessor proofs**. All **740 current rendered cells** pass: 90 metadata, 120
saved areas, 100 editor, 120 map, 80 postal, 70 foundation, 80 search and 80
directions. The final composition reuses only unchanged input/artifact proofs;
foundation reran after the late saved-path Go change. CI passes **138 active Go
race methods plus four retained-baseline methods**. Full original assertions are
not marked passed by these supporting runs.


Baseline: `evidence/P10/enrichment-baseline/20261021T140354.177020Z/` retains exact
original sources, native catalogues, execution state and canonical proofs.
`evidence/P10/enrichment-review/20261021T142057.195880Z/report.json` resolves exact
previous bytes for all fourteen changed existing input paths.

- [Native composition](../../../evidence/P10/enrichment-native/20261021T151007.919589Z/report.json): fourteen road and fourteen saved-route inventories pass, with predecessor database/process restart checks. Road HTTP actually pauses after path pinning, withdraws publication, then rechecks before projection. Current grant revocation after reading private route geometry prevents saved-note disclosure. Long/repeated paths, explicit truncation, graph refusal, exclusive effective dates, inert custom fields, atomic effects, SQL isolation, cancellation and recovery pass.
- [Required native regressions](../../../evidence/P10/enrichment-regressions/20261021T151234.348631Z/report.json): nineteen-migration database, CI, permissions, controls, fourteen metadata inventories/restart, canonical area/restart, eight lifecycle and five packaging cases pass.
- The first browser attempt aborted Chromium at startup inside the sandbox. The second reached the product and exposed escaped strings in generic field display. Strings now decode for readable inert text, while exact canonical JSON remains inspectable. Both failed attempts retain their traces/logs and exact inputs.
- The next two inspector journeys passed, but their wrapper refused a resource-preservation claim when one Docker container disappeared while native fixtures were finishing concurrently. Its ID alone does not establish ownership. Final browser acceptance runs serially; no failed report is relabelled as passing.

A final concurrency review found that the initial saved-path projection parsed
its values after the snapshot read transaction had committed. Enrichment now
reacquires current authority and holds it through projection. A native transaction
barrier revokes the grant precisely between snapshot and projection and observes
NOT_FOUND with no leaked lease. This late change has fresh native/race/CI
proof; unaffected rendered results are reused only by exact input/artifact hashes.
The first aggregate retained all passing rendered results but correctly reported
input drift. A selective composition then encountered the same sandbox browser
startup failure in foundation. The permitted fresh foundation run passes, and
the final exact-current aggregate passes. Both failed aggregates and the failed
foundation launch remain retained.

## Remaining scope

Actual-engine catalog/fraction import and accepted-route context bridging,
rendered road selection/saved-route saving, private road/area enrichment policy,
routing templates, actual authenticated sessions and private HTTP disconnects,
independent annotation ACLs, complete original scenario procedures, source/data
rights/India, physical devices and production remain open. Existing human
responsibilities carry forward; this slice needs no new upload or operator action.
Original sources/scenario states, active releases/resources and uploads remain
preserved. No whole-unit lessons file is due while W06/full OG22 stays open.
Next safe maps work is P10-W06 correction/revocation, reviewed graph rebinding
and metadata import/export under P10-W05 engineering prerequisites. It has not
started. Identity remains deferred and source/corpus/language work stays parked.

### Final documentation digest failure and controlled repair

The first final audit passed default-product refusals, plan/contracts/execution,
repository and doctor checks but refused the W05 common-pitfalls digest. A late
CP-010 note edit and restoration overlapped canonical recording; its intermediate
digest was retained by the new W05 proof. The application/native/browser inputs
were unchanged. Exact old/intermediate source bytes, the first finalizer, the two
affected proof versions and the explicit documentation-only revision are retained
at `evidence/P10/live-enrichment-document-repair/20261023T154055.050306Z/receipt.json`. CP-006 records this recurrence. The failed final report
remains failed. Its individually passing unchanged binary/HTTP/doctor gates may
be reused after exact source/artifact/binary checks; all current canonical hashes
and affected metadata gates rerun. No application regression is fabricated or
repeated solely for this documentation repair.


## Explicit section completion evidence — 24 October 2026

All 84 required current browser cells pass: 60 section selectors, 20 affected
calculated/persisted native-path inspections and four existing workflows. The
unchanged focused workflow diagnostic is retained separately and is not counted
as another required cell. Required workflow root/subpath proof:
`evidence/P12/workflow-runs/20261023T173625.868739Z/report.json` and
`evidence/P12/workflow-runs/20261023T180526.184574Z/report.json`. Both use exact
original 35-second whole-case source and all original request/map/action limits.
The older full shared browser matrix remains historical.

Final scoped command: `GOMAXPROCS=2 python3 scripts/savedselection/regress.py
--resume evidence/P10/saved-selection-regressions/20261023T182600.314292Z/report.json`.
[evidence/P10/saved-selection-regressions/20261023T190252.285056Z/report.json](../../../evidence/P10/saved-selection-regressions/20261023T190252.285056Z/report.json)
passes all 12 required report slots; exact-current database/permission/control/
metadata/road/area/saved-native/workflow children are reused with recursive input,
artifact and native-binary checks. Fresh lifecycle and packaging gate time is
455.559 seconds (excluding prior successful children and diagnosis).
[evidence/P03/lifecycle-commands/20261023T190253.398575Z/report.json](../../../evidence/P03/lifecycle-commands/20261023T190253.398575Z/report.json)
passes all eight native cases with real documented CI; [evidence/P03/ci-runs/20261023T190438.876127Z/report.json](../../../evidence/P03/ci-runs/20261023T190438.876127Z/report.json)
passes all 178 top-level Go race methods, vet, integration compilation, nine
foundation tests, 54 HTTP observations, generated types/web build and contracts.
The measured CI commands total 210.851 seconds, including the unchanged
scanner's 106.617 seconds. [evidence/P03/repository-hygiene/20261023T190812.781666Z/report.json](../../../evidence/P03/repository-hygiene/20261023T190812.781666Z/report.json)
passes all five hygiene/build inventories. Nine runner tests also pass in the
baseline tooling receipt, including unchanged real descendant timeout cleanup.

The 210-second lifecycle outer timeout was shorter than the existing CI 240;
the outer allowance now derives 270 with bounded cleanup time. CI command/total
limits remain 120/240. CI reuses the existing process-group supervisor, retains
timeout output/code 124 in a failed report and starts no later gate after a
timeout. No application, Go fault-test, workflow, scanner or acceptance deadline
was increased. One unchanged 100ms routing-fault CI failure passed its unchanged
focused retry before the complete final CI. Every partial/failed CI remains
failed. The scanner's four-by-512 trial measured slower on the complete identical
11.2 GB candidate corpus; its source and test expansion were restored exactly.
Retained receipts bind all individual corpus hashes, failed measurement, trial
sources and restoration. No optimization or portable performance claim is made.

Canonical recording binds every first failure, screenshot/trace, nested CLI
refusal/interruption, partial output, focused retry and current accepted report.
Original sources/scenario outcomes/uploads/resources/releases remain unchanged.
Current [canonical recording receipt](../../../evidence/P10/live-enrichment-acceptance/20261023T192735.332842Z/receipt.json) passes with 84 required browser executions and 97 preserved predecessor versions;
plan/contracts/default-product refusal checks pass. Final proof: evidence/P10/live-enrichment-final-checks/20261023T193242.006339Z/report.json.
Next safe maps adapter is P10-W03 / OG19 live road-section metadata authoring and
separate publisher actions; generic area editor/value contracts and road domain
publication methods are reused. Product mounts/authenticated/full original/
source/India/operator/device/production acceptance remain open. No whole-unit
lessons file or new human resource is due.


### Recorder preparation refusal — 24 October 2026

The first section recording attempt prepared 41 predecessor versions, then
refused the changed recorder's own source because its self-input declaration
occurred after the comparison loop. No canonical write had started; every one
of the 151 baseline canonical manifest hashes is unchanged. The exact executing
source and failure/partial copies remain in
`evidence/P10/live-enrichment-acceptance/20261023T191151.051950Z/`.
The recorder now pins its own starting bytes before comparison and refuses drift
before publication. This follows existing runner self-input practice, preserves
the untested-input gate and adds no allowlist exception. No runtime/source/domain
assertion changed. Coverage review chooses actual complete recording and the
independent all-manifest/final audits for this bookkeeping correction, rather
than a test mirroring assignment order. CP-006 records the prevention rule.

The read-only early closure review also identified the changed finalizer before
another expensive predecessor audit. Its current syntax/input receipt is now an
explicit accepted tooling child, preserving every untested-input check. This
receipt claims syntax only: actual 60 default-route refusals, all-manifest,
preservation, contract and plan gates still run independently after recording.
The initial early-review failure and both tool source versions remain retained.

The second preparation completed predecessor audits but refused the final
manifest because selector matrices delegate start clocks to their child runs.
No canonical writes started; all 151 original hashes still match. Preserve the
source, actual command/failure and 97 prepared versions. Resolve the earliest
accepted root/subpath native start and validate UTC before the long audit, while
retaining the existing direct-route clock in non-section mode. No timestamp is
inferred from directory names. Actual complete recording and independent final
manifest audits remain required; the earlier runtime proof stays unchanged.


### Continuous curved review — first repository native result

`GOMAXPROCS=2 python3 scripts/roadtemplates/verify.py --transfer --curved-trace
--resume evidence/P10/road-selection-baseline/20261025T001509.940208Z/reuse.json`
starts the existing scoped composition. Its first [road child](../../../evidence/P10/road-runs/20261025T001612.953059Z/report.json)
passes all 27 inventories, the full road unit/race contract and actual database/
process restart. The wrapper measures the road stage at 45.317 seconds including
build/setup/cleanup. `NativeCurvedBindingCorrectionAndRecovery` takes 0.03 seconds
inside that inventory. Review dependency-injection and cancellation events retain
safe `road_metadata_review` classification and elapsed time in native stderr.
Native geometry uses explicit synthetic source/target aliases; no second native
engine build or operator graph upgrade is claimed. Existing template-retirement,
straight split/merge, receipt, SQL isolation and privacy assertions stay intact.
The 18-case shared transfer schema passes in 0.250 seconds; safe telemetry and
remaining scoped regressions are pending at this record point.


### Retained lifecycle observation and unchanged selective retry

The first [composition](../../../evidence/P10/road-curved-correction-verification/20261025T001612.552565Z/report.json)
retains a lifecycle failure after 128.535 seconds of scoped regression work.
Nine prerequisite/workflow reports reused exact current closures; safe telemetry
passes in 17.716 seconds. The [lifecycle attempt](../../../evidence/P03/lifecycle-commands/20261025T001716.817799Z/report.json)
passes six inventories, then the five-second fixture-waiter observation never sees
`maps-db` waiting on the advisory lock. Its canceled child spends about 3.45 seconds
on ownership/job checks before launching the database job. Poll commands also
take up to 2.5 seconds. The intended DB wait was not observed before the fixture
window ended; no road application assertion failed. The underlying timing cause
remains unconfirmed. Cancellation output and owner-checked cleanup are retained.

Retry the unchanged scoped wrapper with that failed report as resume input.
Only lifecycle/CI/packaging require runtime work; exact-current passing children
are reused. Existing fixture/advisory-lock, cancellation, resource and timing
budgets are unchanged. CP-009 applies to this distinction between an unavailable
intended fixture observation and product acceptance. All first-attempt and nested
command artifacts are hash-retained in the recording baseline.


### Verified current gates and exact reuse

The separately retained unchanged [retry](../../../evidence/P10/road-curved-correction-verification/20261025T002029.387793Z/report.json)
passes. It reuses the complete current road/restart, telemetry and 15-group
shared-area metadata reports. The [scoped regression composition](../../../evidence/P10/saved-selection-regressions/20261025T002029.789064Z/report.json)
finishes in 261.635 seconds. Nine current domain/workflow children, including the
four existing Chromium workflow checks across root/subpath, are reused after
full source/artifact/binary/child checks; they are not fresh browser executions.
The current lifecycle passes all eight inventories, including the original
controlled-wait/cancellation deadlines, and owns one fresh CI run. CI passes
180 top-level Go race methods, integration compilation, vet/modules, seven
foundation Python methods, 54 HTTP schema observations and typed client build/
contracts. All five packaging inventories pass. No application/test source or
lifecycle timing/resource contract changed for that retry. First failures and
the exact old-code reproduction remain separate and hash-retained.

The mandatory full original product/authenticated/source/India/operator/device/
production and whole-unit gates remain open; this slice adds no rendered review
journey or actual engine graph-upgrade acceptance. Next inspect oldest-page
restart recovery, wider native catalogue correction and public release wiring
against their exact owners/prerequisites. No human resource, paid provisioning,
active release or early lessons file is introduced. Disk capacity remains well
above the unchanged 5 GB fixture admission floor, so no cache/Docker cleanup is
needed for this completed slice.


The first canonical recorder refuses a noncurrent telemetry child before any
canonical write: a late prose clarification changed `TELEMETRY.md`, which is part
of that child's exact input closure. The redundant clarification was restored to
its tested bytes; the correction guide and this owner record already describe
the graph-review sink. All telemetry inputs match again, with no runtime rerun or
hash exemption. The refusal/failure record is retained separately. CP-006 applies:
inspect the complete closure before late documentation edits, not just Go/TS.


### Canonical recording after limit reset

The session limit interrupted the recorder after 42 staged predecessor
continuations, before any canonical writes. On resume, every canonical manifest
still matched the post-concurrency baseline, and the full tested source/artifact/
binary/child closure remained exact. The interrupted directory and its explicit
`interrupted.json` are preserved in the baseline's retained-attempt hash inventory.
No application or native/browser suite reran after the limit reset.

The current [canonical receipt](../../../evidence/P10/road-curved-correction-acceptance/20261025T003207.564551Z/receipt.json)
passes with 98 predecessor continuations. Each keeps prior exact proof/source
bytes, historical scenario scope and limitations; the current P10-W06 proof adds
only the bounded continuous curved correction scope. Shared tracker/execution
records mirror its input closure and retain original work/scenario status and
maps-first deferral. Earlier small-agent batch results and OG19/OG20 records are
preserved. Recording resumes with the same commands, assertions and source bytes.

```sh
python3 scripts/roadtemplates/record.py --transfer --curved-trace --baseline evidence/P10/road-selection-baseline/20261025T001509.940208Z --verification evidence/P10/road-curved-correction-verification/20261025T002029.387793Z/report.json
python3 scripts/roadtemplates/finalize.py --transfer --curved-trace --baseline evidence/P10/road-selection-baseline/20261025T001509.940208Z
```

Final integrity passes. No new human resource or early
unit lessons is due. About 35 GiB is free at this idle recording boundary; no
cleanup was required. The general original/product/authenticated/source/India/
operator/device/production and whole-unit gates remain open.


### Final integrity verified

The [first final integrity receipt](../../../evidence/P10/road-curved-correction-final-checks/20261025T003835.299999Z/report.json)
passes all 150 canonical proofs, 75 plan checks, original 16 contract cases,
execution input-closure consistency, repository guard and doctor. Original
sources/uploads/supplemental scope, work/scenario/dependency states, maps-first
priority and active resources/releases are preserved. No early OG19/OG22 lessons
file exists. After that actual pass, the final checklist and this state text were
updated, retaining the earlier exact documentation/state bytes under `evidence/P10/road-curved-correction-document-closeout/20261025T004156.408456Z`.
The final integrity command runs once more against the completed closeout text;
no native/browser or application regression is repeated. Its current receipt is
linked by `road_curved_correction_final_evidence` in execution state/checkpoint.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 20 to 19. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: General multi-catalogue/profile operator deployment, authenticated review/transfer/correction product journeys and complete original/source/device acceptance remain open. Bounded native enrichment, explicit map-section composition, correction/rebinding and oldest-page HTTP restart recovery are verified.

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

## 27 October 2026 — persisted exact enrichment scope

Read OG20/OG22 plan/checklist/validation and actual OG01 lessons; CP-001/002/006/018/023/025/033 apply. Existing matching tests do not prove published stored metadata is actually clipped, so append one distinct persistence/enrichment case after old pagination inventories. Reuse the same catalog/store/DB/actors and bounded page helper. Independently author exact partial/point half-open/reverse/carriageway results plus two conflicting source/validity documents. Run existing native/restart once after the archive runner; expected1–3minutes with unchanged125s/capped client. Do not repeat native graph builds or claim click/UI/repeated-occurrence/product/Java/source/India/full-unit acceptance. Exact preflight: `evidence/acceptance/session/20261027T053759.450866Z/road-scope-preflight.json`.


## 27 October next100 exact-current transfer/evidence reuse

CP-002/005/006/007/018/022/024/037: body-levelreviewfoundallP10T033assertionsalreadyinexistingnative13292326groups/restart: exactversionedtransfer/typedvalues/sources/context, same-keyidempotency, changed-bodyconflict, owner/approval/schemaforgeryrefusal, currentBgrant/revokedexport. Reusedexact-currentproofwithoutnewtests/rerun. P10T045actualphase/evidencereviewretains6failednativeattempts, unfinishedP10unitstates/noearlylessons andfixturelimitations; fullhistory133156355proofsandfreshvalidate_executionpassedbeforeaudit. Noactualroad/source/Java/operator/wholeunit/productioncompletion. Evidence/acceptance/session/20261027T093122.960964Z/wave-08-reuse-preflight.json.

## Grouped saved-path/enrichment continuation — 27 October 2026

Execution in progress. Mandatory existing-coverage/reuse/runtime preflight is `evidence/acceptance/session/20261027T093122.960964Z/wave-09-preflight.json`. Extend existing native groups and reuse selective actual browser disconnect/alternative/ordered-stop journeys across supported profiles and root/subpath. Exact current Go closure and unchanged075945 archive are pinned; no Java/source/operator or whole-unit gate closes. CP-001/002/005/006/013/014/018/019/021/022/023/024 apply. New distinct-edge enrichment adopts5s,262144responsebytes,32MiB per-request Go allocation budget under existing256MiB fixture cgroup; compare one and128-edge query counts without recording SQL/args. Existing repeated-traversal and cancellation assertions remain. Expected combined native/browser time~10minutes; native road~2minutes.

Grouped continuation verified: native directions parent `evidence/P09/directions-runs/20261027T140311.283349Z/report.json`, sourceclosurecomposition `evidence/P10/saved-edit-native-matrix/20261027T140310.613497Z/report.json`, normalizedprojectrelativeproof `evidence/acceptance/session/20261027T093122.960964Z/saved-group-current-report.json`.40selectivebrowsercells passed with0failures;46capturednative/browsercreations, everymetadata/path/notesnapshot andevent/receipt/path/annotationcountrecovered afteractualDBandprocessrestart. Actualnativewhole-note A/B/shared-edge subset andchangedstops+bicyclepoint/segmenthistorypassed. Actualreferencedroadarchive/revokepreservesindependentcanonicalmetadata; descriptiveavoid/cost/closed/contractormutationdidnotchangetwonativealternatives. Roadenrichment26groups/restart passed `evidence/P10/road-runs/20261027T140133.433092Z/report.json`:128distinctedges,22records,pages20+2,3SQLcallsfor1/128edges,58.854ms,229169responsebytes,26791544Goallocationbytes,within5s/262144/32MiB,actual100mscancellation/recovery. Canonicalprocedure receipts P10-T012/013/028/030/031/032/034/035; no wholeunit/Java/source/productiongate closes.


### Remaining-item wave result — 28 October2026
Directions191914 uses exact verified retained native graph bytes and passes all90 legality prerequisites, native selection/isolation and restart. A real private spatial area/metadata record overlaps native public-road routes; owner reads succeed while anonymous/B deny. Fresh native route paths/metrics/narratives/context remain identical except fresh timestamps/staging token; exact road enrichment contains no area ID/record/private values. First191525 stopped before fixture execution because --reuse-graph received a report path instead of its documented owned g4 directory; failed evidence remains.


## Private projection preintegration implementation — 3 November 2026

Inspection pages refresh permitted content after withdrawal and clear on unavailable current authority.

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
