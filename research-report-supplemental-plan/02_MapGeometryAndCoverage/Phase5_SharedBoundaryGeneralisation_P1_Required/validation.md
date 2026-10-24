# RS05 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS05-W01 | Canonical/display separation and invalid-group fallback are explicit | Not run |
| RS05-W02 | Adjacent output features reuse consistent common boundaries | Not run |
| RS05-W03 | IDs, tolerance/CRS and tile quantisation remain compatible | Not run |
| RS05-W04 | Common borders, holes and tile boundaries have independent expected results | Not run |
| RS05-W05 | No silent canonical mutation or quality regression is accepted for speed | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS05-T001](#rs05-t001) — Zigzag shared border remains one common arc | happy_path | RS05-W01, RS05-W02 |
| [RS05-T002](#rs05-t002) — Canonical adjacency never reads display geometry | security | RS05-W01, RS05-W03 |
| [RS05-T003](#rs05-t003) — Invalid coverage does not get silently repaired | negative | RS05-W01, RS05-W02 |
| [RS05-T004](#rs05-t004) — Holes and multipart identities survive | data_quality | RS05-W02, RS05-W03 |
| [RS05-T005](#rs05-t005) — Tolerance uses declared metric units | boundary | RS05-W02, RS05-W03 |
| [RS05-T006](#rs05-t006) — Exterior coverage boundary follows policy | boundary | RS05-W01, RS05-W02 |
| [RS05-T007](#rs05-t007) — Tile edge and corner quantisation is consistent | compatibility | RS05-W03, RS05-W04 |
| [RS05-T008](#rs05-t008) — Rendered seam review spans zoom and DPR | compatibility | RS05-W04 |
| [RS05-T009](#rs05-t009) — Builder interruption cannot switch partial LOD | recovery | RS05-W03, RS05-W05 |
| [RS05-T010](#rs05-t010) — Missing GEOS capability triggers explicit alternative | negative | RS05-W02 |
| [RS05-T011](#rs05-t011) — Dense coverage build meets quality and capacity budgets | performance | RS05-W03, RS05-W05 |
| [RS05-T012](#rs05-t012) — Rollback restores a coherent display set | recovery | RS05-W03, RS05-W05 |

## Reproducible procedures

<a id="rs05-t001"></a>
### RS05-T001 — Zigzag shared border remains one common arc

**Category:** happy_path. **Work:** RS05-W01, RS05-W02. **Result:** planned / not run.

**Preconditions**

- Two adjacent polygons share a known zigzag line.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Generalise together and compare both output boundary representations.

**Observable pass assertions**

- The shared arc is identical in reverse traversal and no artificial gap/overlap appears.

**Planned evidence**

- `evidence/RS05/RS05-T001/manifest.json`
- `evidence/RS05/RS05-T001/observations.json`

<a id="rs05-t002"></a>
### RS05-T002 — Canonical adjacency never reads display geometry

**Category:** security. **Work:** RS05-W01, RS05-W03. **Result:** planned / not run.

**Preconditions**

- A tiny shared canonical edge disappears at a low display zoom.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run canonical neighbour/length queries before and after derivative activation.

**Observable pass assertions**

- Exact results and canonical hashes are unchanged; zoom detail is not topology authority.

**Planned evidence**

- `evidence/RS05/RS05-T002/manifest.json`
- `evidence/RS05/RS05-T002/observations.json`

<a id="rs05-t003"></a>
### RS05-T003 — Invalid coverage does not get silently repaired

**Category:** negative. **Work:** RS05-W01, RS05-W02. **Result:** planned / not run.

**Preconditions**

- Fixtures contain an overlap, sliver gap and invalid ring.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt coverage simplification.

**Observable pass assertions**

- Invalid groups are diagnosed/fallback or quarantined; original geometry is preserved.

**Planned evidence**

- `evidence/RS05/RS05-T003/manifest.json`
- `evidence/RS05/RS05-T003/observations.json`

<a id="rs05-t004"></a>
### RS05-T004 — Holes and multipart identities survive

**Category:** data_quality. **Work:** RS05-W02, RS05-W03. **Result:** planned / not run.

**Preconditions**

- A hole-filling pair and disconnected parts have fixed IDs.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Build each admitted display level and decode features.

**Observable pass assertions**

- Declared hole/part policy and IDs are preserved without duplicated logical entities.

**Planned evidence**

- `evidence/RS05/RS05-T004/manifest.json`
- `evidence/RS05/RS05-T004/observations.json`

<a id="rs05-t005"></a>
### RS05-T005 — Tolerance uses declared metric units

**Category:** boundary. **Work:** RS05-W02, RS05-W03. **Result:** planned / not run.

**Preconditions**

- Same shaped fixtures occur at several Indian latitudes.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Apply the declared working CRS/tolerance and inspect deviation.

**Observable pass assertions**

- No degree-to-metre substitution; error is within the adopted per-zoom budget.

**Planned evidence**

- `evidence/RS05/RS05-T005/manifest.json`
- `evidence/RS05/RS05-T005/observations.json`

<a id="rs05-t006"></a>
### RS05-T006 — Exterior coverage boundary follows policy

**Category:** boundary. **Work:** RS05-W01, RS05-W02. **Result:** planned / not run.

**Preconditions**

- Internal and external boundaries have independent treatment.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Build with the frozen exterior-boundary option.

**Observable pass assertions**

- Simplification cannot silently shift the advertised supported coverage or its canonical admission test.

**Planned evidence**

- `evidence/RS05/RS05-T006/manifest.json`
- `evidence/RS05/RS05-T006/observations.json`

<a id="rs05-t007"></a>
### RS05-T007 — Tile edge and corner quantisation is consistent

**Category:** compatibility. **Work:** RS05-W03, RS05-W04. **Result:** planned / not run.

**Preconditions**

- A shared arc crosses tile sides and a four-tile corner.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Decode adjacent MVTs and reconstruct common border.

**Observable pass assertions**

- Clipping/rounding preserves continuity within declared tile precision; no common-edge cracks are introduced.

**Planned evidence**

- `evidence/RS05/RS05-T007/manifest.json`
- `evidence/RS05/RS05-T007/observations.json`

<a id="rs05-t008"></a>
### RS05-T008 — Rendered seam review spans zoom and DPR

**Category:** compatibility. **Work:** RS05-W04. **Result:** planned / not run.

**Preconditions**

- Known adjacent fills use contrasting outlines on supported browsers.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Render low/high zoom, style changes and multiple DPR values.

**Observable pass assertions**

- The reviewed border stays continuous; visual evidence accompanies decoded geometry checks.

**Planned evidence**

- `evidence/RS05/RS05-T008/manifest.json`
- `evidence/RS05/RS05-T008/observations.json`

<a id="rs05-t009"></a>
### RS05-T009 — Builder interruption cannot switch partial LOD

**Category:** recovery. **Work:** RS05-W03, RS05-W05. **Result:** planned / not run.

**Preconditions**

- A current derivative exists and a candidate build has several zoom levels.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Crash the candidate before all levels validate.

**Observable pass assertions**

- The active release remains complete and compatible; failed candidate does not replace it.

**Planned evidence**

- `evidence/RS05/RS05-T009/manifest.json`
- `evidence/RS05/RS05-T009/observations.json`

<a id="rs05-t010"></a>
### RS05-T010 — Missing GEOS capability triggers explicit alternative

**Category:** negative. **Work:** RS05-W02. **Result:** planned / not run.

**Preconditions**

- The pinned runtime lacks a required coverage function/version.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run capability proof and build attempt.

**Observable pass assertions**

- No unsupported SQL is accepted; use a proven alternative or keep derivative activation blocked.

**Planned evidence**

- `evidence/RS05/RS05-T010/manifest.json`
- `evidence/RS05/RS05-T010/observations.json`

<a id="rs05-t011"></a>
### RS05-T011 — Dense coverage build meets quality and capacity budgets

**Category:** performance. **Work:** RS05-W03, RS05-W05. **Result:** planned / not run.

**Preconditions**

- Representative high-vertex neighbouring polygons and independent oracles exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure build/query/render resource use at the adopted scale.

**Observable pass assertions**

- Budget failures remain visible; dropping required borders or mutating canonical data is not an optimisation.

**Planned evidence**

- `evidence/RS05/RS05-T011/manifest.json`
- `evidence/RS05/RS05-T011/observations.json`

<a id="rs05-t012"></a>
### RS05-T012 — Rollback restores a coherent display set

**Category:** recovery. **Work:** RS05-W03, RS05-W05. **Result:** planned / not run.

**Preconditions**

- Two compatible derivative releases and old clients exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Activate candidate and roll back while panning.

**Observable pass assertions**

- Each session resolves one compatible style/derivative set; canonical queries and user edits stay intact.

**Planned evidence**

- `evidence/RS05/RS05-T012/manifest.json`
- `evidence/RS05/RS05-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
