# P12-W05 — client accessibility and compatibility

Status: maps engineering verified (22 October 2026). Full work-package and
all six original scenario completions remain open; English is the current scope.

The owning plan/checklist/validation, exact P12-W01 prerequisite proof and its
actual retained implementation observations were read, together with the shared
architecture, testing, maps-first and recovery rules and the completed OG01
lessons. P12-W01 is a verified maps slice, not full product acceptance. No completed
OG24 whole-unit lessons file exists. Exact pre-edit sources and execution state
are in `evidence/P12/compatibility-baseline/20261022T041512.694563Z/`.

## Implemented scope

The configured workspace has focusable map/tools/detail regions and shortcut
links, canvas keyboard instructions, visible focus and larger controls. A
native MapLibre container ResizeObserver follows layout/DPR/orientation changes
and releases its observer with the exact renderer instance. Real context loss suppresses a
ready state; restore/retry retains route/search/form state. The area renderer
has a separate retry that retains draft/canonical values and keeps its dialog
open. Unsupported graphics has text feedback and recoverable data forms.

One-shot location fixes require finite WGS84 positions, 0–1000 m uncertainty and
receipt age from -5 s through 30 s inclusive. Text declares uncertainty and age at
receipt. Clear location and supported permission revocation remove markers and
fence callbacks. Sharing/persistence remains paused after an accepted fix to
protect its former map centre. No watchPosition is used. See the developer
contract for exact behaviour and reusable commands.

`make compatibility-test` runs the retained pure boundary/TypeScript checks and
both base paths through the existing owned workflow harness. Public
search/postal/directions transport replay is explicit and hash-attributed; the
route replay checks the complete native request pins before delivery. Private
area operations use actual isolated Go/PostGIS stores with fixed principals.
Platform permission/geolocation/WebGL faults do not inject application state.

## Observed first attempts

- The first pinned Chromium launch failed with macOS sandbox EPERM. Its trace
  and raw launch diagnostics remain separate from the permitted retry.
- One existing five-second native area-abuse HTTP test timed out. Its complete
  failing inventory remains retained; a subsequent unchanged Go inventory
  passed. No service code, timeout or assertion was changed for this event.
- The first rendered keyboard attempt used an ambiguous partial accessible-name
  selector. It now uses an exact label. Review also found and corrected a new
  duplicate map-region ID before acceptance.
- The corrected selective Chromium run passes 11/11, including actual extension
  loss/restore, unsupported-graphics save/retry, keyboard canonical save/export,
  resize/DPR, location faults, forced colours/reduced motion and enlarged CSS
  layout. It is a selective inventory, not the full current matrix. The added
  pending-route-during-context-loss barrier is being verified in the full run.

## Remaining acceptance

The full current browser/regression composition passes. Final integrity is
recorded by scripts/compatibility/finalize.py and referenced by execution state. Physical Android/iOS touch/GPU/frame-time, assistive-technology,
independent-origin full real-service/product ACL journeys, source/India/operator
and production acceptance remain open. English-only source/corpus/language
restrictions remain parked. The adjacent human responsibility files record the
missing device evidence separately from admission. No immediate upload is needed
for engineering. Original scenarios/sources, releases/resources and failed
attempts are preserved. No whole-unit lessons file is due.

## Shared pitfalls applied on resume

Read `docs/development/COMMON-PITFALLS.md` after the updated user instructions.
Applicable rules: CP-001/CP-002 (inclusive age/uncertainty boundaries and independent
retained native/canonical oracles), CP-005 (inert source snapshots), CP-006 (complete
runner/build/test dependency closure and exact previous proof bytes), CP-007
(responsibility references then document/coverage/validation order), CP-008
(complete bounded inventories) and CP-009 (launch/process permissions and app
shutdown stay separate from product results). Linked OG01/OG18 observations,
relocation/tracking evidence and current recorder/validator/runner sources were
inspected. CP-010 below records this unit's new selector/DOM-identity finding.

The full-matrix attempt at `compatibility-matrix/20261022T042741.201856Z` stopped
in the owned process supervisor test with macOS process-group EPERM. No browser
cell ran. The next attempt was interrupted by the user's necessary desktop app
shutdown. Its child reports cancellation, and the matrix's original running bytes
are retained in `evidence/P12/compatibility-resume/20261022T043559.795328Z/`.
The exact labelled fixture project has no remaining containers or volumes; its
missing volume had never been created, so no cleanup deletion was needed. A new
full matrix is separate from both unsuccessful attempts.

The serial regression driver was initially invoked with an incorrect report
pathname; no regression child ran. Its original waiting bytes and driver source
are retained in `evidence/P12/compatibility-validation/20261022T043805.660820Z/`.
The driver now records missing/invalid input paths as failed reports, and the
verified actual matrix path is used on subsequent invocations.

The fresh root matrix passed all eleven Chromium cells, including the pending
route-completion barrier, then stopped on Firefox keyboard traversal. The helper
assumed forward Tab would wrap from the page's final feature control through the
browser chrome. Firefox retained focus at the page boundary. It now chooses
standard Shift+Tab for an earlier DOM target; it does not inject focus or app
state. Full semantic assertions remain unchanged. Exact prior test bytes are in
`evidence/P12/compatibility-focus-adjustment/20261022T043928.925124Z/`, and a
selective full Firefox inventory is under verification before the matrix retry.

The corrected helper passed all eleven focused Firefox cases. The next fresh
root matrix passed 22 Chromium/Firefox cells before default macOS WebKit Tab
skipped links and buttons. The existing `tests/e2e/savedareas/acceptance.spec.ts`
already documents and implements native Option/Alt+Tab for all WebKit controls.
The compatibility helper now reuses that convention with reverse traversal when
needed. Its prior bytes are retained in
`evidence/P12/compatibility-focus-adjustment/20261022T044625.954507Z/`.
No browser preference, application focus/state, or semantic assertion was changed.
This was a missed existing-helper convention; the focused WebKit inventory is
under verification. Existing directions tests already cover selected route
identity through viewport rotation/resize, and are part of the affected rerun.

## Coordinate initialization race — CP-011

The next root matrix passed all 33 desktop cells, then the Android-emulated
keyboard journey reached enabled imported-area vertex controls while the initial
latitude was empty. The trace shows longitude `181` entered, followed by the
submit response “Enter longitude and latitude”; the later initialization reset
longitude/latitude to `77.6`/`12.974`. This is application state ordering, distinct
from the earlier keyboard-driver conventions.

The exact previous AreaStudio source/diff are retained in
`evidence/P12/compatibility-coordinate-initialization/20261022T045517.985802Z/`.
Vertex controls now require a selected ring; a layout effect initializes its
coordinate text before the next paint/input. The original test and assertions
remain unchanged. Focused Android and current unit checks are under verification,
then the full current matrix and affected regressions must pass. CP-011 is added
to the rolling index now; no whole-unit lessons file is created.

The unchanged Android keyboard case passes with the coordinate initialization
fix; all first ten Android tests passed. The last enlarged-layout case failed
only in the routine after-use full-page screenshot at its existing six-second
budget. Exact test bytes/diff are retained in
`evidence/P12/compatibility-capture-adjustment/20261022T050027.744566Z/`.
Routine and focused forced-colour captures now use bounded viewports; the
specific resized-dialog capture and all semantic assertions remain unchanged.
Playwright failure screenshots/traces/videos and console/network diagnostics
remain enabled. CP-008 is updated with this recurrence; a fresh complete matrix
is required after the capture adjustment. No failed test is relabelled passed.

The root inventory at
`evidence/P12/compatibility-browser/20261022T050050.520010Z/report.json`
passes all 55 cells. The same matrix's subpath inventory at
`evidence/P12/compatibility-browser/20261022T050609.617520Z/report.json`
passes 33 desktop cells, then times out in the Android-emulated keyboard journey
near the save step at its 65-second whole-test budget. Its trace records slow
map readiness and keyboard traversal; the routine teardown screenshot also
times out. Root's equivalent Android journey took 19 seconds. This is a retained
failure, with no inferred product cause or acceptance. A focused unchanged
keyboard retry is separate from the failed matrix.

Visual review also found that the immediate post-style screenshot did not prove
a settled visible polygon. The observation was corrected before acceptance.
`evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/`
retains the exact prior test and client source. A new raster oracle requires
visible canonical teal line pixels before style switching, and both those pixels
and the dark background afterward. This diagnoses rendering through actual
canvas screenshots before deciding whether an application fix is needed.
The regression driver was cancelled while still waiting, before any child ran,
to resolve this proof gap; that cancellation remains retained.

## Deferred overlay reconciliation — CP-012

The focused subpath run at
`evidence/P12/compatibility-browser/20261022T051710.780833Z/report.json`
passes both unchanged keyboard journeys and the desktop raster case. Android's
raster predicate observes zero canonical teal line pixels for its entire
15-second budget before any style switch. The inspected failure screenshot
shows the basemap but no polygon. Draft values remain intact.

`refresh()` previously skipped all TerraDraw/canonical updates when the style
was temporarily loading, with no later retry. It now keeps the latest redraw
pending and reconciles once at idle; it does not reset unfinished drawing on
that deferred path. Repair previews have their own style/idle readiness listener
and survive a renderer recreation. Successful reconciliation clears its pending
flag to avoid a redraw/idle feedback loop. The exact failed source and diff are
in the diagnostic folder above. The same raster predicate is retained, with
additional positive pixel checks after real context restoration and area retry.
Current TypeScript/location checks pass; focused browser verification is running
before a new full matrix. CP-012 is added to the shared index.

The reconciliation-only retry at
`evidence/P12/compatibility-browser/20261022T052101.377909Z/report.json`
passes the desktop resize/style raster case and every recovery raster/data
assertion, but its final audit catches `Cannot read properties of undefined
(reading 'setData')` during real context loss. The retained trace points to the
pinned TerraDraw adapter's queued render, after MapLibre has destroyed its style.
The exact intermediate source/diff is preserved beside the original source.
The canvas capture-phase loss handler now stops/unregisters the drawing adapter
before MapLibre's target-phase source removal. The restored idle handler restarts
the adapter and reconciles the latest draft. Renderer cleanup removes the exact
capture listener. The no-pageerror assertion and raster predicates remain
unchanged for the next focused attempt; CP-012 includes this recovery finding.

The capture-phase retry at
`evidence/P12/compatibility-browser/20261022T052346.432715Z/report.json`
has no pageerror, but the teal-only recovery predicate fails. Inspection shows
a visibly restored polygon with the editor's blue outline above the canonical
overlay. The pinned TerraDraw default is `#3f97e0`; the raster has 3396 pixels of
that exact colour, while the original absent-polygon raster has none. The
recovery predicate now accepts visible teal canonical or blue editor outlines.
The original resize/style predicate remains unchanged. This is an overly narrow
test oracle, not another invisible-polygon finding. Prior test bytes and the
exact adjustment remain in the diagnostic folder. CP-002 applies to this review.

A subsequent focused attempt at
`evidence/P12/compatibility-browser/20261022T052624.367544Z/report.json`
stops at the first element screenshot's six-second stable-layout budget.
Raster/review captures now use CSS-pixel scale with animations disabled; exact
prior test bytes/diff remain retained. Actual canvas backing-store DPR checks,
geometry/data predicates and deadlines remain unchanged. This capture adjustment
does not supply a functional pass; focused verification must run again. CP-008
records the capture-cost recurrence.

CSS-scale capture passes both desktop cases, but Android still reaches a stable-
layout screenshot timeout at
`evidence/P12/compatibility-browser/20261022T052913.879213Z/report.json`.
The next focused Android run, with requested viewport and both canvas dimensions
recorded, passes the resize/style pixel case at
`evidence/P12/compatibility-browser/20261022T053240.966121Z/report.json`.
Its samples reveal that the old CSS canvas dimensions and old backing-store
dimensions can agree even after the requested viewport changes. The full matrix
therefore also compares both canvas dimensions against the actual map container;
it no longer treats canvas self-consistency as proof of a completed resize.
This strengthens the resize oracle (CP-002); it does not erase either timeout.
The current full root/subpath attempt is
`evidence/P12/compatibility-matrix/20261022T053353.716399Z/report.json`.

That matrix passes all 55 root cells and 43 subpath cells, then the enlarged
Android case has no visible-feature list. Its snapshot reports “View changed”
and a ready map; current Workspace clears selection/list state on `movestart`.
This case resized and applied CSS zoom without awaiting the pending container
resize. It now waits for backing dimensions against the unscaled client
container and then current ready status before clicking Browse visible features.
The focused subpath case passes at
`evidence/P12/compatibility-browser/20261022T054954.440720Z/report.json`
with the original list assertion and deadline. Exact before/diff remain in the
diagnostic folder. The failed matrix and regression driver's dependency failure
are retained; no regression child ran. A new full matrix at
`evidence/P12/compatibility-matrix/20261022T055110.813706Z/report.json`
is under verification after this readiness-only test change.

## Current compatibility result

The complete current matrix passes **110/110**, with zero skipped, unexpected or
flaky cases, at
`evidence/P12/compatibility-matrix/20261022T055110.813706Z/report.json`.
Root native/browser reports are `compatibility-runs/20261022T055110.951189Z`
and `compatibility-browser/20261022T055145.555732Z`; subpath reports are
`compatibility-runs/20261022T055704.820522Z` and
`compatibility-browser/20261022T055739.417632Z` (each has `report.json`).
Current TypeScript/location checks pass at
`evidence/P12/compatibility-unit/20261022T052312.793059Z/report.json`.
Four exact current rasters are reviewed at
`evidence/P12/compatibility-visual-review/20261022T055826.650076Z/report.json`:
the dark-map polygon is visibly restored, enlarged controls/focus are readable,
and WebKit's retained green palette under requested forced colours is explicitly
not treated as uniform OS high-contrast support. The regression driver at
`evidence/P12/compatibility-validation/20261022T055121.373032Z/report.json`
is running both workflows and affected native/browser gates serially. Final
canonical proof/plan/execution integrity remains pending; the slice is not yet
marked verified and no next work package has started.

## Predecessor tile-restoration regression — CP-013

The current compatibility matrix passed 110 cells, but the following unchanged
workflow matrix stopped after two passes at selected public tile restoration:
`evidence/P12/workflow-browser/20261022T060239.734404Z/report.json`.
The inspector says “View changed” after style recreation. Current pinned
MapLibre source already owns a throttled container ResizeObserver with an
initial-dimension guard and cleanup on removal. The added observer unconditionally
called `resize()` on its initial notification; `resize()` emits `movestart`
even when dimensions are unchanged, and the workspace correctly clears the
previous view's tile state on that event. This was a missed existing dependency
capability, exposed by the predecessor suite rather than the new inventory.

The duplicate helper is removed; both renderers explicitly keep native
`trackResize:true`. Exact prior helper/client/recorder bytes, pinned library
source and the failed workflow are retained at
`evidence/P12/compatibility-resize-regression/20261022T060542.922219Z/`.
Current unit/TypeScript checks pass at
`evidence/P12/compatibility-unit/20261022T060543.130196Z/report.json`.
The unchanged failed workflow is being checked before rerunning the current
complete compatibility/workflow/regression composition. The earlier 110 passes
remain historical evidence of that source version, not current acceptance.
CP-013 is added to the shared index; no whole-unit lessons file is created.

The same unchanged Chromium tile-restoration case passes at
`evidence/P12/workflow-browser/20261022T060641.580360Z/report.json`.
After the native-observer correction, a fresh complete compatibility matrix
passes **110/110** with no skips/flaky cases at
`evidence/P12/compatibility-matrix/20261022T072545.008545Z/report.json`.
The refreshed four-raster review is
`evidence/P12/compatibility-visual-review/20261022T073125.788325Z/report.json`.
The new driver at
`evidence/P12/compatibility-validation/20261022T072610.088117Z/report.json`
has started full root/subpath workflows and required affected regressions.
These current proofs supersede the earlier source version only for their stated
scope; the earlier passing and failed bytes remain retained.

## Granted-location platform fixture — CP-001 / CP-009

Both current compatibility matrices (110 cells) and workflow matrices (70 cells)
pass after the observer correction. Fresh saved-route and area-revision native
regressions also pass. The map regression at
`evidence/P06/map-runs/20261022T074649.293820Z/report.json`
passes 16 cells before Firefox's legacy granted-location mock is rejected as
stale. An observation-only retry at
`evidence/P06/map-runs/20261022T075017.879704Z/report.json`
captures raw timestamp `1792741828582`, page receipt `1792655429961` and accuracy
0 m. The synthetic fix is 86,398,621 ms ahead of the page clock, beyond the
declared five-second future tolerance. The application rejection is correct;
the timestamp discrepancy's cause is unconfirmed.

Exact original/instrumented test bytes and diffs remain at
`evidence/P12/compatibility-location-platform/20261022T075015.264400Z/`.
The granted-fix fixture now supplies an explicit receipt timestamp after the
actual isolated browser permission/coordinate override responds. It logs the
raw timestamp separately and keeps the no-pre-action request, accepted marker
and no-sharing assertions. No application age/accuracy rule or independent
stale/future fault assertion is weakened. This is synthetic platform injection,
not a native device clock/sensor acceptance claim. A focused Firefox rerun is
under verification; the changed shared-test input then requires a fresh current
matrix/workflow/regression composition. Passing native reports may be reused
only with exact-current inputs/artifacts; the failed attempts remain retained.

The focused Firefox fixture case passes at
`evidence/P06/map-runs/20261022T075138.742119Z/report.json`.
Both complete map inventories then pass 120/120 at
`evidence/P12/workflow-regressions/20261022T075256.992698Z/report.json`;
saved-route and area native proofs are reused only after current hash checks.
The fresh shared-input compatibility matrix passes 110/110 at
`evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json`,
and the refreshed full workflows pass 70/70 at
`evidence/P12/workflow-matrix/20261022T082158.563424Z/report.json`.

## Interrupted postal regression and reconciliation — CP-009

Later owner PIDs 70688/83732 and their browser processes were absent, their
reports still said running, and the local Docker socket was absent. No process
termination cause or postal acceptance is inferred. Original running report
bytes, the partial postal/native/browser artifacts and exact reconciliation
commands are retained at
`evidence/P12/compatibility-resume/20261022T093225.166108Z/report.json`.
The two wrapper reports and partial postal reports are marked cancelled,
separately from every completed pass. Docker Desktop was restarted; only
containers/database volumes bearing the exact interrupted postal/browser run
labels were removed. No unrelated resource was deleted.

The resumed driver at
`evidence/P12/compatibility-validation/20261022T093346.489280Z/report.json`
reuses the exact-current compatibility/workflow/native/map results and reruns
the incomplete postal gate before continuing the remaining checks. No completed
browser cell is manually repeated for the interruption.

## Directions response-capture timing — CP-014 / CP-006

Both fresh postal inventories pass 80/80. The root search inventory passes
40/40, then the directions stop-reordering case fails after one prior case:
`evidence/P09/directions-browser/20261022T094839.352339Z/report.json`.
The second native response is HTTP 200 and the rendered UI is ready, but
Chromium emits `ERR_ABORTED` and the recorder receives a protocol “No data found”
body-read error. No pageerror occurs. The same unchanged focused case passes
at both root and subpath in
`evidence/P09/directions-runs/20261022T095035.897706Z/report.json`, reusing only
the exact sealed tiny graph. This is an intermittent capture failure, not an
inferred product route failure.

The response handler still awaited `allHeaders()` before beginning JSON
retrieval. It now starts the body promise immediately and reads headers
concurrently. Route/order/geometry/credential assertions, timeouts and visible
capture failures remain unchanged. No application or native engine code changes.
Exact source/diff and first failures remain at
`evidence/P12/compatibility-directions-capture/20261022T095037.277208Z/`.
The initial unit baseline did not contain this directions test; a preflight
KeyError caught that assumption before canonical mutations. Its independent
pre-edit diagnostic snapshot matches the failed browser's declared input and
all 11 existing canonical closures naming it. The recorder uses that explicit
supplemental before-source and leaves the initial baseline unchanged (CP-006).

The driver at
`evidence/P12/compatibility-validation/20261022T095322.258784Z/report.json`
is rerunning the full search/directions gate and remaining checks, with exact
reuse of all completed compatibility/workflow/native/map/postal proof. The
actual produced driver path must be verified before final recording. CP-014 is
added to the shared index; this does not claim universal recorder reliability.


### Capture recurrence and browser stream observation

The immediate protocol-read version passes six root Chromium cases before the
bicycle-direction response is HTTP 200/ready but unavailable through the
protocol body API. First failure:
`evidence/P09/directions-browser/20261022T095757.507122Z/report.json`.
The pinned Playwright implementation waits for its finished promise before
`Network.getResponseBody`; an earlier API call does not read streaming bytes
earlier. Exact previous test/application bytes, pinned reader and diff remain at
`evidence/P12/compatibility-directions-capture/20261022T100035.252897Z/`.

The test now observes a clone of the current browser fetch response and returns
the original response unchanged. It does not replace/refetch/replay a response
or change application state. Protocol header observation keeps credential checks;
missing observed bodies, native cancellation, route order/geometry and all
original rendered assertions remain gates. Selective Chromium verification runs
before a new complete search/directions composition.

A manually transcribed graph timestamp was wrong, producing only a pre-browser
FileNotFoundError at
`evidence/P09/directions-runs/20261022T100113.142248Z/report.json` (CP-006).
The corrected command uses the exact path from the retained native verify argv:
`.tools/P09/directions/20261022T095443.304169Z/g4`. The failed invocation remains
retained and is not counted as application verification.

The cloned-response observer passes the complete Chromium directions selection
at root/subpath, 16/16, including native cancellation and malformed/stale recovery:
`evidence/P09/directions-runs/20261022T100130.298209Z/report.json`.
The complete five-project search/directions inventory and remaining integration
gates are now rerunning through the exact-current resume driver.


## Search action timeout — CP-008 / CP-009

The subsequent full gate stops after 29 search passes at
`evidence/P11/search-browser/20261022T100605.665073Z/report.json`.
The Android-emulated stale/malformed-details case times out after 6000 ms waiting
for the Search button to be visible/enabled/stable. Trace/network evidence shows
no search request was dispatched and no pageerror/console error. Earlier exact
application-source full root search attempts passed; that does not erase this
failure or establish its cause.

Host load averages were 17.50/17.79/14.01, with 6161 free 16 KiB pages and
326738 occupied compressor pages. A read-only executable-path inventory after
cleanup found no process under the repository or pinned browser directory; no
process was stopped. The aggregate observation and original failure pointer are
retained at
`evidence/P12/compatibility-host-pressure/20261022T101353.902502Z/report.json`.
Host pressure is a possible contributor, not an established cause. The unchanged
failed Android journey is selectively rerun at both URL bases before resuming
the incomplete full gate. No action/test/application deadline is increased and
no pointer action or semantic assertion is removed.

The unchanged failed Android case passes at root and subpath in
`evidence/P11/ui-runs/20261022T101339.374597Z/report.json`.
These two selective passes do not replace the incomplete full inventory; the
full exact-current driver is resumed with all completed earlier gates reused.


## Current full regression results after recorder correction

The full search/directions gate passes at
`evidence/P11/ui-runs/20261022T101743.329410Z/report.json`: 80 search and 80
directions cells at root/subpath, five pinned projects, no skipped/flaky cases.
Native cancellation, route order/geometry and account-cookie omission remain
asserted. This verifies the current clone observer in the bounded fixture;
it does not certify all browser protocol/body behavior.

Root and subpath editor inventories also pass, 100/100. The running parent
`evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json`
retains their exact child paths; saved-area, metadata and final gates are pending.
The user's testing guidance is reflected in CLIENT-COMPATIBILITY.md: focused
checks first, then affected suites/closeout gates, with exact-current reuse.
Unrelated test-file hash globs are a harness limitation, not a reason to run
every product suite after each change. This broad composition closes the actual
shared Workspace/AreaStudio changes, not each diagnostic test edit separately.


## Recorder preservation preflight — CP-006

All 16 current regression gates pass, including CI/lifecycle/packaging, and the
complete browser composition totals 920 cells. Before any canonical mutation,
the recorder rejects a full scenario-dictionary comparison. Five P02 scenario
rows gained only `input_sha256` at the earlier 04:37 state timestamp; each value
matches its existing canonical manifest and every other field/outcome is exact.
The initial baseline is retained unchanged. Exact state/source and the failed
preflight are saved under `evidence/P12/compatibility-record-preflight/`.

The preservation check now permits only an absent-to-present input hash field
that exactly matches the current canonical manifest. It still compares the
complete original row for every other field, rejects inventory/outcome changes
and separately requires unchanged active releases/resources. This bookkeeping
correction needs only evidence-composition/integrity checks; no browser or
application input changed and no product test rerun is required.

The next recorder preflight catches two parent-relative artifact names in the
historical resume report. Their resolved bytes/hashes are exact; canonical
evidence requires normalized project-relative names. The recorder now resolves
and bounds historical artifact paths before composition, retaining original
reports unchanged. Both preflight failures occur before canonical mutation and
remain under `evidence/P12/compatibility-record-preflight/` (CP-006).


## Verified maps engineering closeout

Canonical proof: `evidence/P12/P12-W05/manifest.json`.
Receipt: `evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json`.
The composition verifies all 920 browser cells, all 16 required regression gates,
current unit/TypeScript checks and four reviewed rasters. No skips/flaky cells are
counted. Eighty-seven predecessor proofs are versioned with exact source/artifact
history; five older scenario rows retain their verified additive input hashes.
Original scenario outcomes, active resources/releases and source documents are
preserved. The preflight failures were before canonical mutation and needed
only composer/integrity verification, not product test reruns.

The final command is `python3 scripts/compatibility/finalize.py --baseline
evidence/P12/compatibility-baseline/20261022T041512.694563Z`. It checks coverage,
plan, contracts/tests, execution, repository policy, doctor and all current
canonical proof hashes. Its produced report is referenced by
`execution/STATE.json` / `CHECKPOINT.json` as `compatibility_final_evidence`.

Full original/device/assistive/authenticated product/source/India/operator and
production acceptance remain open. No whole-unit lessons file is created.
Next safe work is P13-W01 / OG07 with P04-W05/P10-W01 maps prerequisites;
P13-W01 is planned/not started. Further language/source/corpus and identity/session
work stay deferred. No immediate new human upload is required for maps engineering.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J54/J55/J62: latitude/nonfinite platform fixes and geographic endpoints extend the existing location test; existing one-shot consent/tab-memory/sharing-pause/manual-fallback guide already covers J62 and is unchanged.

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

## Physical Safari versus browser device mode — 26 October 2026

User asked whether mobile/tablet browser mode can cover device work. It covers
responsive layout, emulated touch controls and many repeatable interactions;
existing Pixel and WebKit iPhone profiles are reused with a tablet profile on the
same regional journey. It does not establish real Safari memory/compositing,
physical gestures, actual GPS permissions/fixes or VoiceOver. A real-device check
is reserved for those distinct risks and the exact deployed build, not wholesale
manual repetition of the automated suite. Public regional preview cannot accept
unmounted/deferred protected/area/identity journeys.

Agents prepare an explicit HTTPS phone URL, exact build/source identities and
PHONE-TESTING.md. Users open it in Safari; an optional Home Screen shortcut does
not make it a native App Store build. Mac loopback URLs are not phone-reachable.
Quick Tunnel is temporary public development access, not production/source
admission. Physical-device evidence remains missing until actual observations
are supplied and validated; current emulated proof retains its own scope.


## Verified regional location correction — 26 October 2026

An accepted one-shot fix is checked against the configured regional bounds before
creating a marker or moving the camera. Outside coverage, the UI gives an explicit
message and retains browsing; sharing stays paused. Inside coverage, the map is
focused/brought into view and its actual marker is visible. No user location was
collected. All original acceptance checkboxes and external gates remain unchanged.

Five current local browser profiles pass across two selective receipts:
`evidence/P13/phone-preview-checks/20261026T170248.095446Z/report.json` and
`evidence/P13/phone-preview-checks/20261026T170406.097653Z/report.json`.
Actual HTTPS iPhone emulation passes at `evidence/P13/phone-preview-checks/20261026T165923.457174Z/report.json`.
The full local Firefox regional map/search/routing journey, including exact pins,
bytes and recovery, passes at `evidence/P13/phone-preview-checks/20261026T170041.577057Z/report.json`.
Strict browser build, existing location model and contracts-check pass. Earlier
startup, recorder and pointer/idle timing failures are retained separately.
Source snapshots, runtime restoration and final receipt: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.
This is scoped browser engineering; physical Safari/GPS/VoiceOver, national/source,
private identity, operator, full original scenarios and production remain open.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 16 to 12. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Actual Android/iPhone/Safari/GPS, touch and assistive-technology observations and the deferred private/area product journeys remain open. Desktop and emulated public-map/location checks do not complete physical-device acceptance.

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

## 27 October 2026 — P12-T026 complete location variant review

Reuse all 35 location consent/fault/manual-continuation observations from `evidence/P06/map-runs/20261027T041452.419328Z/report.json` only after checking all 92 current input hashes. Run the six existing compatibility location/revocation cases in five desktop/mobile browser profiles (30 expected) to add stale/future/inaccurate/invalid, accepted uncertainty/age, delayed clear and revocation evidence. No new tests or application code; root-only selection because no hosting-path behavior changed. Expected 2–4 minutes, capped native asset fixture and one browser worker. CP-001/002/006/009/018/023/033/039 apply. Receipt/preflight: `evidence/acceptance/session/20261027T053759.450866Z/location-completion-preflight.json`. Hardware/sensor checks remain in the separate final checklist.

## 27 October 2026 — public controls and unavailable capability review

Inspect/reuse the existing two public coordinate/view-link journeys and model/native-asset prerequisites. Extend only missing rendered malformed URL variants, known-centre coordinate oracle, latitude scale and style persistence. Ten expected cases across five profiles at root; expected 2–4 minutes, one worker. CP-001/002/006/009/018/023/033 apply. `evidence/acceptance/session/20261027T053759.450866Z/public-controls-preflight.json` records per-row scope. Terrain/imagery/Java/private/whole-unit gates remain; no lessons file is due.

## 27 October 2026 — keyboard and acknowledged graphics recovery

Read owner plan/checklist/validation, exact OG24 prerequisite scope, OG01 lessons and shared CP-002/006/010/012/014/018/023/033. Reuse existing keyboard/PIN/route/area metadata/export/focus and real WebGL context/unsupported-GPU tests. Extend the same context-loss case with acknowledged revision1 and exact canonical geometry reload after restoration; original route-delay, draft/pixels, single-canvas/control assertions remain. Select15 executions in five pinned profiles at root, expected 2–4 minutes with one native fixture/one worker and unchanged budgets. The routing platform response is an explicitly retained native capture, not new engine proof; actual owned PostGIS area save remains live. `evidence/acceptance/session/20261027T053759.450866Z/compatibility-completion-preflight.json` records reuse. Current Java/private-ACL/product, real GPU/assistive devices and full-unit acceptance stay separate.

First current compatibility run `evidence/P12/compatibility-runs/20261027T075415.608128Z/report.json` failed before PIN selection: the compatibility flag alone did not enable its documented workflow replay composition, returning search404. Earlier location-only checks did not exercise search. Make compatibility imply the existing workflow fixture (same explicit public replay, actual private store and two workflow-native assertions); preserve the missing-composition failure and test unchanged keyboard path. This changes only fixture composition, not application search or credentials.


## Non-Java browser delivery preflight — 1 November 2026

Selected original P12-T025/P14-T014, complete immutable criteria and exact dependency edges in execution/CURRENT-BATCH.json. Physical variants follow amendment16; native PostGIS editor and explicit retained public transport replay do not replace Java authority or actual India admission. Read owner plan/checklist/validation, OG24 prerequisite scope, OG01 observed lessons, shared automation/telemetry and CP-001/002/006/007/010/012/013/014/018/023/033/038/042. Existing compatibility high-DPR/orientation test covers draft retention and backing dimensions, but lacks selected route, actual pan/pinch/draw and independent after-resize coordinate oracles. Extend that existing case; reuse shared area screen-coordinate helpers. New distinct browser-performance case belongs to the same fixture but owns cold/warm navigation, exact network/CPU profile, request timings, long tasks and adopted p75=3000ms/p95=5000ms comparisons, not another correctness journey. Freeze bounds before execution; retain numerical misses without inflating budgets. Run selected root/subpath Chromium performance serially; compatibility only affected supported profiles. Expected2–6minutes/base including setup; one shared CI after final changes, exact unchanged child evidence reuse only. No rated/soak, physical hardware, source or whole-unit claim. Evidence: evidence/acceptance/non-java-browser/20261101T094107.391428Z. Initial batch digest-format refusal is retained; corrected using the existing canonical procedure_hash helper without changing criteria or status.

Browser baseline retained at evidence/P12/workflow-runs/20261101T094853.743212Z/report.json and child workflow-browser/20261101T094922.027497Z/report.json:16samples/6journeys, coldp75/p95=7740.1/11185.9ms, warmp75/p95=8563/10979.7ms; adopted3000/5000msnotmet. Measurement assertions pass; performance procedure remainsunfinished. Current source verifies17assetsserially before renderer creation; observed browser requests include the same glyph/font resources again after renderer start. Before tuning, inspect existing assets missingglyph/sprite/font rendered tests and verifyAssets source. Extend at model layer only for new bounded two-worker fetch scheduling, cancellation/settlement and exact17hash/MIME/size/path safeguards; existing rendered asset faults remain regressions. Preserve each1MiBresponse bound and20swholeverification deadline; at most2simultaneous verified buffers (2MiB), no verification cache or skipped assets. Added distinct model command <2seconds; rerun affected native assets/rendered failure recovery and shaped browser measurements once after changes, keep original numerical misses. Java/source/operator/fullunit scope unchanged.

High-DPR first/diagnostic failures retain compatibility-runs20261101T100635.174340Z/20261101T100838.591600Z and child raw trace/drawn-dpr-diagnosis.json. The independent coordinates match the retained three vertices to~2e-12degrees; the40pxsquare closed with only3vertices under the touch closure target, so the four-vertex fixture oracle correctly failed. Use100pxseparation, retaining all four vertex assertions, DPR2, route/draft state, geometry and style checks; no product coordinate tolerance or gesture behavior changes. Test support for native multi-touch remains explicit perengine.

The first final three-profile matrix passes at compatibility-runs20261101T101117.185273Z/report.json: trusted native Chromium touch pan/pinch, real touch drawing/form edits and exact four-vertex Mercator/DPR2oracles, selected route/draft preservation and no overflow/page-scale/scroll change. Review found no exposed native multi-finger API in pinned WebKit RawTouchscreenImpl (only Input.dispatchTapEvent). Active scope explicitly permits browser emulation; add the official Playwright legacyTouchEvent input path https://playwright.dev/docs/touch-events for WebKit, exercising real MapLibre handlers with stable two-finger identities and without application-state injection or any disabled isTrusted guard. Label is_trusted=falseandnative_multitouch_complete=false; physical iPhone OS gesture/GPU verification remains the separate final checklist, not active acceptance. Rerun only the three-profile affected journey after this final test change; source/product unchanged. No scope/budget or original assertion is removed.

Final current-browser results: compatibility-runs20261101T101841.472827Zpasses all3selectedDPR2profiles, including trusted Chromium desktop/Android pan/pinch and the explicitly labelled documented WebKit legacyTouchEventinputpath; no product-state injection or isTrusted bypass. Actual post-resize desktop/WebKit screenshots reviewed for readable labels/controls/map geometry; review receipt in the batch. Asset native plus12rendered recovery cases pass at evidence/P06/assets-runs/20261101T101342.954455Z/report.json. Root shaped measurement parent20261101T101521.103743Zpasses16samples/6journeys; coldp75/p95=6828.8/8282.3ms,warm4009.4/4495.7ms. Subpath parent20261101T102126.498087Zpasses16samples/6journeys; cold5869.6/6447.6ms,warm3242.7/3285.9ms. Adopted3000/5000msobjectives unchanged: warm p95meets5s, warm p75andcoldobjectivesmiss. Nearest-rankp95of8samplesis the observedmaximum, not a population/capacity/worldwide rating. Original P14-T014 requires complete measurement/comparison; it does not itself assert target attainment. Its potential acceptance is measurement completeness only; fullP14targets/rated/soak/capacity remainopen. New asset scheduler runs2workers, each retains the existing1MiBresponse/20sdeadline; assembly copies remain bounded by the reader, so no absolute2MiBheapcap is claimed.

After the browser runs, an unrelated routing integration-test extension for XC-T017 changes one conservative parent input. Fresh current areas.test is byte-identical to allthree executed native parent binaries99199dc08c3f36d74a15be9ca18ee4f4e1ae1838fb71f8c901810dcf28524081. Preserve exact original test source snapshots; existing rebuild_fixture_identity helper now hashes newly added dependency-test files too and accepts only non-owning test drift plus exact executable equality. Browser child inputs/artifacts and every product input remain exact-current. Reuse this one owning-binary build for allthree parents after matching each declared executed binary and same historical test hash; no fresh native/browser execution is invented. Receipt: current-area-identity/report.json in the batch.


## Four-procedure local delivery accepted — 1 November2026

Original P12-T025/P14-T014/P15-T014/XC-T017 have current criterion-reviewed canonical receipts and verified owner rows. Counts393/507,54/168delivery,114unfinished (50Maps,61Java/combined,3parkedlanguage), delta+4. Source/India/Java/rated/operator/deployment/whole-unit/production gates remain open; P14-T014 accepts measurement/comparison with explicit numerical misses, not capacity/target attainment. SharedCI14gates pass and all453prior canonical proofs pass historical integrity in549.477s/621766unique files; no unchanged second full scan is needed. Current-area identity/shared source/artifact/current criteria and allfirstfailures are retained in evidence/acceptance/non-java-browser/20261101T094107.391428Z/HANDOFF.md. No fullunit closeout or completion-only lessons file. Java source/configuration/libraries/services and original source documents remain untouched.
