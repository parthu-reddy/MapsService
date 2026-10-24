# RS06 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS06-W01 | Centre/radius identity is distinct from approximating polygon vertices | Not run |
| RS06-W02 | Boundaries and configured radius/error limits cannot be bypassed between samples | Not run |
| RS06-W03 | Mouse/touch/keyboard edits round-trip semantic shape under existing ACLs | Not run |
| RS06-W04 | Derivative geometry and optional semantic envelope are explicit and validated | Not run |
| RS06-W05 | No false precision, ownership bypass or silent conversion | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS06-T001](#rs06-t001) — Circle saves semantic centre and radius | happy_path | RS06-W01, RS06-W02, RS06-W03 |
| [RS06-T002](#rs06-t002) — Radius rejects invalid numeric values | negative | RS06-W01, RS06-W02 |
| [RS06-T003](#rs06-t003) — Configured radius boundary is exact | boundary | RS06-W02 |
| [RS06-T004](#rs06-t004) — Outside arc between samples is rejected | boundary | RS06-W02 |
| [RS06-T005](#rs06-t005) — Hole and multipart coverage are tested | data_quality | RS06-W02 |
| [RS06-T006](#rs06-t006) — High-latitude and larger-radius error is bounded | data_quality | RS06-W02, RS06-W04 |
| [RS06-T007](#rs06-t007) — Stale radius edit cannot overwrite new centre | concurrency | RS06-W03 |
| [RS06-T008](#rs06-t008) — Private circle follows every area ACL path | security | RS06-W03, RS06-W05 |
| [RS06-T009](#rs06-t009) — Polygon conversion is explicit | compatibility | RS06-W01, RS06-W03 |
| [RS06-T010](#rs06-t010) — GeoJSON round trip is honest | compatibility | RS06-W04 |
| [RS06-T011](#rs06-t011) — Keyboard and touch support radius entry | compatibility | RS06-W03, RS06-W05 |
| [RS06-T012](#rs06-t012) — Complexity and cancellation preserve existing state | recovery | RS06-W02, RS06-W05 |
| [RS06-T013](#rs06-t013) — Valid-looking circle semantics disagree with supplied polygon | data_quality | RS06-W05 |
| [RS06-T014](#rs06-t014) — Unproved circle coverage-error bound remains blocked | boundary | RS06-W05 |

## Reproducible procedures

<a id="rs06-t001"></a>
### RS06-T001 — Circle saves semantic centre and radius

**Category:** happy_path. **Work:** RS06-W01, RS06-W02, RS06-W03. **Result:** planned / not run.

**Preconditions**

- A known covered centre and radius fixture has independent geodesic points.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Create, reload and edit the circle.

**Observable pass assertions**

- Semantic values/revision remain stable; the polygon is labelled as a derivative.

**Planned evidence**

- `evidence/RS06/RS06-T001/manifest.json`
- `evidence/RS06/RS06-T001/observations.json`

<a id="rs06-t002"></a>
### RS06-T002 — Radius rejects invalid numeric values

**Category:** negative. **Work:** RS06-W01, RS06-W02. **Result:** planned / not run.

**Preconditions**

- Raw JSON/form radius input is available.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Submit zero, negative, NaN/Infinity tokens, overflow and wrong units.

**Observable pass assertions**

- Baseline numeric/error contracts apply; no unsafe or ambiguous radius is stored.

**Planned evidence**

- `evidence/RS06/RS06-T002/manifest.json`
- `evidence/RS06/RS06-T002/observations.json`

<a id="rs06-t003"></a>
### RS06-T003 — Configured radius boundary is exact

**Category:** boundary. **Work:** RS06-W02. **Result:** planned / not run.

**Preconditions**

- Minimum/maximum radius and fake fixture values are frozen.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Submit limit minus one unit, limit and limit plus one.

**Observable pass assertions**

- Acceptance matches the adopted boundary without clamping or truncation.

**Planned evidence**

- `evidence/RS06/RS06-T003/manifest.json`
- `evidence/RS06/RS06-T003/observations.json`

<a id="rs06-t004"></a>
### RS06-T004 — Outside arc between samples is rejected

**Category:** boundary. **Work:** RS06-W02. **Result:** planned / not run.

**Preconditions**

- A coverage notch intersects the true circle between display sample vertices.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt save using a coarse display approximation.

**Observable pass assertions**

- An inscribed polygon cannot create a false covered-circle pass; the proof detects or conservatively rejects it.

**Planned evidence**

- `evidence/RS06/RS06-T004/manifest.json`
- `evidence/RS06/RS06-T004/observations.json`

<a id="rs06-t005"></a>
### RS06-T005 — Hole and multipart coverage are tested

**Category:** data_quality. **Work:** RS06-W02. **Result:** planned / not run.

**Preconditions**

- Supported coverage includes a hole and separated islands.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Place circles touching/crossing each boundary case.

**Observable pass assertions**

- Declared boundary semantics hold; centre-inside alone cannot admit an outside circumference.

**Planned evidence**

- `evidence/RS06/RS06-T005/manifest.json`
- `evidence/RS06/RS06-T005/observations.json`

<a id="rs06-t006"></a>
### RS06-T006 — High-latitude and larger-radius error is bounded

**Category:** data_quality. **Work:** RS06-W02, RS06-W04. **Result:** planned / not run.

**Preconditions**

- Independent geodesic reference points span the allowed latitude/radius range.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Derive and measure polygons at each supported level.

**Observable pass assertions**

- Recorded approximation error remains within the declared bound and units.

**Planned evidence**

- `evidence/RS06/RS06-T006/manifest.json`
- `evidence/RS06/RS06-T006/observations.json`

<a id="rs06-t007"></a>
### RS06-T007 — Stale radius edit cannot overwrite new centre

**Category:** concurrency. **Work:** RS06-W03. **Result:** planned / not run.

**Preconditions**

- Two editors hold one circle ETag.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Edit centre and radius concurrently.

**Observable pass assertions**

- One current revision commits; the stale edit gets 412 and retains a recoverable draft.

**Planned evidence**

- `evidence/RS06/RS06-T007/manifest.json`
- `evidence/RS06/RS06-T007/observations.json`

<a id="rs06-t008"></a>
### RS06-T008 — Private circle follows every area ACL path

**Category:** security. **Work:** RS06-W03, RS06-W05. **Result:** planned / not run.

**Preconditions**

- A private circle belongs to editor A.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Probe API, overlay, search, export and history as B/anonymous.

**Observable pass assertions**

- Existing resource grants are enforced; semantic centre/radius are private content too.

**Planned evidence**

- `evidence/RS06/RS06-T008/manifest.json`
- `evidence/RS06/RS06-T008/observations.json`

<a id="rs06-t009"></a>
### RS06-T009 — Polygon conversion is explicit

**Category:** compatibility. **Work:** RS06-W01, RS06-W03. **Result:** planned / not run.

**Preconditions**

- A circle is loaded into a vertex editor.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Move an individual derived vertex or choose convert-to-polygon.

**Observable pass assertions**

- No silent mismatch between stored radius and geometry; explicit conversion creates a documented new revision.

**Planned evidence**

- `evidence/RS06/RS06-T009/manifest.json`
- `evidence/RS06/RS06-T009/observations.json`

<a id="rs06-t010"></a>
### RS06-T010 — GeoJSON round trip is honest

**Category:** compatibility. **Work:** RS06-W04. **Result:** planned / not run.

**Preconditions**

- Application and third-party exports contain circle-like properties.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Export/reimport; forge owner and invalid semantic fields.

**Observable pass assertions**

- Validated application semantics round-trip; untrusted properties cannot forge ownership or bypass geometric validation.

**Planned evidence**

- `evidence/RS06/RS06-T010/manifest.json`
- `evidence/RS06/RS06-T010/observations.json`

<a id="rs06-t011"></a>
### RS06-T011 — Keyboard and touch support radius entry

**Category:** compatibility. **Work:** RS06-W03, RS06-W05. **Result:** planned / not run.

**Preconditions**

- Supported device/input matrix exists.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Create/change centre and radius without precise pointer dragging.

**Observable pass assertions**

- Forms, units, errors and focus expose an accessible alternative.

**Planned evidence**

- `evidence/RS06/RS06-T011/manifest.json`
- `evidence/RS06/RS06-T011/observations.json`

<a id="rs06-t012"></a>
### RS06-T012 — Complexity and cancellation preserve existing state

**Category:** recovery. **Work:** RS06-W02, RS06-W05. **Result:** planned / not run.

**Preconditions**

- A large-radius request reaches a derivation budget and current revision exists.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Cancel or exceed derivation complexity.

**Observable pass assertions**

- Work is bounded; no partial circle revision or false save success occurs.

**Planned evidence**

- `evidence/RS06/RS06-T012/manifest.json`
- `evidence/RS06/RS06-T012/observations.json`

<a id="rs06-t013"></a>
### RS06-T013 — Valid-looking circle semantics disagree with supplied polygon

**Category:** data_quality. **Work:** RS06-W05. **Result:** planned / not run.

**Preconditions**

- An import carries an admitted circle envelope but a polygon derived from a different radius or centre.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Reimport with current permissions; repeat with an unknown semantic/derivation revision.

**Observable pass assertions**

- The importer rejects ambiguity or requires explicit reviewed conversion; it cannot silently choose whichever representation passes coverage. Original submitted bytes remain attributable.

**Planned evidence**

- `evidence/RS06/RS06-T013/manifest.json`
- `evidence/RS06/RS06-T013/observations.json`

<a id="rs06-t014"></a>
### RS06-T014 — Unproved circle coverage-error bound remains blocked

**Category:** boundary. **Work:** RS06-W05. **Result:** planned / not run.

**Preconditions**

- A coverage notch intersects a true circle arc between coarse display sample points, and no valid conservative bound is available.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Attempt whole-circle admission using the inscribed derivative only.

**Observable pass assertions**

- Admission is rejected or explicitly unproved; point/vertex sampling is not treated as complete circle coverage.

**Planned evidence**

- `evidence/RS06/RS06-T014/manifest.json`
- `evidence/RS06/RS06-T014/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
