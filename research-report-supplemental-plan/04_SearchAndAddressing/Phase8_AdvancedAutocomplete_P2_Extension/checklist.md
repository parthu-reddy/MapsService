# RS08 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS08-W01 — Define prefix semantics, corpus and index evaluation**
  - [ ] Acceptance: Supported classes/languages and quality/cost targets are frozen.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS08-W02 — Build owned public prefix index and separate private projection**
  - [ ] Acceptance: Source releases and actor grants stay isolated.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS08-W03 — Implement bounded API, cancellation and ranking**
  - [ ] Acceptance: Exact parsing, coverage, deduplication and limits are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS08-W04 — Implement accessible IME-aware suggestion UI**
  - [ ] Acceptance: Keyboard/IME/mobile and stale-query behaviour are correct.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS08-W05 — Run independent quality/load/privacy and rebuild acceptance**
  - [ ] Acceptance: Activation is backed by actual index evidence.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS08-T001` — Exact PIN and coordinates outrank fuzzy suggestions; execute all stated variants.
- [ ] `RS08-T002` — IME composition is not queried prematurely; execute all stated variants.
- [ ] `RS08-T003` — Older prefix response is discarded; execute all stated variants.
- [ ] `RS08-T004` — Private canary is absent from public index; execute all stated variants.
- [ ] `RS08-T005` — Revoked user cannot replay private suggestion cursor; execute all stated variants.
- [ ] `RS08-T006` — Short long and excessive fuzzy queries are bounded; execute all stated variants.
- [ ] `RS08-T007` — Unicode normalisation preserves identity; execute all stated variants.
- [ ] `RS08-T008` — Outside coverage suggestions are removed; execute all stated variants.
- [ ] `RS08-T009` — Index outage retains core submit search; execute all stated variants.
- [ ] `RS08-T010` — Rebuild switches compatible index atomically; execute all stated variants.
- [ ] `RS08-T011` — Prefix relevance is measured independently; execute all stated variants.
- [ ] `RS08-T012` — Hotspot and abuse preserve latency accounting; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
