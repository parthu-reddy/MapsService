# OG14 — Implementation checklist

**State:** in progress; P09-W01 locally verified; P09-W02 inactive maps candidate slice and P09-W03 synthetic coverage slice verified; P09-W04 four-profile and P09-W05 directions maps slices verified. Full OG14/scenario/source/production acceptance remains open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons (OG01; unfinished OG03/OG06 have no whole-unit lessons).
- [x] Resolve bounded engineering prerequisites/environment and independent fixtures. Actual source admission/rights and full geographic acceptance remain open under OG02; no new human action is due.

## Work packages

- [x] **P09-W01 — Build versioned graph artefacts and candidate serving pool** (local synthetic engineering acceptance)
  - [x] Acceptance: Source/config/engine/profile/artifact hashes recorded; readiness requires usable native graph and known route with actual canary endpoints.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical proof](../../../evidence/P09/P09-W01/manifest.json), eight native inventories, five ordinary graph race methods and current affected regressions; [first failures and limits](implementation.md).
- [ ] **P09-W02 — Implement bounded first-party routing adapter and capability discovery**
  - [x] Inactive maps candidate: only explicit car/auto smoke mapping; unsupported modes/options rejected; pinned context, exact SI/polyline conversion, ordered waypoints and strict limits verified in seven native/API inventories and 55 HTTPS observations.
  - [ ] Full acceptance: admitted coverage/product mounting, full profile legality, exact-edge/matching and original participating scenario assertions remain open.
  - [x] Current CI (84 ordinary Go race methods), eight lifecycle and five packaging cases pass. [Canonical W02 proof](../../../evidence/P09/P09-W02/manifest.json) retains commands, hashes, first failures and unchanged prior scopes; [implementation record](implementation.md).
- [ ] **P09-W03 — Implement input/snapped/path coverage and no-route states**
  - [x] Inactive synthetic maps slice: every requested point, both snapped endpoints of every leg and every original polyline6 segment must be covered by a graph/source-bound canonical product union. Holes/gaps, inclusive boundaries, disconnected NO_ROUTE and explicit failure states verified in nine native/API inventories and 30 HTTPS observations.
  - [x] Snapshot 63/64/65-region and 9,999/10,000/10,001-vertex limits, read-only denials, immutable snapshot/source context, real database stop/restart and cancellation/recovery pass. Current CI (86 ordinary Go race methods), eight lifecycle and five packaging cases pass; [canonical W03 proof](../../../evidence/P09/P09-W03/manifest.json) retains actual commands/hashes/first failures.
  - [ ] Full acceptance: actual admitted coverage/source/rights, mounted product and original full scenario/ferry/profile assertions remain open. Synthetic coverage verification does not close these gates.
- [ ] **P09-W04 — Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately**
  - [x] Inactive maps slice: 90 authored four-mode legality cases pass, covering directed paths, turn restrictions, flyovers, carriageways, access, mode-specific roads, dismount, all twelve SI truck boundary cases and hard ferry exclusion. Source-access refusal stays distinct from genuine native no-route.
  - [x] Candidate profile/coverage API passes 121 HTTPS observations; original-number precision, mode/control denial, immutable context, unavailable gates, cancellation/capacity and coverage dependency failure are verified. Current CI has 98 ordinary Go race methods; eight lifecycle and five packaging cases pass. [Canonical W04 proof](../../../evidence/P09/P09-W04/manifest.json) retains commands, hashes and first failures.
  - [ ] Full acceptance: actual-source/India corpus, full restriction completeness, mounted product/exact-fraction/matching and original participating scenarios remain open. Motorcycle remains unavailable; it is not activated.
- [ ] **P09-W05 — Build route panel, alternatives, instructions, waypoint editing and cancellation**
  - [x] Maps slice: native legal alternatives keep selected geometry/directed walk/metrics/narrative together; ordered/repeated stops, map picking, truck/static/dismount states, real API/native-proxy cancellation and stale-response guards pass 80 fresh root/subpath browser cells.
  - [x] Three native inventories, 90 legality cases, 12 first-party HTTP/schema responses, 120 map / 80 postal / 70 foundation rendered regressions, 107 ordinary Go race methods, eight lifecycle and five packaging cases pass. [Canonical proof](../../../evidence/P09/P09-W05/manifest.json) and [implementation](implementation.md) retain exact commands/hashes/first failures.
  - [ ] Full acceptance: original P06-W04/scenario obligations, selected-path save/reload under P10-W04/deferred identity, actual sources/India corpus/physical devices and production remain open. Some short reverse native edge walks cannot be verified and are explicitly refused.
- [ ] **P09-W06 — Run reviewed India route corpus and short/long/dense/unreachable measurements**
  - [ ] Acceptance: Mandatory legality failures zero; engine errors distinguished from genuine no-route.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P09-T001` — Graph readiness requires usable versioned graph; execute all variants.
- [ ] `P09-T002` — Source, engine and build configuration identify graph release; execute all variants.
- [ ] `P09-T003` — Coordinate order and units are exact; execute all variants.
- [ ] `P09-T004` — Malformed, nonfinite and oversized routing inputs; execute all variants.
- [ ] `P09-T005` — Every advertised profile uses its actual tested mode; execute all variants.
- [ ] `P09-T006` — Directed one-way legality; execute all variants.
- [ ] `P09-T007` — Prohibited turn and restriction relation legality; execute all variants.
- [ ] `P09-T008` — Grade-separated crossing does not create connectivity; execute all variants.
- [ ] `P09-T009` — Divided carriageways and legal U-turns; execute all variants.
- [ ] `P09-T010` — Private and access-restricted road handling; execute all variants.
- [ ] `P09-T011` — Truck dimension boundary and units; execute all variants.
- [ ] `P09-T012` — Pedestrian and bicycle mode-specific access; execute all variants.
- [ ] `P09-T013` — Disconnected rural and island destinations; execute all variants.
- [ ] `P09-T014` — Coverage boundary includes declared boundary points; execute all variants.
- [ ] `P09-T015` — Snapped point outside coverage cannot be accepted; execute all variants.
- [ ] `P09-T016` — Inside endpoints do not authorise outside path; execute all variants.
- [ ] `P09-T017` — Ferry and coastal coverage policy; execute all variants.
- [ ] `P09-T018` — Ordered waypoints preserve visit sequence; execute all variants.
- [ ] `P09-T019` — Alternatives retain selected path and instructions; execute all variants.
- [ ] `P09-T020` — Identical and nearby endpoints have explicit semantics; execute all variants.
- [ ] `P09-T021` — Stale calculation cannot replace newest route; execute all variants.
- [ ] `P09-T022` — Cancellation propagates bounded resource release; execute all variants.
- [ ] `P09-T023` — Timeout and engine failure differ from no route; execute all variants.
- [ ] `P09-T024` — Graph switch pins each route and match chain; execute all variants.
- [ ] `P09-T025` — Exact directed path identity survives engine adapter; execute all variants.
- [ ] `P09-T026` — Basic map matching detects ambiguity and discontinuity; execute all variants.
- [ ] `P09-T027` — Departure time is explicit and versioned; execute all variants.
- [ ] `P09-T028` — No traffic feed means static ETA disclosure; execute all variants.
- [ ] `P09-T029` — Routing quotas and sensitive location telemetry; execute all variants.
- [ ] `P09-T030` — Reviewed India corpus and long-route resource envelope; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- [ ] Whole-unit/full-original/source/India/device/operator/production acceptance remains separate.
