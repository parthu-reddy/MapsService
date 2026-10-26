# OG09 — Implementation checklist

**State:** public maps slice verified on 20 October 2026; full P06-W04 and all nine full scenarios remain in progress. See [implementation.md](implementation.md).

- [x] Read the current folder, contracts, tracker, W02/W03 evidence, maps-first schedule and actual OG01 lessons. OG08 has no completed-unit lessons.
- [x] Verify W02/W03 dependencies and independent tiny public fixtures. Actual source/private/physical gates remain separately pending.

## Work packages

- [ ] **P06-W04 — Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities**
  - [ ] Acceptance: Independent ACL/filter checks; stable feature references; consent/deny/timeout and ordinary controls work.
  - [x] Verify the public maps slice: 120 fresh rendered cells, six native race methods, five public-state methods, 47 HTTPS observations per base, current CI and 70 foundation regressions.
  - [x] Retain actual invocation, versions, hashes, observed results, failures, selective runs and scoped evidence.
  - [ ] Finish private actor/ACL, stable administrative/PIN, canonical detail and complete independent-client assertions before full acceptance.

## Primary scenario execution

- [ ] `P06-T018` — Filter changes agree with decoded allowed feature sets; execute all variants.
- [ ] `P06-T019` — Malformed filter and injection values never become SQL; execute all variants.
- [ ] `P06-T021` — Feature inspector distinguishes types releases and missing attributes; execute all variants.
- [ ] `P06-T022` — Map controls preserve intended view across supported range; execute all variants.
- [ ] `P06-T023` — Coordinate picker uses longitude latitude and finite range; execute all variants.
- [ ] `P06-T024` — Current location requires explicit consent; execute all variants.
- [ ] `P06-T025` — Denied timed-out and insecure-context location remain usable; execute all variants.
- [ ] `P06-T026` — Safe view link restores public view without private payload; execute all variants.
- [ ] `P06-T030` — Stale viewport responses cannot overwrite latest view; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [x] Review participating public regressions, recovery and preserved external gates; full private/source/physical assertions remain open.
- [x] Preserve failures, selective retries and explicit full-scenario gaps; ready-state visual proof excludes the retained transient Android capture.
- [x] Update current implementation/checkpoint/progress with a public slice and next OG27 maps work; keep full work and scenario acceptance pending.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

Full primary scenario boxes above remain unchecked intentionally. Their public
supporting observations are mapped in validation.md; no full scenario or whole-unit
completion follows from the verified maps slice.


## Normal public release composition — 26 October 2026

The existing explorer/source-detail client now participates in the normally configured immutable release workspace. OG07 owns the single integration runner and records coverage/reuse, native model guards and four root/subpath Chromium/Firefox journeys, including PIN handoff, edge/corner display, style/retry restoration and revocation. See OG07 implementation.md and execution public_postal_composition. Original full scenario statuses, source/India/private/device/production and whole-unit acceptance remain unchanged.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- [ ] Whole-unit/full-original/source/India/device/operator/production acceptance remains separate.
