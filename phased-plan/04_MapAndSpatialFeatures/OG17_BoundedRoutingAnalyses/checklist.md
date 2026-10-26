# OG17 — Implementation checklist

**State:** maps/API engineering verified; full P12-W03 and original scenario acceptance remain open.

- [x] Read the current folder, contracts, tracker and actual OG01 predecessor lessons; OG14 has no whole-unit lessons.
- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.

## Work packages

- [ ] **P12-W03 — Expose bounded matrix, isochrone, matching, stop ordering and data-gated route elevation profiles**
  - [ ] Acceptance: Limits/units/coverage/unreachable and elevation source/datum/sample/no-data states explicit; no fleet optimisation, false precision or terrain-as-profile substitution.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P12-T009` — Matrix cells retain source-target order and unreachable null; execute all variants.
- [ ] `P12-T010` — Matrix bound at twenty-five by twenty-five and quota; execute all variants.
- [ ] `P12-T011` — Matrix coverage requires path proof; execute all variants.
- [ ] `P12-T012` — Isochrone metrics geometry and contour ordering; execute all variants.
- [ ] `P12-T013` — Isochrone coverage cannot be satisfied by visual clipping; execute all variants.
- [ ] `P12-T014` — Isochrone resource and invalid-budget limits; execute all variants.
- [ ] `P12-T015` — Noisy trace matching remains continuous and versioned; execute all variants.
- [ ] `P12-T016` — Trace point limit and cancellation; execute all variants.
- [ ] `P12-T017` — Simple stop ordering preserves stops and endpoint policy; execute all variants.
- [ ] `P12-T018` — Stop ordering limits and unsupported fleet features; execute all variants.
- [ ] `P12-T019` — Advanced feature timeout and per-feature load isolation; execute all variants.
- [ ] `P12-T031` — Traffic and transit remain data-specific future gates; execute all variants.
- [ ] `P12-T032` — Elevation samples align to requested path geometry; execute all variants.
- [ ] `P12-T033` — Elevation units and vertical datum are explicit; execute all variants.
- [ ] `P12-T034` — Elevation void and missing DEM samples remain unknown; execute all variants.
- [ ] `P12-T035` — Elevation sample count and path limits; execute all variants.
- [ ] `P12-T036` — Elevation profile direction and release changes; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

## Verified maps/API engineering slice — 22 October 2026

- [x] Strict independently budgeted unmounted matrix/isochrone/match/optimise/elevation APIs.
- [x] Native profile certificate and graph/profile/coverage pins; every non-identity path checked.
- [x] Directed rectangular matrices, repeated indices, null unreachable/unsupported states, 25×25 limit.
- [x] All expanded isochrone edges covered and source guarded; valid polygons and contour ordering.
- [x] Approximate trace matching, 5000 points, timestamps, duplication/outliers/parallel/tunnel/discontinuity handling.
- [x] Exact static occurrence-indexed stop ordering with fixed open/roundtrip endpoints and ten-stop bound.
- [x] Absent DEM unavailable; synthetic immutable raster units/datum/void/direction/bounds verified.
- [x] Eighteen native inventories, 120 TLS observations, independent oracles and required regressions.
- [x] Failures, exact inputs/artifacts, worker cleanup and prior proof versions retained.
- [ ] Three-second pilot matrix target: **unmet; distinct fixture observed 16.4 s**.
- [ ] Real DEM/source/India admission, full original scenarios, product/authentication, devices and production.

The primary full-scenario and package boxes above remain open. Synthetic/API
engineering does not close them. See implementation.md and the canonical manifest.


## Combined worker/control/analysis batch — 26 October 2026

- [x] Review existing coverage and exact prerequisite scope; retain first failures.
- [x] Distributed job claim, cancellation/generation and deterministic plan/receipt fences.
- [x] Actual tiny native build, completed retry and database/process restart replay.
- [x] Actual native graph queues feed the catalogue review bridge; explicit review stays separate.
- [x] Native approved exclusion/preference/vehicle controls precede directions and matrix pathfinding; current withdrawal and accepted in-flight policy remain distinct.
- [x] Distinct 25-by-25 matrix measures 1.69 seconds on a shared read-only Linux graph volume, with every original native/path/hash check retained. Host-bind timeout/failures remain historical.
- [x] Shared root/subpath Chromium/Firefox, current CI, eight lifecycle and five packaging cases pass.
- [x] Reconcile 150 canonical proofs with exact earlier manifest/source bytes retained. The final integrity receipt linked in execution state controls the final metadata gate.
- [ ] Full distributed release retention/reconstruction, complete mixed-version migration matrix, general legal/catalogue import and authenticated administration.
- [ ] Approved controls in matching/isochrone computation: currently explicitly unavailable when essential rules cannot be enforced.
- [ ] Full source quality/admission, approved country coverage, DEM/coastline, national resources/builds and original/whole-unit/production acceptance.

Native aggregate: `evidence/P13/combined-integration-runs/20261026T042849.422181Z/report.json`. This is engineering evidence; original scenario/package statuses are unchanged.
