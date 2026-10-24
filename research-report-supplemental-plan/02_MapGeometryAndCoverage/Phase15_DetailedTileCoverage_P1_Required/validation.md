# RS15 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS15-W01 | Every public layer/zoom has an explicit geographic data policy | Not run |
| RS15-W02 | Processing references cannot expand detailed public payload | Not run |
| RS15-W03 | Direct clients, filters and exports see the same admitted detail | Not run |
| RS15-W04 | Bbox overlap cannot mask outside detailed features | Not run |
| RS15-W05 | No canonical mutation or hidden outside-detail bypass | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS15-T001](#rs15-t001) — Boundary tile contains only permitted detailed geometry | happy_path | RS15-W01, RS15-W02, RS15-W04 |
| [RS15-T002](#rs15-t002) — Coarse world context is explicitly classified | compatibility | RS15-W01, RS15-W03 |
| [RS15-T003](#rs15-t003) — Coverage holes exclude detailed payload | boundary | RS15-W02, RS15-W04 |
| [RS15-T004](#rs15-t004) — Islands and disconnected parts retain allowed detail | data_quality | RS15-W02, RS15-W04 |
| [RS15-T005](#rs15-t005) — Processing buffer does not leak extra roads | security | RS15-W02 |
| [RS15-T006](#rs15-t006) — Dynamic filter cannot bypass geographic policy | security | RS15-W03 |
| [RS15-T007](#rs15-t007) — Independent PMTiles client sees the same policy | compatibility | RS15-W03, RS15-W04 |
| [RS15-T008](#rs15-t008) — Clipping precision is declared at edge and corner | boundary | RS15-W02, RS15-W04 |
| [RS15-T009](#rs15-t009) — Canonical postal and route geometry are unchanged | data_quality | RS15-W02, RS15-W05 |
| [RS15-T010](#rs15-t010) — Coverage revision cannot mix with old detailed tiles | concurrency | RS15-W03, RS15-W05 |
| [RS15-T011](#rs15-t011) — Missing approved coverage blocks production detail | negative | RS15-W01, RS15-W05 |
| [RS15-T012](#rs15-t012) — Dense clipping cost cannot drop required features silently | performance | RS15-W02, RS15-W05 |
| [RS15-T013](#rs15-t013) — Unsimplified detail path has a valid conditional branch | compatibility | RS15-W05 |
| [RS15-T014](#rs15-t014) — Simplified detail path cannot skip shared-border proof | negative | RS15-W05 |
| [RS15-T015](#rs15-t015) — Postal canonical geometry crosses the detailed display mask | data_quality | RS15-W05 |
| [RS15-T016](#rs15-t016) — Geographic mask cannot authorise private overlay data | security | RS15-W05 |

## Reproducible procedures

<a id="rs15-t001"></a>
### RS15-T001 — Boundary tile contains only permitted detailed geometry

**Category:** happy_path. **Work:** RS15-W01, RS15-W02, RS15-W04. **Result:** planned / not run.

**Preconditions**

- A tile crosses approved coverage and contains known inside/outside roads.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Build and decode detailed layers.

**Observable pass assertions**

- Outside detailed fragments/properties are absent under the admitted precision policy; tile bbox overlap is not sufficient.

**Planned evidence**

- `evidence/RS15/RS15-T001/manifest.json`
- `evidence/RS15/RS15-T001/observations.json`

<a id="rs15-t002"></a>
### RS15-T002 — Coarse world context is explicitly classified

**Category:** compatibility. **Work:** RS15-W01, RS15-W03. **Result:** planned / not run.

**Preconditions**

- Low-zoom global context and detailed layers coexist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect low/high zoom decoded content and capability labels.

**Observable pass assertions**

- Permitted context does not imply outside routing/search/postal support or detailed-data admission.

**Planned evidence**

- `evidence/RS15/RS15-T002/manifest.json`
- `evidence/RS15/RS15-T002/observations.json`

<a id="rs15-t003"></a>
### RS15-T003 — Coverage holes exclude detailed payload

**Category:** boundary. **Work:** RS15-W02, RS15-W04. **Result:** planned / not run.

**Preconditions**

- Coverage has a hole with dense outside detail.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Request containing tiles and archives directly.

**Observable pass assertions**

- Hole detail is excluded consistently, not merely hidden by map style.

**Planned evidence**

- `evidence/RS15/RS15-T003/manifest.json`
- `evidence/RS15/RS15-T003/observations.json`

<a id="rs15-t004"></a>
### RS15-T004 — Islands and disconnected parts retain allowed detail

**Category:** data_quality. **Work:** RS15-W02, RS15-W04. **Result:** planned / not run.

**Preconditions**

- Approved coverage includes small islands and enclaves.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Build/review representative border tiles.

**Observable pass assertions**

- Allowed components remain present; a coarse bbox or mainland-only mask cannot discard them.

**Planned evidence**

- `evidence/RS15/RS15-T004/manifest.json`
- `evidence/RS15/RS15-T004/observations.json`

<a id="rs15-t005"></a>
### RS15-T005 — Processing buffer does not leak extra roads

**Category:** security. **Work:** RS15-W02. **Result:** planned / not run.

**Preconditions**

- Buffered graph/OSM input contains outside reference ways.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Decode public basemap derivatives.

**Observable pass assertions**

- Reference completeness is retained internally without exposing prohibited detailed payload.

**Planned evidence**

- `evidence/RS15/RS15-T005/manifest.json`
- `evidence/RS15/RS15-T005/observations.json`

<a id="rs15-t006"></a>
### RS15-T006 — Dynamic filter cannot bypass geographic policy

**Category:** security. **Work:** RS15-W03. **Result:** planned / not run.

**Preconditions**

- Public MVT endpoints accept highway/state/category filters.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Change filter order, unknown values and source identifiers.

**Observable pass assertions**

- Every admitted detailed response is coverage scoped; query parameters cannot disable it.

**Planned evidence**

- `evidence/RS15/RS15-T006/manifest.json`
- `evidence/RS15/RS15-T006/observations.json`

<a id="rs15-t007"></a>
### RS15-T007 — Independent PMTiles client sees the same policy

**Category:** compatibility. **Work:** RS15-W03, RS15-W04. **Result:** planned / not run.

**Preconditions**

- A public immutable archive is served to a second-origin range client.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Read boundary tiles without application helpers.

**Observable pass assertions**

- Archive content itself enforces policy; client-side clipping cannot be the only control.

**Planned evidence**

- `evidence/RS15/RS15-T007/manifest.json`
- `evidence/RS15/RS15-T007/observations.json`

<a id="rs15-t008"></a>
### RS15-T008 — Clipping precision is declared at edge and corner

**Category:** boundary. **Work:** RS15-W02, RS15-W04. **Result:** planned / not run.

**Preconditions**

- Known lines/polygons cross tile corners and the coverage edge.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect canonical-to-display clipping and MVT rounding.

**Observable pass assertions**

- Within adopted precision, no unexplained gaps or whole outside detailed features appear.

**Planned evidence**

- `evidence/RS15/RS15-T008/manifest.json`
- `evidence/RS15/RS15-T008/observations.json`

<a id="rs15-t009"></a>
### RS15-T009 — Canonical postal and route geometry are unchanged

**Category:** data_quality. **Work:** RS15-W02, RS15-W05. **Result:** planned / not run.

**Preconditions**

- Canonical source hashes and exact adjacency are recorded.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Build and activate permitted tile derivatives.

**Observable pass assertions**

- Display enforcement does not change canonical hashes/topology or falsely expand supported operations.

**Planned evidence**

- `evidence/RS15/RS15-T009/manifest.json`
- `evidence/RS15/RS15-T009/observations.json`

<a id="rs15-t010"></a>
### RS15-T010 — Coverage revision cannot mix with old detailed tiles

**Category:** concurrency. **Work:** RS15-W03, RS15-W05. **Result:** planned / not run.

**Preconditions**

- A new admitted coverage policy changes a border.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Switch candidate coverage/style/archive sets with concurrent requests.

**Observable pass assertions**

- Only compatible complete sets activate; disallowed stale detail is not presented as the current profile.

**Planned evidence**

- `evidence/RS15/RS15-T010/manifest.json`
- `evidence/RS15/RS15-T010/observations.json`

<a id="rs15-t011"></a>
### RS15-T011 — Missing approved coverage blocks production detail

**Category:** negative. **Work:** RS15-W01, RS15-W05. **Result:** planned / not run.

**Preconditions**

- Only a synthetic or unlicensed coverage source exists.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Prepare production tile activation.

**Observable pass assertions**

- The actual source/rights gate remains blocked; synthetic display does not establish authoritative India detail.

**Planned evidence**

- `evidence/RS15/RS15-T011/manifest.json`
- `evidence/RS15/RS15-T011/observations.json`

<a id="rs15-t012"></a>
### RS15-T012 — Dense clipping cost cannot drop required features silently

**Category:** performance. **Work:** RS15-W02, RS15-W05. **Result:** planned / not run.

**Preconditions**

- A representative dense border tile has an independent permitted-feature oracle.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure build/serve cost and simulate timeout.

**Observable pass assertions**

- Quality and explicit failure gates remain; no silent feature cap or approximate mask is counted as compliance.

**Planned evidence**

- `evidence/RS15/RS15-T012/manifest.json`
- `evidence/RS15/RS15-T012/observations.json`

<a id="rs15-t013"></a>
### RS15-T013 — Unsimplified detail path has a valid conditional branch

**Category:** compatibility. **Work:** RS15-W05. **Result:** planned / not run.

**Preconditions**

- The activated detail profile uses canonical/full-resolution polygon boundaries without shared simplification and has reviewed quality/capacity evidence.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Evaluate the RS05→RS15 dependency and record applicability.

**Observable pass assertions**

- The conditional edge is inactive with an explicit reason; RS15 still needs full coverage/decoded-payload proof. RS05 is not falsely marked implemented.

**Planned evidence**

- `evidence/RS15/RS15-T013/manifest.json`
- `evidence/RS15/RS15-T013/observations.json`

<a id="rs15-t014"></a>
### RS15-T014 — Simplified detail path cannot skip shared-border proof

**Category:** negative. **Work:** RS15-W05. **Result:** planned / not run.

**Preconditions**

- The detail profile actually uses simplified adjacent polygon derivatives.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Attempt activation without accepted shared-border derivative evidence.

**Observable pass assertions**

- The conditional edge is active and missing RS05 acceptance blocks that profile.

**Planned evidence**

- `evidence/RS15/RS15-T014/manifest.json`
- `evidence/RS15/RS15-T014/observations.json`

<a id="rs15-t015"></a>
### RS15-T015 — Postal canonical geometry crosses the detailed display mask

**Category:** data_quality. **Work:** RS15-W05. **Result:** planned / not run.

**Preconditions**

- An immutable admitted/review candidate postal polygon extends beyond a proposed detailed-display mask; original hash and exact-neighbour fixtures are retained.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Attempt public canonical geometry/inline-neighbour output and detailed-tile publication before resolving the source-policy conflict.

**Observable pass assertions**

- Canonical source geometry is not silently clipped or replaced. Admission/output policy remains explicitly gated until resolved; internal exact topology is preserved and a display-only derivative is clearly separate.

**Planned evidence**

- `evidence/RS15/RS15-T015/manifest.json`
- `evidence/RS15/RS15-T015/observations.json`

<a id="rs15-t016"></a>
### RS15-T016 — Geographic mask cannot authorise private overlay data

**Category:** security. **Work:** RS15-W05. **Result:** planned / not run.

**Preconditions**

- A private area lies fully inside permitted detailed display coverage and editor B has no grant.
- Real feature/fixtures and a recorded invocation are required before execution; these procedures are planned and not executed.

**Actions**

1. Request clipped overlay/API/export as B; warm caches as A and retry.

**Observable pass assertions**

- Inside-coverage geometry stays private; both geographic and resource-authorisation rules apply, with no public-cache bypass.

**Planned evidence**

- `evidence/RS15/RS15-T016/manifest.json`
- `evidence/RS15/RS15-T016/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
