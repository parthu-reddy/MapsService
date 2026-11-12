# P12-W01 — integrated maps workflows

Status: bounded maps integration verified (22 October 2026). The original five scenarios and full work-package completion remain open.
No whole-unit lessons file is due.

The owning plan/checklist/validation, exact P07-W04/P08-W05/P09-W05/P10-W05/
P11-W05 maps prerequisites and their retained implementation/evidence boundaries
were inspected. Pre-edit proofs and exact source versions are retained in
`evidence/P12/workflow-baseline/20261021T224932.004503Z/`, including recovered
previous Go/runner bytes from hash-verified prerequisite artifacts. No original
source, resource upload, active release or original scenario state is changed.

## Implementation and scope

The bounded public view schema retains approved view/filter state and release-
bound public search/PIN/tile identifiers. Unknown, duplicate, partial, malformed
and oversized inputs fail safely. Public selections refetch current source data;
changed releases cannot silently substitute another feature. PIN search can open
its exact boundary. Style/retry reconstruct owning overlays. Current location
clears remembered public state and pauses sharing/persistence.

Private storage retains only an area or saved-route UUID. Explicit public links
suppress private restoration. Area restoration rebuilds a committed overlay;
it does not load a draft or select an existing mutation target. Only an explicit
load binds an edit. A new draft saved after reload creates a new area, and the
rendered regression checks that the original remains unchanged. Newer actions
fence late restoration. Denied reads clear both committed snapshots.

A read-only saved-route HTTP adapter injects a trusted identity resolver,
rechecks current authority, uses a bounded deadline and private/no-store
projection, and remains unmounted in default services. The browser verifies the
exact path hash/native context, renders immutable paths without recalculation,
hides archived overlays, fences denied/cancelled/late reads and reacquires
permitted path-specific metadata through the existing inspector.

[Developer contract](../../../docs/development/MAP-WORKFLOWS.md) documents the
precise URL fields, storage limits, command and API boundary. The default reusable
command is `make workflows-test` (both base paths, all five pinned projects).
`scripts/workflows/regress.py --resume <report>` preserves first failures and
reuses only exact-current completed gates.

## Retained observations

- Packaging first exceeded the repository guard's 90-second budget. The
  unchanged guard passed a measured 265,082-candidate scan in 90.405 seconds,
  with no findings. Only that packaging call now has a bounded 180-second budget;
  no candidate exclusions, guard predicates or packaging assertions changed.
  `evidence/P12/packaging-budget-fix/20261022T011456.230588Z/` retains the first
  failure, measurement and exact before/diff.
- An older saved-area regression expected Streets after a same-tab Dark reload
  and forbade the now-approved UUID reference. Its first failure is retained in
  `evidence/P12/saved-contract-update/20261022T003708.936202Z/`. The migrated
  assertions require exactly Dark, an initially unbound editor draft, a single
  session reference and no local UUID or stored private name/geometry/metadata;
  all canonical store/export assertions remain intact.
- The shared search suite reached a ready route on Android emulation, but
  Chromium discarded its already-consumed response body from the audit interface.
  The HTTP 200, body-capture error, screenshot and trace are retained in
  `evidence/P12/search-audit-fix/20261022T000232.420837Z/`. The audit now captures
  the actual forwarded native directions response before delivery; application
  code and semantic endpoint/cookie assertions are unchanged.
- Initial browser launch aborted with sandbox EPERM; the owned-browser retry is
  retained separately from the first failure.
- The corner-contact fixture was reviewed against its retained native capture:
  the final projection uses the actual 18-contact page. A provenance checker
  verifies every replayed body and explicitly labels the derived PIN envelope.
- A nested-scroll locator screenshot captured unrelated content. The original
  raster is excluded from positive visual proof; explicit viewport capture and
  exact before/diff remain retained.
- The first shared map run exposed stale tile replay after movement. Restoration
  now consumes one attempt per map instance and movement/filter changes clear
  replay identity. The original assertion is unchanged, and the focused new
  workflow regression passes.
- Review found that a restored overlay also selected an implicit area write
  target. It now has separate state; the targeted actual-store browser test
  creates a new resource and reloads the unchanged original.
- One superseded matrix was cancelled through its exact owned process and
  cleanup, and one driver treated a running prerequisite as terminal. Cancellation
  records and exact driver bytes remain retained; terminal-state waiting and
  owned PID reporting are now explicit. No failed/cancelled run is acceptance.

## Verified maps acceptance

All **810 current browser cells** pass: 70 new workflow cells (seven cases, five
pinned projects, root and subpath) and 740 shared cells: map 120, postal 80,
search 80, directions 80, area editor 100, saved areas 120, metadata 90 and
foundation 70. Every final inventory has zero skipped, unexpected or flaky cells.
Current CI has 150 top-level Go race passes and eight Python foundation tests.
Required native search/postal/routing/editor/saved/metadata/foundation, eight
lifecycle and five packaging inventories pass. Saved-route/revision restart
proof is reused only after exact-current input/artifact verification.

The two current native workflow inventories each pass canonical area transport,
current-authority immutable path reads and archive/anonymous denial. Public
workflow responses replay retained native search/postal captures; private
area/saved-route operations use current Go stores and actual isolated PostGIS
with fixed principals. These remain distinct evidence scopes.

- [Canonical proof](../../../evidence/P12/P12-W01/manifest.json).
- [Current workflow matrix](../../../evidence/P12/workflow-matrix/20261021T233022.885133Z/report.json).
- [Current shared regressions](../../../evidence/P12/workflow-regressions/20261022T011456.329179Z/report.json).
- [Prerequisite/source baseline](../../../evidence/P12/workflow-baseline/20261021T224932.004503Z/receipt.json).
- [Visual review](../../../evidence/P12/workflow-visual-review/20261022T000030.550206Z/report.json).
- [Acceptance receipt](../../../evidence/P12/workflow-acceptance/20261022T011741.883588Z/receipt.json), including 89 versioned predecessor proofs.

The canonical proof snapshots current sources and hashes first failures and all
attempt reports separately from the passing roots. Three saved-path viewports
were reviewed with unchanged layout hashes. Mobile projects are emulation.
Final state/contract/default-route isolation checks are linked by
`execution/CHECKPOINT.json` under `workflow_final_evidence`.

## Open full-acceptance boundaries

Live-engine durable-save creation/recalculation, actual-engine road catalogue/
selection, authenticated product/private/session integration, independent-origin
full original scenarios, source/India, physical devices and production acceptance
remain open. Terrain/imagery and supplemental features are unactivated. No new
human resource is requested; existing source/device responsibilities stay open.


## Participating OG22 map-section regression — 23 October 2026

Read current OG24 plan/checklist/validation, actual predecessor observations and
common pitfalls before the targeted workflow harness change. Applicable CP-008,
CP-009 and CP-018. The current saved-path workflow already checks notes, visible
geometry, style recreation, reload, reference-only storage and actual public-link
navigation privacy. All assertions stay in that same existing test; no new test
or duplicate fixture is added. Its four map states retain the existing 25-second
readiness bound, six-second actions and 15-second navigation limits.

Two retained subpath attempts reached the inherited generic 35-second whole-case
cap; the unchanged focused retry passed. Trace timings and the process audit do
not establish an application or host root cause. The owner procedures have no
35-second whole-journey performance target. A case-only 60-second execution allowance was trialled, but an independent
six-second request failure remained; the trial was reverted to the exact original
35-second-cap source. A broader host sample observed substantial concurrent
unrelated Java CPU use without establishing root cause. No final deadline changes.
[Exact review and assertion/action byte equivalence](../../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-budget-review.json)
retain the original source and measured failures. The trial yields no product-performance acceptance; original total/per-state
bounds are restored. Both selected two-case workflow prefixes need
fresh current proof after the test-only change. The road/route matrices omit this
file from their actual closures and stay exact-current. OG22's current
implementation record owns the scoped aggregate and final evidence; full original
OG24 scenarios and device/authenticated/source/production acceptance remain open.


### Current participating result — 24 October 2026

The complete original-source workflow gates now pass both selected cases at each
prefix: root `evidence/P12/workflow-runs/20261023T173625.868739Z/report.json`,
subpath `evidence/P12/workflow-runs/20261023T180526.184574Z/report.json`.
The unchanged focused diagnostic remains separate; trial failures and exact
source restoration are retained. No original total/per-state deadline changed.
The aggregate's recursive browser-child/current-binary checks accept these exact
children; no old full workflow matrix is claimed fresh. OG22 records canonical
continuation and final gates; OG24 original/full product acceptance stays open.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J51/J52: incomplete public-reference groups and explicit postal corner values extend the existing bounded-link test. Public query/private payload exclusion and saved-path assertions remain intact.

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

Unchecked owner entries change from 14 to 10. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Protected area/metadata/saved-path integration with actual sessions and original complete workflows remains deferred to identity. Public PIN/search/source-detail/map-view links and bounded opt-in save/enrichment are verified.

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

## 27 October 2026 — public controls and unavailable capability review

Inspect/reuse the existing two public coordinate/view-link journeys and model/native-asset prerequisites. Extend only missing rendered malformed URL variants, known-centre coordinate oracle, latitude scale and style persistence. Ten expected cases across five profiles at root; expected 2–4 minutes, one worker. CP-001/002/006/009/018/023/033 apply. `evidence/acceptance/session/20261027T053759.450866Z/public-controls-preflight.json` records per-row scope. Terrain/imagery/Java/private/whole-unit gates remain; no lessons file is due.


## 28 October 2026 — grouped 93-row implementation and test preflight

The exact 93 Maps-side rows are frozen in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/maps93-baseline.json`. Implementation is grouped before test extension and one serial shared campaign. CP-001/002/006/008/013/014/018/023/024/036/041 apply; assertion-to-existing-test mapping, selected commands, runtime budget and source/staging limits are in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/coverage-runtime-preflight.json`. Existing fixture helpers and exact pinned native outputs are reused. New retirement-action concurrency and source-stream faults have distinct failure boundaries; current source-ID/filter/restore assertions are extended in place. No original acceptance is promoted by source changes or this preflight. Results follow after the shared campaign.

## 28 October 2026 — current grouped engineering results

The exact93queue and assertion-to-existing-suite review remain at `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z`.
`engineering-summary.json` independently verifies3,828current source/artifact hashes
with zero drift:100workflow browser cells,20private-overlay cells,26model methods,
18release native inventories with database/process restart, the existing native
G1/G2 pool chain and all13CI gates. Campaign
`evidence/acceptance/maps93/20261028T073833.958572Z/report.json` passes in one serial
shared verification/fix cycle; the release-only exact-closure refresh is
`evidence/acceptance/maps93/20261028T075254.344635Z/report.json` (22.060s).
Pinned browser discovery now freezes complete case identities before execution
and requires exactly-once passed results with zero retries;3distinct foundation
regressions pass within shared CI. First failures and corrected fixture attempts
remain retained. Earlier selective public-map80cells are supporting evidence at
their original source hashes, not a fresh full current map-suite result.

No original scenario is promoted by these engineering checks:350/507scoped core
passes,157unfinished; all93Maps rows still need their complete original procedure
and prerequisites. Java services/config/runtime are unchanged. FullIndia is the
user's first local objective; source/terrain, explicit national worker resource
policy and adequate current-disk capacity remain prerequisites. Staging absence
does not block independent local implementation. See
`docs/data/LOCAL-INDIA-BUILD.md` for the concrete current-disk candidate, preserved
source identities and remaining source/resource work. Production-ready staysfalse.
No whole-unit completion or completion-only lessons file is asserted.


## Original18 procedure checkpoint — 30 October 2026

Targets owned here: **P12-T002, P12-T003, P12-T004**. Reviewed full original preconditions/steps/assertions and exact dependencies against current source and existing suites. Complete PIN/custom-area/road-metadata/POI/saved-route style/reload journey needs protected Java/product composition, and admitted terrain for the terrain variant. Current public/fixed-principal isolated workflows are retained.; Complete decoded state/highway/POI/PIN/custom-border filters through protected edit mode requires scheduled Java/product mount; public filter assertions alone cannot close the original.; Anonymous and another real editor must open links from every public/private selection and re-authorize destination resources through scheduled Java/product integration. Existing safe-link model/public workflows remain scoped.

Applicable shared pitfalls: CP-001/002/005/006/007/009/018/023/033/037; source roles and original procedures stay unchanged. Coverage/runtime preflight, first failures, exact commands/hashes, host resource snapshot and remaining criteria are retained in `evidence/acceptance/next18/20261030T040914.109098Z`. Heavy suites remain serial. Current measured host pressure (load above150 and approximately13GiBswap at the first snapshot;16GiBphysicalRAM) stopped further heavy execution; it is an environment observation, not proven causation for the earlier native readiness refusal. The cancelled fixture removed only exact owned resources and preserved all7pre-existingcontainers. No new original acceptance pass, whole-unit completion or lessons file is claimed.


## 30 October 2026 — same original18 continuation reconciliation

Independent P09-T027/P11-T025 complete local originals now pass; current365/507scoped,26/168deliverycomplete,142unfinished=78Maps+61Java+3language. This unit's selected original procedures remain unfinished with exact Java/protected workflow/terrain-present criteria; no public/fixed-principal proof substitutes for them. Existing OSM/postal/DEM resources are received, not automatically admitted. Review and exact affected criteria: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/remaining-original-criteria.json`; current handoff: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/HANDOFF.md`. No unit closure, Java activation or source/production admission.


## Application-first runtime restoration — 3 November 2026

Read owning plan/checklist/validation and existing coverage. CP-006/009/018/023/033/037
apply. Four existing labelled native containers restored, current Go/browser
built, readiness204 and two existing Chromium root journeys pass. No new test
or source parse/build; product cases previously passed are rerun specifically
because the retained application was stopped. Shared CI and unaffected native/
browser matrices are not repeated. First process/browser permission failures
remain environment failures, distinct from later passing product assertions.
Exact commands/input/artifact hashes: `evidence/acceptance/application-ready/20261103T052652.347141Z/result.json`.
Official-source research paused by user; new external information/search needs
user choice first. Full original/private/source/deployment acceptance remains
open, no original count changes or completion-only lessons.


## Private projection preintegration implementation — 3 November 2026

Group independent private-projection repairs before combined identity-backed style/reload/link acceptance.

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


## Boundary consumer and real-map cleanup — 3 November 2026

Completed the independent Maps boundary lookup consumer using the existing
permission-aware areas/at-point API. Coordinate search, reverse lookup and actual
map clicks supply explicit points; repeated identical points get new request
epochs. All permitted matches remain separate, bounded pagination is explicit
and no first row is presented as a unique address. Names are loaded only after
explicit selection and current-resource checks; the existing summary API still
omits private documents/names/geometry. Private results are cleared on query,
account or authority changes; cancelled/stale responses cannot restore them.
The consumer checks strict string IDs/revisions/continuations, a64KiB response
budget and private/no-store. Public URL/view state is unchanged.

Extended the existing owned browser fixture with a real pinned MapLibre canvas
and the existing guarded worker transform, retaining mocked API transport.
Source-feature and independent PNG pixel assertions cover area/route/road
overlays before/after repeated style reconstruction and revocation; private
sources cannot reappear on another style load. Earlier null-map results remain
historical. See `evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/CURRENT-RUN.json` for current root/subpath browser inventory,
affected67distinctclientmodels, backend race/contract checks and visual review.
The native at-point/ACL proof is reused only at its explicitly verified owning
source/artifact scope; later diagnostics changes have separate current checks.

Read owner plans/checklists/validation, OG01 actual boundary/oracle lessons and
CP-001/002/006/007/012/014/018/023/033/037/042/044 before implementation. Coverage
selection and exact dependencies are preserved in the delivery preflight. Both
requested Maps items are completed only after their final verification; actual
Java-derived ingress/native-browser composition and full original P11-T007,
P12-T002 and XC-T022 assertions remain pending. No whole-unit closeout,
completion-only lessons, source admission or production readiness is claimed.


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


## Overlay refresh Maps slice verified — 3 November 2026

126/126 final browser cells pass at root/subpath over3 pinned desktop browsers;
21 distinct contracts include4 new overlay fault cases.70 client models and
current web build/E2E compiler/contracts/doctor pass. Existing native68-test
checks are reused only with exact current source closure; no new native/Java
execution occurred. Sources/artefacts for both final browser runs rehash without
drift. Final successful pixel-oracle image and WebKit overview were reviewed.
Reproduced failure, invalid in-flight source edit and screenshot evidence timing
fix remain distinct from final proof. Owned servers/verified successful exports
are cleaned; failed evidence/exports retained.

Owning result: `evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md`. Exact original assertions remain in
`evidence/acceptance/overlay-refresh/20261103T150047.313889Z/remaining-original-assertions.json`. Original delta0;407/507scoped,
68/168delivery,36Maps remaining. Original P06-T027/T028/T029 and whole-unit
acceptance remain open for actual trusted Java/native/product and all original
combined variants. No completion-only lessons file or new user input is due.


## Saved-area direct failure/recovery slice verified — 3 November 2026

CP-001/002/006/007/012/018/022/023/033/037/042/044 applied. Source/current receipt
and existing coverage review are `evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/coverage-runtime-preflight.json`. Failed
read/identity checks now clear every loaded area representation via existing
scope cleanup. Uncertain denied writes keep exact method/body/path/key/ETag
hidden for their original account; fresh session/current resource check precedes
explicit retry, while sign-out/actor replacement drops them. Safe diagnostics
separate session/resource/read/mutation stages and include no private values.

48 selected component cells pass across3 pinned browsers/root/subpath, with4 new
contracts and4 distinct existing regressions. Actual native PostGIS plus existing
rendered injected401recovery passes:16 area race methods,8 DB/save cases and1
native browser cell; fixture principal is explicit test authority, not Java login.
70 current client model assertions are reused by unchanged model inputs; fresh
web/E2E compilation and shared contracts/doctor pass. Failed first native browser
attempt stayed closed after interrupted session verification; final contract
allows one additional explicit safe check before its one keyed write retry.
The exact cancellation trigger remains unproven. All first failures, source/
artifact identities and reviewed component/native images are retained.

Evidence:`evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md`. Original P12-T002/XC-T022 and whole-unit acceptance
remain unfinished for actual trusted Java/native/product and all original
variants. Originaldelta0;407/507scoped,68/168delivery,36Maps remain. Owned successful
servers/containers/runtimes/exports cleaned; historical failed evidence retained.
No new source/production admission, long validation, P13 retry or user input.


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

## 4 November 2026 — private focus and public view links (in progress)

The saved-route and road panels fit the main map to private geometry. The existing link allowlist can still serialize the resulting map center and zoom. Current P12-W01 prerequisites and the original P12-T004 steps remain in the delivery batch. Extend the existing rendered route and road workflows with an independent public camera and storage comparison. CP-006, CP-012, CP-018, CP-023 and CP-044 apply. The [preflight](../../../evidence/acceptance/five-hour-maps/20261103T192905Z/share-camera-preflight.json) records the selected assertions and runtime.

### Private camera quarantine and affected browser regression verified on 4 November 2026

Four native workflow journeys and a separate two-journey native road rerun passed. The scoped evidence distinguishes the earlier 270-cell matrix from 66 affected cells on the later source. Actual editor and anonymous integrated destination and original selection variants remain open. [Run report](../../../evidence/P12/workflow-runs/20261103T205438.149554Z/report.json).

## 12 November 2026 — P12-T003 and P12-T004 live acceptance

The original batch preflight passed. Apply CP-002, CP-006, CP-009, CP-012 and
CP-037. Reuse the pinned archive oracle, independent MapLibre client, two-actor
fixture and real local authority. The reviewed cases are independently
selectable in `tests/e2e/maps-live/workflows.spec.ts`. P06-T018 retains its
original test source and evidence. A serial isolated review stack serves both
cases. The final Chromium cases took about 1.7 and 2.3 minutes.

- **P12-T003** verifies the actual decoded public tile, two filter orders,
  administrative identity and private overlays. Both the PIN and POI edit
  return checks retain a non-default filter and compare exact visible sets.
  The two actors and the independent client verify private isolation.
- **P12-T004** verifies actual clipboard copies from public camera, public tile,
  public search, PIN, private area, saved route and road metadata selections.
  Anonymous and separate ungranted editor contexts open each approved link.
  The private camera guard is checked on both saved route and road focus.
  The same post-focus links are opened and reloaded with current protected
  read assertions for the matching resource.

The first review runs encountered intermittent session and authority transport
503s. Their runner and browser logs remain separate from the passing runs.
The passing review reused the same approved Java service inputs, limited the
owned Chromium container to 2.5 CPUs, and visited destinations serially.
Actor and grant cleanup targets exact test-created rows. The disposable
stack retained zero owned containers, volumes and networks after shutdown.

The [P12-T003 receipt](../../../evidence/P12/P12-T003/manifest.json) and
[P12-T004 receipt](../../../evidence/P12/P12-T004/manifest.json) add two
original passes. Current totals are 414/507 scoped and 75/168 delivery, with
93 procedures open. Whole-unit and production acceptance remain open.

## 13 November 2026 — P12-T002 live acceptance

The original batch preflight passed. Apply CP-002, CP-006, CP-009, CP-012, CP-018, and CP-037.
The live acceptance procedure executes all five user journeys across Streets, Dark, active Terrain, and reload transitions:
1. **PIN:** Postal code 123456 selected through actual postal UI, verified boundary identity against pinned response across style changes, active Terrain, and page reload.
2. **POI:** Source-backed POI osm:node:101 selected via Location search, verified feature details and release 2bba771e-45bc-5eb3-8655-89851cbdcfd5 across style changes, active Terrain, and restored from `/api/v1/features/osm:node:101` on reload.
3. **Custom area:** Owned private area created with four vertices, verified revision 1 across styles, active Terrain, and reload from `/api/v1/areas/{id}`. Checked ungranted actor returns 404/403.
4. **Road metadata:** Saved road section loaded with directed interval and metadata record. Verified section identity and metadata across styles, active Terrain, and reload from `/api/v1/roads/sections/{id}`. Checked ungranted actor returns 401.
5. **Saved route:** Calculated route between synthetic graph stops [77.65, 12.95] and [77.655, 12.95], saved route identity, added path annotation (revision 2), inspected matching metadata (`0.12345678901234567890123456789`). Verified path SHA-256 and annotations persist across styles, active Terrain, and reload without recalculation. Checked ungranted actor returns 404.
6. **Resource accumulation:** Verified that repeated style transitions do not leak WebGL contexts or canvases (DOM canvas/WebGL <= 2), and that map sources, layers, and listeners remain bounded.

Intermediate failures from routing graph bounding box coordinates, response schema field resolution (`resource_id` vs `id`), and CDP response body protocol races are retained in the review run history. The final passing run passed cleanly with 0 errors and 0 failures. Disposable containers, networks, and volumes were completely cleaned up.

The [P12-T002 receipt](../../../evidence/P12/P12-T002/manifest.json) and [observations](../../../evidence/P12/P12-T002/selection-style-roundtrip.json) add one original pass. Current totals are 415/507 scoped and 76/168 delivery, with 92 delivery procedures open.
