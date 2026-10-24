# OG19 — Actual metadata/template implementation

## Live road-section metadata authoring — 24 October 2026 (in progress)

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
restart, each recovering 45 browser-created sections, 12 authored metadata records,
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
