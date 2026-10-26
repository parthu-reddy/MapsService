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
