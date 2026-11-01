# OG32 — Detailed validation

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P15-W05 | Every mandatory R has traceable passing result; designated owner can operate recovery | Not run |
| P15-W07 | No source feature silently dropped or declared complete from a plan; proposed semantic/performance changes and future activations explicitly identified | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P15-T001](#p15-t001) — Every core requirement and requested feature has evidence | data_quality | P15-W05, P15-W07 |
| [P15-T026](#p15-t026) — Incident owner executes runbook from evidence | recovery | P15-W05 |
| [P15-T029](#p15-t029) — Audit source semantics and unmet performance promises explicitly | data_quality | P15-W07 |
| [XC-T023](#xc-t023) — Final gate catches omitted core validation | negative | P03-W05, P03-W06, P08-W06, P15-W07 |
| [XC-T024](#xc-t024) — Lessons cannot be fabricated during planning | negative | P00-W05, P03-W01, P15-W07 |

## Reproducible procedures

<a id="p15-t001"></a>
### P15-T001 — Every core requirement and requested feature has evidence

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P15. **Work:** P15-W05, P15-W07. **Coverage:** R25, U45, U47.

**Preconditions**

- R01–R37 and U01–U52 mapping, actual execution evidence and explicit future/scope decisions exist.

**Procedure**

1. Traverse every core row to work package, scenario, raw run and reviewer; inspect future/blocked classifications.

**Observable pass assertions**

- No core feature is complete solely because plan/code/HTTP200 exists.
- Every required result is passing with stored evidence or a visible accepted scope amendment; missing source/feasibility remains an open launch gate.

**Planned evidence**

- `Planned: evidence/P15/P15-T001/manifest.json`
- `Planned: evidence/P15/P15-T001/final-requirement-feature-audit.json`

<a id="p15-t026"></a>
### P15-T026 — Incident owner executes runbook from evidence

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W05. **Coverage:** R24, R25, U45, U47.

**Preconditions**

- Designated operator did not author recovery script; realistic incident fixture and stored runbook exist.

**Procedure**

1. Have operator identify release, triage alert, restore/rollback and verify public/editor journeys.

**Observable pass assertions**

- Operator can complete recovery using documented access/dependencies within adopted budget.
- Runbook gaps become real issues with evidence; agent action counter does not trigger blind resets/data deletion.

**Planned evidence**

- `Planned: evidence/P15/P15-T026/manifest.json`
- `Planned: evidence/P15/P15-T026/operator-runbook-rehearsal.json`

<a id="p15-t029"></a>
### P15-T029 — Audit source semantics and unmet performance promises explicitly

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T029/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P15-W07. **Coverage:** R08, R09, R22, R25, R37, U16, U17, U18, U19, U39, U44, U47.

**Preconditions**

- Original semantics/target conflicts and feasibility decisions have named owners.

**Procedure**

1. Review exact adjacency vs proximity, partial routing controls, original performance goals and dataset counts against actual results.

**Observable pass assertions**

- No proposed semantic/target amendment silently replaces the original request as a pass.
- Unmet must-have feature remains failed/blocked or has explicit accepted scope decision; future source-dependent activation is visible.

**Planned evidence**

- `Planned: evidence/P15/P15-T029/manifest.json`
- `Planned: evidence/P15/P15-T029/source-contract-closeout.json`

<a id="xc-t023"></a>
### XC-T023 — Final gate catches omitted core validation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T023/manifest.json). **Category:** negative. **Stable milestone:** P15. **Work:** P03-W05, P03-W06, P08-W06, P15-W07. **Coverage:** R23, R25, U45, U46, U47.

**Preconditions**

- Use an isolated review copy of the task graph, never the accepted tracker.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Remove one CI/area/version-lock prerequisite or mark missing evidence as complete and run final closure review.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The exact orphan/missing evidence is reported and go-live preparation cannot pass.
- Future country/imagery activation is not accidentally promoted to a core prerequisite.

**Planned evidence**

- `evidence/P15/scenarios/XC-T023/manifest.json`
- `evidence/P15/scenarios/XC-T023/cross-service-trace.json`

<a id="xc-t024"></a>
### XC-T024 — Lessons cannot be fabricated during planning

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T024/manifest.json). **Category:** negative. **Stable milestone:** P15. **Work:** P00-W05, P03-W01, P15-W07. **Coverage:** R25, U47.

**Preconditions**

- Use isolated validation copies of a planned phase and an actually completed phase evidence record.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Test a premature lessons file, then a properly completed phase missing its required actual lessons handoff.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Planning validation flags premature creation and missing completed-phase closeout respectively.
- No fixture is created as a real project mistakes file; later phase instructions read only actual completed predecessor lessons.

**Planned evidence**

- `evidence/P15/scenarios/XC-T024/manifest.json`
- `evidence/P15/scenarios/XC-T024/cross-service-trace.json`

## Participating procedures owned elsewhere

- [P15-T024 — Independent client hosting and machine credential lifecycle](../OG29_SecurityAcceptance/validation.md#p15-t024); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [P15-T025 — Cross-browser language accessibility final gate](../OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t025); primary owner `OG31`. Coordinate inputs and evidence; execute once.
- [P15-T030 — Final recovery repeats critical journeys with current user edits](../OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t030); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
