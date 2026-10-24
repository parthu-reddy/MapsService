# RS08 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS08-W01 | Supported classes/languages and quality/cost targets are frozen | Not run |
| RS08-W02 | Source releases and actor grants stay isolated | Not run |
| RS08-W03 | Exact parsing, coverage, deduplication and limits are explicit | Not run |
| RS08-W04 | Keyboard/IME/mobile and stale-query behaviour are correct | Not run |
| RS08-W05 | Activation is backed by actual index evidence | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS08-T001](#rs08-t001) — Exact PIN and coordinates outrank fuzzy suggestions | happy_path | RS08-W01, RS08-W03 |
| [RS08-T002](#rs08-t002) — IME composition is not queried prematurely | compatibility | RS08-W04 |
| [RS08-T003](#rs08-t003) — Older prefix response is discarded | concurrency | RS08-W03, RS08-W04 |
| [RS08-T004](#rs08-t004) — Private canary is absent from public index | security | RS08-W02 |
| [RS08-T005](#rs08-t005) — Revoked user cannot replay private suggestion cursor | security | RS08-W02, RS08-W03 |
| [RS08-T006](#rs08-t006) — Short long and excessive fuzzy queries are bounded | boundary | RS08-W01, RS08-W03 |
| [RS08-T007](#rs08-t007) — Unicode normalisation preserves identity | data_quality | RS08-W01, RS08-W03 |
| [RS08-T008](#rs08-t008) — Outside coverage suggestions are removed | boundary | RS08-W03 |
| [RS08-T009](#rs08-t009) — Index outage retains core submit search | recovery | RS08-W03, RS08-W05 |
| [RS08-T010](#rs08-t010) — Rebuild switches compatible index atomically | recovery | RS08-W02, RS08-W05 |
| [RS08-T011](#rs08-t011) — Prefix relevance is measured independently | data_quality | RS08-W01, RS08-W05 |
| [RS08-T012](#rs08-t012) — Hotspot and abuse preserve latency accounting | performance | RS08-W03, RS08-W05 |

## Reproducible procedures

<a id="rs08-t001"></a>
### RS08-T001 — Exact PIN and coordinates outrank fuzzy suggestions

**Category:** happy_path. **Work:** RS08-W01, RS08-W03. **Result:** planned / not run.

**Preconditions**

- Corpus contains exact codes/coordinates and similarly spelled names.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Enter each exact form and a general prefix.

**Observable pass assertions**

- Correct dispatcher handles exact forms; fuzzy ranking cannot reinterpret a coordinate or PIN.

**Planned evidence**

- `evidence/RS08/RS08-T001/manifest.json`
- `evidence/RS08/RS08-T001/observations.json`

<a id="rs08-t002"></a>
### RS08-T002 — IME composition is not queried prematurely

**Category:** compatibility. **Work:** RS08-W04. **Result:** planned / not run.

**Preconditions**

- A supported Indic-script IME is available.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Compose, revise and commit a multi-character string.

**Observable pass assertions**

- Only intended committed/debounced queries execute; keyboard selection and labels remain usable.

**Planned evidence**

- `evidence/RS08/RS08-T002/manifest.json`
- `evidence/RS08/RS08-T002/observations.json`

<a id="rs08-t003"></a>
### RS08-T003 — Older prefix response is discarded

**Category:** concurrency. **Work:** RS08-W03, RS08-W04. **Result:** planned / not run.

**Preconditions**

- Slow q1 and fast q2 overlap.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Deliver q1 last after q2 results.

**Observable pass assertions**

- The newest query generation alone controls suggestions.

**Planned evidence**

- `evidence/RS08/RS08-T003/manifest.json`
- `evidence/RS08/RS08-T003/observations.json`

<a id="rs08-t004"></a>
### RS08-T004 — Private canary is absent from public index

**Category:** security. **Work:** RS08-W02. **Result:** planned / not run.

**Preconditions**

- An editor-private named area overlaps public POIs.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect built public index and anonymous suggestions.

**Observable pass assertions**

- Neither private text nor existence leaks; private suggestions require current grants.

**Planned evidence**

- `evidence/RS08/RS08-T004/manifest.json`
- `evidence/RS08/RS08-T004/observations.json`

<a id="rs08-t005"></a>
### RS08-T005 — Revoked user cannot replay private suggestion cursor

**Category:** security. **Work:** RS08-W02, RS08-W03. **Result:** planned / not run.

**Preconditions**

- A valid user previously received private suggestions.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Revoke access and replay result/cursor/cache paths.

**Observable pass assertions**

- Current authorisation denies or removes private projections, including cached payloads.

**Planned evidence**

- `evidence/RS08/RS08-T005/manifest.json`
- `evidence/RS08/RS08-T005/observations.json`

<a id="rs08-t006"></a>
### RS08-T006 — Short long and excessive fuzzy queries are bounded

**Category:** boundary. **Work:** RS08-W01, RS08-W03. **Result:** planned / not run.

**Preconditions**

- Adopted prefix/token/edit-distance limits are fixed.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Send empty, limit-minus-one, limit and over-limit inputs.

**Observable pass assertions**

- Documented empty/minimum behaviour and explicit errors prevent unbounded scans.

**Planned evidence**

- `evidence/RS08/RS08-T006/manifest.json`
- `evidence/RS08/RS08-T006/observations.json`

<a id="rs08-t007"></a>
### RS08-T007 — Unicode normalisation preserves identity

**Category:** data_quality. **Work:** RS08-W01, RS08-W03. **Result:** planned / not run.

**Preconditions**

- Reviewed mixed-script/transliterated names and near-collisions exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Search canonical/alternate forms and inspect display labels.

**Observable pass assertions**

- Matching follows documented normalisation; stored/display text is not silently rewritten or merged.

**Planned evidence**

- `evidence/RS08/RS08-T007/manifest.json`
- `evidence/RS08/RS08-T007/observations.json`

<a id="rs08-t008"></a>
### RS08-T008 — Outside coverage suggestions are removed

**Category:** boundary. **Work:** RS08-W03. **Result:** planned / not run.

**Preconditions**

- Index contains an admitted processing-buffer place beyond product coverage.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Search its prefix and a boundary point.

**Observable pass assertions**

- Coverage post-filter is authoritative; ranking/country hints cannot expand supported operations.

**Planned evidence**

- `evidence/RS08/RS08-T008/manifest.json`
- `evidence/RS08/RS08-T008/observations.json`

<a id="rs08-t009"></a>
### RS08-T009 — Index outage retains core submit search

**Category:** recovery. **Work:** RS08-W03, RS08-W05. **Result:** planned / not run.

**Preconditions**

- Prefix index fails while local full search is healthy.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Type, submit query and restore the index.

**Observable pass assertions**

- UI reports prefix unavailability or documented fallback without pretending fuzzy quality passed.

**Planned evidence**

- `evidence/RS08/RS08-T009/manifest.json`
- `evidence/RS08/RS08-T009/observations.json`

<a id="rs08-t010"></a>
### RS08-T010 — Rebuild switches compatible index atomically

**Category:** recovery. **Work:** RS08-W02, RS08-W05. **Result:** planned / not run.

**Preconditions**

- Index releases I1/I2 and current source metadata exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Crash a rebuild and then activate a valid candidate.

**Observable pass assertions**

- Partial index cannot replace I1; result source/date/version and compatibility remain explicit.

**Planned evidence**

- `evidence/RS08/RS08-T010/manifest.json`
- `evidence/RS08/RS08-T010/observations.json`

<a id="rs08-t011"></a>
### RS08-T011 — Prefix relevance is measured independently

**Category:** data_quality. **Work:** RS08-W01, RS08-W05. **Result:** planned / not run.

**Preconditions**

- A reviewed prefix corpus stratifies language/geography/typos.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Run evaluation and retain failures by stratum.

**Observable pass assertions**

- Basic submit-search corpus results cannot substitute; unsupported scripts/classes remain labelled unavailable.

**Planned evidence**

- `evidence/RS08/RS08-T011/manifest.json`
- `evidence/RS08/RS08-T011/observations.json`

<a id="rs08-t012"></a>
### RS08-T012 — Hotspot and abuse preserve latency accounting

**Category:** performance. **Work:** RS08-W03, RS08-W05. **Result:** planned / not run.

**Preconditions**

- Rated prefix workload includes repeated hot names and unique adversarial inputs.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Measure cold/warm/hotspot/overload cases.

**Observable pass assertions**

- Percentiles include timeout/drop/error accounting; rate limits and bounded queries protect other map functions.

**Planned evidence**

- `evidence/RS08/RS08-T012/manifest.json`
- `evidence/RS08/RS08-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
