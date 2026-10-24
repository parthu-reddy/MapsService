# RS13 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS13-W01 | Revision, permitted use and independent official vectors are captured | Not run |
| RS13-W02 | Invalid identifiers and unsupported extent fail explicitly | Not run |
| RS13-W03 | Six-digit PIN and digital-address dispatch remain distinct | Not run |
| RS13-W04 | Cell interpretation is honest and protected location semantics apply | Not run |
| RS13-W05 | Activation has actual codec evidence and rollback path | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS13-T001](#rs13-t001) — Official encode and decode vectors pass | happy_path | RS13-W01, RS13-W02 |
| [RS13-T002](#rs13-t002) — Six-digit PIN never enters DIGIPIN codec | compatibility | RS13-W02, RS13-W03 |
| [RS13-T003](#rs13-t003) — Invalid alphabet length and format are rejected | negative | RS13-W02 |
| [RS13-T004](#rs13-t004) — Coordinate extent and nonfinite values fail | boundary | RS13-W02, RS13-W04 |
| [RS13-T005](#rs13-t005) — Cell boundary convention is stable | boundary | RS13-W02, RS13-W05 |
| [RS13-T006](#rs13-t006) — Decoded cell is not authoritative address | data_quality | RS13-W03, RS13-W04 |
| [RS13-T007](#rs13-t007) — Local codec works without public runtime service | compatibility | RS13-W02, RS13-W05 |
| [RS13-T008](#rs13-t008) — Location-bearing codes are redacted | security | RS13-W04 |
| [RS13-T009](#rs13-t009) — No automatic location capture occurs | security | RS13-W03, RS13-W04 |
| [RS13-T010](#rs13-t010) — Algorithm revision change is explicit | compatibility | RS13-W01, RS13-W05 |
| [RS13-T011](#rs13-t011) — Missing licence or official vectors blocks activation | data_quality | RS13-W01, RS13-W05 |
| [RS13-T012](#rs13-t012) — Disable digital feature without affecting core | recovery | RS13-W03, RS13-W05 |

## Reproducible procedures

<a id="rs13-t001"></a>
### RS13-T001 — Official encode and decode vectors pass

**Category:** happy_path. **Work:** RS13-W01, RS13-W02. **Result:** planned / not run.

**Preconditions**

- Pinned official vectors and independent reference outputs exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Encode coordinates and decode code samples.

**Observable pass assertions**

- Outputs match the adopted revision and documented cell/representative-point convention.

**Planned evidence**

- `evidence/RS13/RS13-T001/manifest.json`
- `evidence/RS13/RS13-T001/observations.json`

<a id="rs13-t002"></a>
### RS13-T002 — Six-digit PIN never enters DIGIPIN codec

**Category:** compatibility. **Work:** RS13-W02, RS13-W03. **Result:** planned / not run.

**Preconditions**

- Inputs include postal PIN, coordinates and a valid digital address.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Submit each through combined search.

**Observable pass assertions**

- Typed dispatch is unambiguous; postal results remain independent of digital-code support.

**Planned evidence**

- `evidence/RS13/RS13-T002/manifest.json`
- `evidence/RS13/RS13-T002/observations.json`

<a id="rs13-t003"></a>
### RS13-T003 — Invalid alphabet length and format are rejected

**Category:** negative. **Work:** RS13-W02. **Result:** planned / not run.

**Preconditions**

- Malformed, ambiguous and oversized code strings exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run all boundary/normalisation variants.

**Observable pass assertions**

- Only the documented official format is accepted; no guessed character correction changes location silently.

**Planned evidence**

- `evidence/RS13/RS13-T003/manifest.json`
- `evidence/RS13/RS13-T003/observations.json`

<a id="rs13-t004"></a>
### RS13-T004 — Coordinate extent and nonfinite values fail

**Category:** boundary. **Work:** RS13-W02, RS13-W04. **Result:** planned / not run.

**Preconditions**

- Fixtures cross the pinned codec extent and platform coverage.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Encode inside/on/outside and nonfinite coordinates.

**Observable pass assertions**

- Codec validity and platform admission have separate explicit outcomes.

**Planned evidence**

- `evidence/RS13/RS13-T004/manifest.json`
- `evidence/RS13/RS13-T004/observations.json`

<a id="rs13-t005"></a>
### RS13-T005 — Cell boundary convention is stable

**Category:** boundary. **Work:** RS13-W02, RS13-W05. **Result:** planned / not run.

**Preconditions**

- Known points lie on and near cell boundaries.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Encode/decode using independent test precision.

**Observable pass assertions**

- Boundary ownership follows the specification; round trips are compared as cell membership rather than identical original coordinate.

**Planned evidence**

- `evidence/RS13/RS13-T005/manifest.json`
- `evidence/RS13/RS13-T005/observations.json`

<a id="rs13-t006"></a>
### RS13-T006 — Decoded cell is not authoritative address

**Category:** data_quality. **Work:** RS13-W03, RS13-W04. **Result:** planned / not run.

**Preconditions**

- A valid code has no known legal street/house address.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Open the result and use it as a route endpoint.

**Observable pass assertions**

- UI states digital cell reference/precision; postal/house/address facts are not invented.

**Planned evidence**

- `evidence/RS13/RS13-T006/manifest.json`
- `evidence/RS13/RS13-T006/observations.json`

<a id="rs13-t007"></a>
### RS13-T007 — Local codec works without public runtime service

**Category:** compatibility. **Work:** RS13-W02, RS13-W05. **Result:** planned / not run.

**Preconditions**

- Codec assets are locally available.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Disable external network and run permitted local encode/decode.

**Observable pass assertions**

- Pure codec behaviour works as specified; full map/search availability is not falsely promised offline.

**Planned evidence**

- `evidence/RS13/RS13-T007/manifest.json`
- `evidence/RS13/RS13-T007/observations.json`

<a id="rs13-t008"></a>
### RS13-T008 — Location-bearing codes are redacted

**Category:** security. **Work:** RS13-W04. **Result:** planned / not run.

**Preconditions**

- A private resource contains a canary digital code.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect telemetry, errors, suggestions and generated public links.

**Observable pass assertions**

- Code is treated as potentially sensitive linked location data; no default public or log leakage.

**Planned evidence**

- `evidence/RS13/RS13-T008/manifest.json`
- `evidence/RS13/RS13-T008/observations.json`

<a id="rs13-t009"></a>
### RS13-T009 — No automatic location capture occurs

**Category:** security. **Work:** RS13-W03, RS13-W04. **Result:** planned / not run.

**Preconditions**

- A visitor has not granted location permission.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Open digital-address UI and decline permission.

**Observable pass assertions**

- Manual input remains usable; no watch or background trace starts.

**Planned evidence**

- `evidence/RS13/RS13-T009/manifest.json`
- `evidence/RS13/RS13-T009/observations.json`

<a id="rs13-t010"></a>
### RS13-T010 — Algorithm revision change is explicit

**Category:** compatibility. **Work:** RS13-W01, RS13-W05. **Result:** planned / not run.

**Preconditions**

- A candidate official revision has different validation/vector outcomes.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Preview an upgrade and inspect persisted identifiers.

**Observable pass assertions**

- Version/compatibility review occurs; old data is not silently reinterpreted.

**Planned evidence**

- `evidence/RS13/RS13-T010/manifest.json`
- `evidence/RS13/RS13-T010/observations.json`

<a id="rs13-t011"></a>
### RS13-T011 — Missing licence or official vectors blocks activation

**Category:** data_quality. **Work:** RS13-W01, RS13-W05. **Result:** planned / not run.

**Preconditions**

- Only a third-party implementation exists without admitted official evidence.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Prepare the activation decision.

**Observable pass assertions**

- Optional feature remains pending; six-digit postal engineering can continue.

**Planned evidence**

- `evidence/RS13/RS13-T011/manifest.json`
- `evidence/RS13/RS13-T011/observations.json`

<a id="rs13-t012"></a>
### RS13-T012 — Disable digital feature without affecting core

**Category:** recovery. **Work:** RS13-W03, RS13-W05. **Result:** planned / not run.

**Preconditions**

- Core postal/search routes and optional codec are active in an isolated fixture.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Withdraw codec capability after a failed check.

**Observable pass assertions**

- Core map/PIN/search works; unavailable codec UI is honest and no dependency silently replaces postal data.

**Planned evidence**

- `evidence/RS13/RS13-T012/manifest.json`
- `evidence/RS13/RS13-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
