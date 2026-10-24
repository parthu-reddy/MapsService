# OG01 — Detailed validation

**Execution status:** all 16 P00 engineering-contract review cases passed. Application service, PostGIS, real-source, engine and production tests remain unexecuted. See [actual evidence and scope](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P00-W01 | Every R01–R37 has an owner phase and acceptance suite; original requests remain distinguishable from recommendations | Locally verified; see implementation.md |
| P00-W02 | Actor×operation matrix covers create, view, edit, export, publish and revoke | Locally verified; see implementation.md |
| P00-W03 | Gap/corner/overlap and descriptive-metadata-vs-engine-control meanings are explicit | Locally verified; see implementation.md |
| P00-W04 | Each performance target names measurement boundary and load | Locally verified; see implementation.md |
| P00-W05 | Task graph validates; unresolved inputs have defaults and precise affected gates | Locally verified; see implementation.md |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P00-T001](#p00-t001) — Original request cannot disappear from requirement coverage | data_quality | P00-W01 |
| [P00-T002](#p00-t002) — Public map and editor approval are distinct grants | security | P00-W02 |
| [P00-T003](#p00-t003) — Arbitrary metadata is not contractor-specific | happy_path | P00-W03 |
| [P00-T004](#p00-t004) — Descriptive values do not execute routing controls | security | P00-W03 |
| [P00-T005](#p00-t005) — Exact adjacency excludes corner and positive gap | boundary | P00-W03 |
| [P00-T006](#p00-t006) — Overlap cannot be accepted as direct neighbour | negative | P00-W03 |
| [P00-T007](#p00-t007) — Coverage boundaries and ambiguous matches are explicit | boundary | P00-W03 |
| [P00-T008](#p00-t008) — Performance target lacks no measurement operands | performance | P00-W04 |
| [P00-T009](#p00-t009) — Future activation never masquerades as delivered core | negative | P00-W01 |
| [P00-T010](#p00-t010) — Unavailable official source keeps production admission blocked | negative | P00-W05 |
| [P00-T011](#p00-t011) — Task dependency cycle and missing predecessor fail review | negative | P00-W05 |
| [P00-T012](#p00-t012) — Evidence-free completion and stale evidence reopen gates | data_quality | P00-W05 |
| [P00-T013](#p00-t013) — Lessons file exists only after implemented phase closeout | negative | P00-W05 |
| [P00-T014](#p00-t014) — Interrupted planning resumes without resetting data | recovery | P00-W05 |
| [P00-T015](#p00-t015) — Hosting additions remain distinguishable from user requests | data_quality | P00-W01 |
| [P00-T016](#p00-t016) — Payload budget boundaries have explicit failure contracts | boundary | P00-W04 |

## Reproducible procedures

<a id="p00-t001"></a>
### P00-T001 — Original request cannot disappear from requirement coverage

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** data_quality. **Stable milestone:** P00. **Work:** P00-W01. **Coverage:** R25, U01, U02, U03, U04, U05, U06, U07, U08, U09, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23, U24, U25, U26, U27, U28, U29, U30, U31, U32, U33, U34, U35, U36, U37, U38, U39, U40, U41, U42, U43, U44, U45, U46, U47, U48, U49, U50, U51, U52.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare a review copy with one U row removed.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare every source clause and all U01–U52 IDs with owner/work-package/acceptance mappings, including elevation profiles and bounded ad-hoc relation analysis.

**Observable pass assertions**

- The omission is named as a coverage failure; no global-complete verdict is allowed.

**Planned evidence**

- `evidence/P00/scenarios/P00-T001/manifest.json`
- `evidence/P00/scenarios/P00-T001/traceability-review.json`

<a id="p00-t002"></a>
### P00-T002 — Public map and editor approval are distinct grants

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** security. **Stable milestone:** P00. **Work:** P00-W02. **Coverage:** R14, R29, U29, U49.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare anonymous, viewer, unapproved and approved-editor decision examples.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review read/create/edit/publish outcomes for each actor.

**Observable pass assertions**

- Anonymous public reads remain available; unapproved actors cannot create; approval alone does not imply publishing others’ records.

**Planned evidence**

- `evidence/P00/scenarios/P00-T002/manifest.json`
- `evidence/P00/scenarios/P00-T002/permission-decision-table.json`

<a id="p00-t003"></a>
### P00-T003 — Arbitrary metadata is not contractor-specific

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** happy_path. **Stable milestone:** P00. **Work:** P00-W03. **Coverage:** R20, U28, U50.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare an inspection note, accessibility attribute and unrelated nested custom record.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Walk creation and retrieval contracts without construction-specific fields.

**Observable pass assertions**

- Every supported custom record has a declared subject and limit policy; none requires contractor/project columns or a migration.

**Planned evidence**

- `evidence/P00/scenarios/P00-T003/manifest.json`
- `evidence/P00/scenarios/P00-T003/metadata-contract-review.json`

<a id="p00-t004"></a>
### P00-T004 — Descriptive values do not execute routing controls

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** security. **Stable milestone:** P00. **Work:** P00-W03. **Coverage:** R20, R37, U28, U39, U50.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare a custom field named avoid_road plus a separately approved typed routing rule.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Trace both records through the proposed calculation contract.

**Observable pass assertions**

- Only explicitly supported, authorised pre-pathfinding controls can affect path selection; arbitrary keys remain inert data.

**Planned evidence**

- `evidence/P00/scenarios/P00-T004/manifest.json`
- `evidence/P00/scenarios/P00-T004/routing-semantics-review.json`

<a id="p00-t005"></a>
### P00-T005 — Exact adjacency excludes corner and positive gap

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** boundary. **Stable milestone:** P00. **Work:** P00-W03. **Coverage:** R08, R09, U16, U17, U18, U19.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare full-edge, corner-only and 3 m positive-gap diagrams with exact coordinates.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review the default-neighbour and diagnostic answers for each pair.

**Observable pass assertions**

- Only positive common line is an edge neighbour; corner and 3 m diagnostic are separate named results.

**Planned evidence**

- `evidence/P00/scenarios/P00-T005/manifest.json`
- `evidence/P00/scenarios/P00-T005/topology-decision-table.json`

<a id="p00-t006"></a>
### P00-T006 — Overlap cannot be accepted as direct neighbour

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** negative. **Stable milestone:** P00. **Work:** P00-W03. **Coverage:** R08, R13, U16, U19, U25.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare overlapping interiors, containment and identical-shape examples.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect the frozen relation priority and repair policy.

**Observable pass assertions**

- Each is classified as a defect/containment rather than a direct edge neighbour; repair cannot silently substitute a different boundary.

**Planned evidence**

- `evidence/P00/scenarios/P00-T006/manifest.json`
- `evidence/P00/scenarios/P00-T006/geometry-policy-review.json`

<a id="p00-t007"></a>
### P00-T007 — Coverage boundaries and ambiguous matches are explicit

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** boundary. **Stable milestone:** P00. **Work:** P00-W03. **Coverage:** R02, R07, R15, U04, U22.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare a point on a shared boundary, a coverage hole and a partly outside polygon.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Walk API and UI states against the canonical coverage contract.

**Observable pass assertions**

- Boundary points use covers semantics; multiple postal matches are explicit; partial outside area is not silently clipped.

**Planned evidence**

- `evidence/P00/scenarios/P00-T007/manifest.json`
- `evidence/P00/scenarios/P00-T007/coverage-policy-review.json`

<a id="p00-t008"></a>
### P00-T008 — Performance target lacks no measurement operands

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** performance. **Stable milestone:** P00. **Work:** P00-W04. **Coverage:** R22, U44, U45.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Inventory original 10/50/5/100 ms goals, malformed expressions and proposed percentile budgets.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Check units, request mix, warm/cold state, payload, machine, location and device for each target.

**Observable pass assertions**

- Every adopted gate names a measurement boundary; missing numbers remain decisions/blockers; proposed budgets do not erase original goals.

**Planned evidence**

- `evidence/P00/scenarios/P00-T008/manifest.json`
- `evidence/P00/scenarios/P00-T008/performance-contract-review.json`

<a id="p00-t009"></a>
### P00-T009 — Future activation never masquerades as delivered core

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** negative. **Stable milestone:** P00. **Work:** P00-W01. **Coverage:** R05, R26, R27, R31, U03, U12, U13, U43, U48.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- List country expansion, licensed imagery, advanced 3D, traffic/transit and basic versus advanced search.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review status and activation dependencies for each feature.

**Observable pass assertions**

- Future/data-dependent features retain explicit scope and prerequisites; no toggle or engine endpoint counts as an activated dataset.

**Planned evidence**

- `evidence/P00/scenarios/P00-T009/manifest.json`
- `evidence/P00/scenarios/P00-T009/scope-activation-review.json`

<a id="p00-t010"></a>
### P00-T010 — Unavailable official source keeps production admission blocked

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** negative. **Stable milestone:** P00. **Work:** P00-W05. **Coverage:** R03, R07, U02, U14.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Set the postal original/licence fields to unknown in a review manifest.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Trace affected P01/P04/P07/P15 gates while allowing labelled synthetic development.

**Observable pass assertions**

- The affected actual-source gates remain open; platform fixture work is not incorrectly blocked or counted as India acceptance.

**Planned evidence**

- `evidence/P00/scenarios/P00-T010/manifest.json`
- `evidence/P00/scenarios/P00-T010/blocker-propagation-review.json`

<a id="p00-t011"></a>
### P00-T011 — Task dependency cycle and missing predecessor fail review

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** negative. **Stable milestone:** P00. **Work:** P00-W05. **Coverage:** R25, U47.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare review-only tracker copies with a cycle and an unknown prerequisite.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Validate task graph and resume order.

**Observable pass assertions**

- Both defects are reported with IDs; a task cannot be marked ready through a missing or cyclic predecessor.

**Planned evidence**

- `evidence/P00/scenarios/P00-T011/manifest.json`
- `evidence/P00/scenarios/P00-T011/task-graph-negative-report.json`

<a id="p00-t012"></a>
### P00-T012 — Evidence-free completion and stale evidence reopen gates

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** data_quality. **Stable milestone:** P00. **Work:** P00-W05. **Coverage:** R25, U47.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare a completed task with no artefacts and a task whose source digest changed.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review completion evidence and dependency invalidation.

**Observable pass assertions**

- Missing evidence blocks completion; changed inputs trigger impacted revalidation rather than reuse an unrelated pass.

**Planned evidence**

- `evidence/P00/scenarios/P00-T012/manifest.json`
- `evidence/P00/scenarios/P00-T012/evidence-state-review.json`

<a id="p00-t013"></a>
### P00-T013 — Lessons file exists only after implemented phase closeout

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** negative. **Stable milestone:** P00. **Work:** P00-W05. **Coverage:** R25, U47.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Use planned and actually completed lifecycle examples.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review folder-creation and closeout instructions.

**Observable pass assertions**

- Planning contains plan/checklist/validation only; mistakes_and_improvements.md records observed implementation lessons after completion.

**Planned evidence**

- `evidence/P00/scenarios/P00-T013/manifest.json`
- `evidence/P00/scenarios/P00-T013/lifecycle-review.json`

<a id="p00-t014"></a>
### P00-T014 — Interrupted planning resumes without resetting data

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** recovery. **Stable milestone:** P00. **Work:** P00-W05. **Coverage:** R25, U46, U47.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare a checkpoint containing unresolved blockers, failed checks and an active-release sentinel.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Resume review from the recorded next safe action.

**Observable pass assertions**

- Failures and decisions are retained; no tool-count or resume rule authorises container/data deletion.

**Planned evidence**

- `evidence/P00/scenarios/P00-T014/manifest.json`
- `evidence/P00/scenarios/P00-T014/resume-review.json`

<a id="p00-t015"></a>
### P00-T015 — Hosting additions remain distinguishable from user requests

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** data_quality. **Stable milestone:** P00. **Work:** P00-W01. **Coverage:** R28, R33, R34, R35, R36, U01, U44.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Prepare source-required U mappings and separately labelled recommended hosting additions.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Compare priority/source labels after a requirement revision.

**Observable pass assertions**

- Added hosting coverage is retained without being attributed to a nonexistent user instruction or hiding an original request.

**Planned evidence**

- `evidence/P00/scenarios/P00-T015/manifest.json`
- `evidence/P00/scenarios/P00-T015/requirement-origin-review.json`

<a id="p00-t016"></a>
### P00-T016 — Payload budget boundaries have explicit failure contracts

**Status:** passed for P00 contract-review scope; application integration remains future work. **Category:** boundary. **Stable milestone:** P00. **Work:** P00-W04. **Coverage:** R13, R20, R22, U24, U25, U28, U44.

**Preconditions**

- Freeze the source document revision, U01–U52 checklist and the user clarifications; use a review copy so injected omissions never change the accepted plan.
- Use proposed vertex/part/hole/metadata byte/depth limits at L−1, L and L+1.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Review admission, compressed/uncompressed budgets and cancellation contracts before freezing thresholds.

**Observable pass assertions**

- Accepted versus rejected boundary behaviour is explicit; thresholds remain proposed until measured/adopted; no truncation is allowed.

**Planned evidence**

- `evidence/P00/scenarios/P00-T016/manifest.json`
- `evidence/P00/scenarios/P00-T016/limit-contract-review.json`

## Participating procedures owned elsewhere

- [XC-T024 — Lessons cannot be fabricated during planning](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#xc-t024); primary owner `OG32`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## User-requested file lifecycle exception

The current implementation instruction additionally permits `human-responsibility.md` in any phase needing human input. P00-T013 verifies the lessons lifecycle; the original three-file planning default is read with this explicit user exception. Actual implementation records and human steps do not authorise speculative mistakes files.
