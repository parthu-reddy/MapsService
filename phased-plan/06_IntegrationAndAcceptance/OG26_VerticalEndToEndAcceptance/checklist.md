# OG26 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Full vertical E2E is not started; it follows its exact original feature/terrain/analysis/admin/device/control/spatial prerequisites. Bounded feature probes do not complete it.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Full vertical E2E is not started; it follows its exact original feature/terrain/analysis/admin/device/control/spatial prerequisites. Bounded feature probes do not complete it.

## Work packages

- [ ] **P12-W06 — Run full vertical E2E with real service dependencies and reviewed fixtures**
  - [ ] Acceptance: No mock-only capability counted; public and editor workflows pass after restarts.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P12-T030` — Restart preserves full public and editor journeys; execute all variants. **Passed 26 November 2026** on the owned two-edge Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P12/scenarios/P12-T030/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Engineering-only code and tests checkpoint — 24 November 2026

- [x] `P12-T030` supporting assertion — **in-process verified; original procedure still open**. Oversize and post-deadline Java readiness answers cannot report ready. Persistent acknowledged-state restart acceptance remains unexecuted. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
